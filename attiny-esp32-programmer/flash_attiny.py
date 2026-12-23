#!/usr/bin/env python3
"""Build and flash an ATtiny85 PlatformIO project using the USB programmer."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


class FlashError(Exception):
    pass


def run_command(args, *, capture=False, cwd=None, env=None, timeout=None):
    try:
        result = subprocess.run(
            args, cwd=cwd, env=env, timeout=timeout, text=True,
            capture_output=capture, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise FlashError(f"Could not run {args[0]}: {exc}") from exc
    if result.returncode:
        details = ""
        if capture:
            details = f"\n{result.stdout}{result.stderr}".rstrip()
        raise FlashError(f"{args[0]} failed (exit {result.returncode}).{details}")
    return result.stdout if capture else ""


def choose_option(prompt, options):
    if not options:
        raise FlashError(f"No {prompt.lower()} available.")
    for index, (_, label) in enumerate(options, 1):
        print(f"  {index}. {label}")
    while True:
        answer = input(f"Choose {prompt} by number (or q to cancel): ").strip()
        if answer.lower() == "q":
            raise FlashError("Cancelled.")
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1][0]
        print("Enter a number from the list, or q to cancel.")


def select_port():
    try:
        ports = json.loads(run_command(["pio", "device", "list", "--json-output"], capture=True))
        options = [(item["port"], f'{item["port"]} — {item["description"]} ({item["hwid"]})')
                   for item in ports
                   if re.search(r"\bUSB VID:PID=303A:1001\b", item["hwid"], re.IGNORECASE)]
    except (ValueError, KeyError, TypeError) as exc:
        raise FlashError(f"Could not read the PlatformIO serial-port list: {exc}") from exc
    if not options:
        raise FlashError("ESP32 programmer not found. Connect it with a USB data cable "
                         "and check that it appears as Espressif USB Serial/JTAG (303A:1001).")
    if len(options) == 1:
        print(f"Found ESP32 USB Serial/JTAG device: {options[0][1]}")
        return options[0][0]
    print("Multiple ESP32 USB Serial/JTAG devices found; select the programmer:")
    return choose_option("serial port", options)


def check_ready(port):
    print(f"Checking programmer and ATtiny85 on {port}...", flush=True)
    try:
        output = run_command(
            ["avrdude", "-c", "stk500v1", "-p", "t85", "-P", port, "-b", "19200",
             "-U", "signature:r:-:h"],
            capture=True, timeout=30,
        )
    except FlashError as exc:
        raise FlashError(
            f"{exc}\nCheck that: no serial monitor has {port} open; the ATtiny85 is "
            "seated with its notch at pin 1; and the programmer firmware is installed."
        ) from exc
    try:
        signature = tuple(int(value.strip(), 0) for value in output.strip().split(","))
    except ValueError as exc:
        raise FlashError(f"Could not parse ATtiny85 signature: {output.strip()!r}") from exc
    if signature != (0x1e, 0x93, 0x0b):
        raise FlashError(f"Unexpected ATtiny85 signature: {output.strip()!r}")
    print("Ready: programmer responded and the ATtiny85 signature is 1E 93 0B.")


IS_MAC = sys.platform == "darwin"

# Common install locations that may be missing from PATH (pip --user, PlatformIO
# installer, Homebrew).
EXTRA_TOOL_DIRS = [
    Path.home() / ".platformio" / "penv" / "bin",
    Path.home() / ".local" / "bin",
    *sorted(Path.home().glob("Library/Python/*/bin"), reverse=True),
    Path("/opt/homebrew/bin"),
    Path("/usr/local/bin"),
]

INSTALL_HINTS = {
    "pio": "python3 -m pip install --user platformio "
           "(or see https://docs.platformio.org/en/latest/core/installation/)",
    "avrdude": ("brew install avrdude (or download the macOS build from "
                "https://github.com/avrdudes/avrdude/releases)") if IS_MAC
               else "sudo apt install avrdude (or your distribution's package manager)",
}


def find_tool(name):
    """Return True if name is runnable, adding its directory to PATH if needed."""
    if shutil.which(name):
        return True
    for directory in EXTRA_TOOL_DIRS:
        if (directory / name).is_file() and os.access(directory / name, os.X_OK):
            os.environ["PATH"] = f"{directory}{os.pathsep}{os.environ.get('PATH', '')}"
            print(f"Using {name} from {directory} (not on PATH).")
            return True
    return False


def check_dependencies():
    missing = [name for name in ("pio", "avrdude") if not find_tool(name)]
    if missing:
        lines = ["Missing required tools. Install them, then run this script again:"]
        lines += [f"  - {name}: {INSTALL_HINTS[name]}" for name in missing]
        lines.append("See docs/USER_GUIDE.md for details.")
        raise FlashError("\n".join(lines))


def folder_picker_command():
    """Return a graphical folder-picker command, or None to prompt in the terminal."""
    if IS_MAC and shutil.which("osascript"):
        return ["osascript", "-e",
                'POSIX path of (choose folder with prompt '
                '"Select the ATtiny85 PlatformIO project folder")']
    if (sys.platform.startswith("linux") and shutil.which("zenity")
            and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))):
        return ["zenity", "--file-selection", "--directory",
                "--title=Select the ATtiny85 PlatformIO project folder"]
    return None


def pick_folder():
    command = folder_picker_command()
    if command is None:
        if sys.platform.startswith("linux"):
            print("Tip: install zenity (sudo apt install zenity) for a graphical folder picker.")
        selected = input("Path to the ATtiny85 PlatformIO project folder: ").strip()
        if not selected:
            raise FlashError("No project folder entered.")
        return os.path.expanduser(selected.strip("'\""))
    try:
        result = subprocess.run(command, text=True, capture_output=True, check=False)
    except OSError as exc:
        raise FlashError(f"Could not open the graphical folder picker: {exc}") from exc
    if result.returncode == 1 and (not result.stderr.strip() or "(-128)" in result.stderr):
        raise FlashError("Folder selection cancelled.")
    if result.returncode != 0:
        raise FlashError(f"Folder picker failed: {result.stderr.strip() or result.returncode}")
    selected = result.stdout.rstrip("\n")
    if not selected:
        raise FlashError("The folder picker returned no project folder.")
    return selected


def select_project():
    project = Path(pick_folder())
    if not project.is_dir() or not (project / "platformio.ini").is_file():
        raise FlashError("Select a project folder containing platformio.ini.")
    return project.resolve()


def select_environment(project):
    output = run_command(["pio", "project", "config", "-d", str(project), "--json-output"],
                         capture=True)
    try:
        sections = json.loads(output)
        options = []
        for section, values in sections:
            if not section.startswith("env:"):
                continue
            config = dict(values)
            if (config.get("board") == "attiny85"
                    and config.get("board_build.mcu", "attiny85") == "attiny85"):
                name = section[4:]
                options.append((name, name))
    except (ValueError, TypeError) as exc:
        raise FlashError(f"Could not read the PlatformIO project configuration: {exc}") from exc
    if not options:
        raise FlashError("No PlatformIO environment explicitly targeting board attiny85 was found.")
    if len(options) == 1:
        print(f"Using ATtiny85 environment: {options[0][0]}")
        return options[0][0]
    print("Select an ATtiny85 build environment:")
    return choose_option("environment", options)


def main():
    check_dependencies()

    print("Disconnect USB before inserting the target; align its notch, then reconnect USB.")
    port = select_port()
    check_ready(port)
    project = select_project()
    environment = select_environment(project)
    print(f"Building {project} ({environment})...", flush=True)

    with tempfile.TemporaryDirectory(prefix="attiny-flash-") as directory:
        build_dir = Path(directory) / "build"
        build_env = os.environ.copy()
        build_env["PLATFORMIO_BUILD_DIR"] = str(build_dir)
        run_command(["pio", "run", "-d", str(project), "-e", environment], env=build_env)
        image = build_dir / environment / "firmware.hex"
        if not image.is_file() or image.stat().st_size == 0:
            raise FlashError("Build succeeded but did not produce the expected firmware.hex. "
                             "Custom build output names or locations are not supported.")
        shutil.copyfile(image, Path(directory) / "firmware.hex")
        check_ready(port)
        print("Flashing erases target flash and lock bits, and may erase EEPROM.")
        while True:
            answer = input("Flash the ATtiny85? [Y/n]: ").strip().lower()
            if answer in ("", "y", "yes"):
                break
            if answer in ("n", "no"):
                raise FlashError("Flashing cancelled; target flash was not written.")
            print("Please enter y or n.")
        print("Flashing and verifying...", flush=True)
        run_command(
            ["avrdude", "-c", "stk500v1", "-p", "t85", "-P", port, "-b", "19200",
             "-U", "flash:w:firmware.hex:i"],
            cwd=directory, timeout=180,
        )
    print("Success: avrdude wrote and verified the ATtiny85 flash.")
    print("Disconnect USB before removing the target.")


if __name__ == "__main__":
    try:
        main()
    except (FlashError, OSError, EOFError, KeyboardInterrupt) as exc:
        print(f"\nNot completed: {exc or 'cancelled'}", file=sys.stderr)
        sys.exit(1)
