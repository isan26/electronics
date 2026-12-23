# ATtiny85 programmer user guide

## What this device does

The programmer loads firmware into a removable ATtiny85 DIP-8 chip. Connect
the ESP32-C3-based programmer to a computer over USB, place the ATtiny85 in
its socket, then use the standard `avrdude` command-line tool to identify,
erase, write, and verify the target. This lets you develop and program chips
without soldering each one into a circuit.

After an eligible successful upload, the programmer can save the ATtiny85
flash image in the ESP32-C3. Its pushbutton can replay that image to another
ATtiny85 using USB power, without a computer.

This version supports one classic ATtiny85 in a DIP-8 socket. It uses 3.3 V
target power and classic AVR ISP; it does not support UPDI-only devices,
external target wiring, EEPROM programming, or fuse programming.

## Two different programs

There are two separate firmware projects in this repository:

- `target-test/` builds code for the **ATtiny85 target**. Replace its example
  source with your ATtiny program, build the Intel HEX file, and send that file
  through the programmer using avrdude.
- `firmware/` builds code for the **ESP32-C3 programmer**. Update this only
  when changing the programmer itself.

Do not send the ESP32-C3 firmware binary to the ATtiny85, or an ATtiny HEX file
to the ESP32-C3.

## Guided flashing (macOS and Linux)

The flashing helper uses terminal prompts and a folder picker. It requires
Python 3, PlatformIO Core (`pio`), and `avrdude`:

- **macOS:** `python3 -m pip install --user platformio`, and `brew install
  avrdude` (or the macOS build from the
  [avrdude releases](https://github.com/avrdudes/avrdude/releases)). The
  folder picker uses the built-in `osascript`.
- **Linux (Debian/Ubuntu):** `sudo apt install avrdude zenity`, and install
  PlatformIO Core separately. Zenity is optional; without it, or without a
  graphical session, the helper asks you to type the project folder path.

The helper checks for these tools at startup and lists any that are missing
with the command to install them. If `pio` is installed but not on `PATH`
(for example in `~/.platformio/penv/bin` or the pip user `bin` folder), the
helper finds and uses it automatically.

From the `attiny-esp32-programmer` directory, run:

```sh
./flash_attiny.py
```

1. Disconnect USB, insert the ATtiny85 with its notch aligned to pin 1, and
   reconnect USB. Do not power the target from another supply.
2. The helper searches for Espressif USB Serial/JTAG devices (USB ID
   `303A:1001`). If it finds one, it selects it automatically; if it finds
   several, select the programmer from the list. Other ESP32 devices can share
   this USB ID, so the helper checks communication and the ATtiny85 signature
   before reporting that it is ready. Close any serial monitor first.
3. Use the folder picker (or type the path) to select a trusted PlatformIO project folder
   containing `platformio.ini`. The helper builds an environment configured
   with `board = attiny85`; if there are several, choose one. PlatformIO
   projects can execute build scripts, so only select projects you trust.
4. The helper rechecks the target and asks `Flash the ATtiny85? [Y/n]`.
   Press Enter or type `y` to flash, or type `n` to cancel. Flashing erases
   target flash and lock bits, and may erase EEPROM. Back up anything needed
   first.
5. Watch for the success message confirming that avrdude wrote **and verified**
   the image. An error or cancellation is not a successful flash. Disconnect
   USB before removing the target.

The helper builds into a temporary directory to avoid using an old HEX file.
It expects PlatformIO's normal `firmware.hex` output and does not support custom
build output names or locations. It uses only an ATtiny85 environment; it will
not flash the ESP32 programmer firmware. If the check or flash fails, inspect
the displayed avrdude or build error and see [Troubleshooting and safety](#troubleshooting-and-safety).

The manual commands below remain available, including on other operating
systems.

## Build an ATtiny85 program

Install the PlatformIO Core command-line tool. From the `attiny-esp32-programmer`
directory (the folder containing this guide), edit `target-test/src/main.c` with
your ATtiny85 code and build it:

```sh
pio run -d target-test
```

The example project targets an ATtiny85 running at its factory 1 MHz clock.
The generated Intel HEX file is:

```text
target-test/.pio/build/attiny85/firmware.hex
```

Use the HEX file produced by your build; it is not the ESP32-C3 firmware. The
included sample waits for a startup trigger on PB3, then blinks PB0–PB4. Its
separate breadboard test wiring is described in the [perfboard
guide](../hardware/perfboard.md).

## Connect and identify the target

1. Install avrdude (for example, on Debian/Ubuntu: `sudo apt install avrdude`).
2. Make sure the ATtiny85 is not powered from another source. The programmer
   supplies the socket with 3.3 V from USB.
3. Disconnect USB before inserting the target. Align its notch with the
   socket's pin-1 mark, then reconnect USB.
4. Find the serial port for the ESP32-C3 programmer. It is not a USB port on
   the ATtiny85:

   ```sh
   pio device list
   ```

   On Linux, `/dev/serial/by-id/` can help distinguish the programmer from
   other serial devices. Linux ports are commonly `/dev/ttyACM*` or
   `/dev/ttyUSB*`; macOS ports commonly start with `/dev/cu.`; Windows uses a
   `COM` port. Port names depend on the computer, so do not assume a fixed
   name.
5. Substitute the programmer's port in the signature-read command:

   ```sh
   avrdude -c stk500v1 -p t85 -P /dev/ttyACM1 -b 19200 -U signature:r:-:h
   ```

   A classic ATtiny85 reports signature `1E 93 0B`. Replace the example port
   with the one found on your computer.

## Upload and verify ATtiny code

From the `attiny-esp32-programmer` directory, run:

```sh
avrdude -c stk500v1 -p t85 -P /dev/ttyACM1 -b 19200 \
  -U flash:w:target-test/.pio/build/attiny85/firmware.hex:i
```

Replace the port and HEX path as needed. avrdude erases the target flash before
writing and verifies the written flash afterward by default; a separate
erase-only command is not needed for a normal upload. Check avrdude's final
output for a successful verification. Disconnect USB before removing the
target.

A normal flash write can clear the target's lock bits, and chip erase may also
erase EEPROM unless the target's EESAVE fuse preserves it. This programmer does
not set fuses. Back up any target data you need before programming.

## Replay a saved image without a computer

An eligible successful avrdude flash session can replace the saved image in
the ESP32-C3. The programmer checks the target flash as well as the host's
readback traffic; erase-only, unverified, interrupted, or failed sessions do
not replace the previous saved image.

1. Disconnect USB and remove the programmed target.
2. Insert another compatible ATtiny85, notch aligned to pin 1.
3. Connect the programmer to a USB power source.
4. Press the replay button once. The activity LED stays on while the image is
   checked, erased, written, and read back.
5. Three slow activity-LED blinks indicate success; five fast blinks indicate
   failure.

The saved image is stored in ESP32-C3 flash, not in the ATtiny85. Ordinary
programmer firmware uploads preserve its dedicated image partition, but a
full-chip erase or an incompatible partition-layout change can remove it.
Physical button replay and saved-image persistence still need hardware
validation.

## Update the ESP32-C3 programmer firmware

Only follow this section when changing the programmer firmware. It does not
program an ATtiny85. Install PlatformIO Core, find the ESP32-C3 programmer's
USB serial port, and from the `attiny-esp32-programmer` directory run:

```sh
pio run -d firmware -t upload -p /dev/ttyACM1
```

Replace the port for your computer. The first upload of this firmware changes
the partition layout; back up any data in the old SPIFFS partition before that
upgrade. Ordinary later firmware uploads preserve the saved-image partition.

## Troubleshooting and safety

- **Port not found:** use a USB data cable, check that the programmer is
  connected, and re-check the port list. The helper only recognizes USB
  Serial/JTAG ID `303A:1001`; a different USB interface will not match.
  Close any serial monitor using that port before running avrdude.
- **avrdude cannot synchronize:** confirm the selected port belongs to the
  programmer, the baud rate is `19200`, and the target is seated in the socket.
- **Wrong or unreadable signature:** confirm the target is an ATtiny85, align
  the notch with pin 1, check socket contacts and wiring, and make sure the
  programmer's 3.3 V supply is present.
- **Build output missing:** build the ATtiny project with `pio run -d
  target-test`; do not use the `.bin` file from `firmware/`.
- **Replay fails:** use an ATtiny85 target, check its orientation, and ensure
  a successful flash image has previously been saved.
- **Voltage and insertion:** the socket is powered at 3.3 V. Do not connect
  another supply to the target. Disconnect USB before inserting or removing a
  chip.
- **Electrical protection:** the resettable fuse provides general overcurrent
  protection on the socket supply; it does not protect against a reversed
  target or signal-pin damage. Follow the [assembly and pre-power
  checks](../hardware/perfboard.md).

For circuit pin assignments, parts, and assembly checks, see the [perfboard
guide](../hardware/perfboard.md). For the enclosure files and print-fit notes,
see the [enclosure guide](../hardware/enclosure/README.md).
