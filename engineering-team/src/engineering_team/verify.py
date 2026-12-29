"""QA verification gate: deterministic checks on a Change Set, run without MCP.

Checks run on the staged Change Set merged over a temporary copy of the Project,
never in the Project itself:
- `kicad-cli sch erc` on every changed schematic;
- `kicad-cli pcb drc` on every changed PCB, plus a Gerber export into staging;
- a firmware compile with the Project's toolchain (PlatformIO or arduino-cli).

Only build commands are allowed: `guard_command` refuses upload/flash/monitor
before any subprocess starts. A missing tool gives a "not checked" result.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .kicad import KiCadCli

VERIFICATION = "verification.json"
OUTPUTS = "outputs"  # in staging, beside (not inside) the staged files: never applied
FORBIDDEN = {"upload", "uploadfs", "monitor", "flash", "burn-bootloader", "program", "erase",
             "-t", "--target", "-u", "--upload", "--port", "-p", "device", "debug"}
SKIP_COPY = {".crew", ".git", ".pio", "node_modules", "build", "__pycache__", ".venv"}
FIRMWARE_EXT = (".c", ".cc", ".cpp", ".h", ".hpp", ".ino", ".ini", ".csv", ".s", ".S", ".yaml")


class CommandRefused(RuntimeError):
    pass


def guard_command(cmd: list[str]) -> None:
    """Refuse any command that could upload to, flash or talk to a device."""
    bad = [a for a in cmd[1:] if a.lower() in FORBIDDEN or a.lower().startswith(("--target=", "--port=", "-t="))]
    if bad:
        raise CommandRefused(f"refused: {' '.join(cmd)} (uploading/flashing is never allowed)")


def _safe_run(run, cmd: list[str], **kw):
    guard_command(cmd)
    return run(cmd, capture_output=True, text=True, **kw)


class Firmware:
    """Firmware toolchains. `run` is the subprocess seam; paths default to PATH lookups."""

    def __init__(self, pio: str | None = None, arduino_cli: str | None = None, run=subprocess.run,
                 lookup: bool = True):
        self.run = run
        self.pio = pio or (lookup and (os.environ.get("PLATFORMIO") or shutil.which("pio")
                                       or shutil.which("platformio"))) or None
        self.arduino_cli = arduino_cli or (lookup and (os.environ.get("ARDUINO_CLI")
                                                       or shutil.which("arduino-cli"))) or None

    def compile(self, kind: str, folder: Path) -> tuple[str, list[str]]:
        exe = self.pio if kind == "platformio" else self.arduino_cli
        name = "PlatformIO (pio)" if kind == "platformio" else "arduino-cli"
        if not exe:
            return "not_checked", [f"not checked: tool missing ({name} not found)"]
        cmd = [exe, "run", "-d", str(folder)] if kind == "platformio" else [exe, "compile", str(folder)]
        try:
            r = _safe_run(self.run, cmd, timeout=900)
        except CommandRefused as exc:
            return "fail", [str(exc)]
        except (OSError, subprocess.SubprocessError) as exc:
            return "not_checked", [f"not checked: {name} could not run ({exc})"]
        if r.returncode == 0:
            return "pass", []
        out = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        errs = [l for l in out if "error" in l.lower()] or out[-20:] or [f"{name} exited with {r.returncode}"]
        return "fail", errs[:30]


def detect_firmware(root: Path, rel: str) -> tuple[str, Path] | None:
    """The toolchain and folder of the firmware containing `rel`, in tree `root`."""
    d = (root / rel).parent
    while True:
        if (d / "platformio.ini").is_file():
            return "platformio", d
        if any(d.glob("*.ino")) and (d / f"{d.name}.ino").is_file():
            return "arduino", d
        if d == root or root not in d.parents:
            return None
        d = d.parent


def _violations(report: Path) -> list[str]:
    try:
        data = json.loads(report.read_text())
    except (OSError, ValueError):
        return []
    items = list(data.get("violations", []))
    for sheet in data.get("sheets", []):
        items += sheet.get("violations", [])
    items += data.get("unconnected_items", [])
    out = []
    for v in items:
        if v.get("severity", "error") != "error":
            continue
        where = "; ".join(i.get("description", "") for i in v.get("items", []) if i.get("description"))
        out.append(v.get("description", v.get("type", "violation")) + (f" ({where})" if where else ""))
    return out


class Verifier:
    def __init__(self, kicad_cli: KiCadCli | None = None, firmware: Firmware | None = None):
        self.kicad_cli = kicad_cli or KiCadCli()
        self.firmware = firmware or Firmware()

    def verify(self, project: Path, staging: Path, entries: dict[str, str]) -> dict:
        changed = sorted(r for r, a in entries.items() if a != "delete" and r != ".crew/memory.md")
        sch = [r for r in changed if r.lower().endswith(".kicad_sch")]
        pcb = [r for r in changed if r.lower().endswith(".kicad_pcb")]
        if not (sch or pcb or any(r.endswith(FIRMWARE_EXT) for r in entries)):
            return {"ok": True, "checks": []}
        checks: list[dict] = []
        with tempfile.TemporaryDirectory(prefix="et-verify-") as tmp:
            tree = Path(tmp) / "project"
            shutil.copytree(project, tree, ignore=lambda d, names: [n for n in names if n in SKIP_COPY])
            for rel, action in entries.items():
                dst = tree / rel
                if action == "delete":
                    dst.unlink(missing_ok=True)
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(staging / "files" / rel, dst)
            for rel in sch:
                checks.append(self._kicad("ERC", rel, tree, Path(tmp)))
            for rel in pcb:
                checks.append(self._kicad("DRC", rel, tree, Path(tmp)))
                checks.append(self._gerbers(rel, tree, staging))
            seen: set[Path] = set()
            for rel in sorted(r for r in entries if r.endswith(FIRMWARE_EXT)):
                found = detect_firmware(tree, rel)
                if not found or found[1] in seen:
                    continue
                kind, folder = found
                seen.add(folder)
                status, msgs = self.firmware.compile(kind, folder)
                name = f"Compile {folder.relative_to(tree).as_posix()} ({'PlatformIO' if kind == 'platformio' else 'arduino-cli'})"
                checks.append({"name": name, "status": status, "messages": msgs})
        return {"ok": all(c["status"] != "fail" for c in checks), "checks": checks}

    def _kicad(self, kind: str, rel: str, tree: Path, tmp: Path) -> dict:
        name = f"{kind} {rel}"
        exe = self.kicad_cli.binary()
        if not exe:
            return {"name": name, "status": "not_checked", "messages": ["not checked: tool missing (kicad-cli not found)"]}
        report = tmp / f"{kind.lower()}-{abs(hash(rel))}.json"
        sub = ["sch", "erc"] if kind == "ERC" else ["pcb", "drc"]
        cmd = [exe, *sub, "--format", "json", "--severity-error", "--exit-code-violations",
               "--output", str(report), str(tree / rel)]
        try:
            r = _safe_run(self.kicad_cli.run, cmd, timeout=300)
        except (OSError, subprocess.SubprocessError) as exc:
            return {"name": name, "status": "not_checked", "messages": [f"not checked: kicad-cli could not run ({exc})"]}
        errors = _violations(report)
        if r.returncode != 0 and not errors:
            errors = [((getattr(r, "stderr", "") or "").strip() or f"kicad-cli exited with {r.returncode}")]
        return {"name": name, "status": "fail" if errors else "pass", "messages": errors}

    def _gerbers(self, rel: str, tree: Path, staging: Path) -> dict:
        name = f"Gerbers {rel}"
        exe = self.kicad_cli.binary()
        if not exe:
            return {"name": name, "status": "not_checked", "messages": ["not checked: tool missing (kicad-cli not found)"]}
        out = staging / OUTPUTS / "gerbers" / Path(rel).with_suffix("")
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True, exist_ok=True)
        cmd = [exe, "pcb", "export", "gerbers", "--output", str(out) + os.sep, str(tree / rel)]
        try:
            r = _safe_run(self.kicad_cli.run, cmd, timeout=300)
        except (OSError, subprocess.SubprocessError) as exc:
            return {"name": name, "status": "not_checked", "messages": [f"not checked: kicad-cli could not run ({exc})"]}
        files = sorted(p.name for p in out.iterdir())
        if r.returncode != 0 or not files:
            return {"name": name, "status": "fail", "messages": [f"Gerber export failed (exit {r.returncode})"]}
        rel_out = out.relative_to(staging).as_posix()
        return {"name": name, "status": "pass", "messages": [f"{len(files)} file(s) exported to staging {rel_out}"],
                "files": [f"{rel_out}/{f}" for f in files]}


def run_verification(verifier: Verifier, ws_root: Path, staging: Path, entries: dict[str, str]) -> dict:
    """Runs the gate and saves its verdict in staging."""
    result = verifier.verify(ws_root, staging, entries)
    staging.mkdir(parents=True, exist_ok=True)
    (staging / VERIFICATION).write_text(json.dumps(result, indent=1))
    return result


def load_verification(staging: Path) -> dict | None:
    try:
        return json.loads((staging / VERIFICATION).read_text())
    except (OSError, ValueError):
        return None


def describe(result: dict) -> str:
    if not result["checks"]:
        return "Verification: no KiCad or firmware files changed; nothing to check."
    lines = [f"Verification: {'PASS' if result['ok'] else 'FAIL'}"]
    for c in result["checks"]:
        lines.append(f"- {c['name']}: {c['status']}" + (": " + "; ".join(c["messages"]) if c["messages"] else ""))
    return "\n".join(lines)
