# ATtiny85 USB ISP Programmer

A small, USB-powered programmer built around an ESP32-C3 SuperMini and a removable ATtiny85 DIP-8 target. Version one is a socket-only perfboard build; an enclosure is a later phase.

## Version-one decisions

- **Target:** one classic ATtiny85 in a standard 8-pin DIP socket.
- **Programming:** AVR ISP over MOSI, MISO, SCK, and RESET, controlled by avrdude using the ArduinoISP-compatible STK500v1 protocol over native USB serial.
- **Target power:** 3.3 V from the SuperMini while USB is connected. A resettable fuse provides general overcurrent protection for the socket supply.
- **ISP clock:** fixed, conservative 125 kHz.
- **Operations:** flash, verify, and erase. Chip erase clears lock bits; separate fuse and lock-bit programming remains for a later ticket.
- **Controls and indicators:** a replay push button, a 3.3 V power LED, and a programming/activity LED.
- **Firmware toolchain:** PlatformIO with the Arduino framework.
- **Hardware build:** 2.54 mm isolated-pad perfboard, with a schematic, parts list, and placement/wiring guide. The SuperMini is permanently soldered using header pins.
- **Out of scope for version one:** external-target header, custom host application, Wi-Fi, and enclosure.

## Signal assignments

| ESP32-C3 SuperMini | ATtiny85 DIP-8 | ISP signal |
| --- | --- | --- |
| GPIO4 | Pin 5 (PB0) | MOSI |
| GPIO5 | Pin 6 (PB1) | MISO |
| GPIO6 | Pin 7 (PB2) | SCK |
| GPIO7 | Pin 1 (RESET/PB5) | RESET |
| 3V3 through F1 | Pin 8 (VCC) | Target supply |
| GND | Pin 4 (GND) | Ground |
| GPIO3 | — | Activity LED |
| GPIO1 | — | Momentary replay button to GND |

The board reference is a common 16-pin ESP32-C3 SuperMini layout. SuperMini clones can differ; check the actual module's pin labels, spacing, and dimensions before assembly. GPIO18/19 are reserved for native USB, and the proposed ISP pins avoid the boot-strapping pins.

## Project files

- [firmware/](/home/isan/Documents/electronics/attiny-esp32-programmer/firmware) — PlatformIO ESP32-C3 firmware and native protocol tests.
- [hardware/perfboard.md](./hardware/perfboard.md) — circuit connections, parts list, and perfboard assembly guide.
- [GLOSSARY.md](./GLOSSARY.md) — project terminology.
- [docs/adr/0001-attiny85-stk500v1.md](./docs/adr/0001-attiny85-stk500v1.md) — target and host-protocol decision.

## Firmware development

Build the ESP32-C3 firmware with `pio run -d firmware`. Run the host-side STK500v1 protocol tests with `bash firmware/tests/run-native.sh`.

### ATtiny85 test image

Build the separate LED test image with `pio run -d target-test`. The resulting
HEX file is `target-test/.pio/build/attiny85/firmware.hex`. It assumes the
factory 1 MHz clock. After a startup trigger, it blinks PB0–PB4 together, one
second on and one second off. It does not change fuses or use PB5/RESET as an
output.

Program and verify the image in the Programmer's socket using the avrdude
command below. The upload erases target flash, may erase EEPROM, and can replace
the Programmer's saved image. Disconnect USB before removing the Target.
Test the LEDs with the Target on a separate breadboard powered at 3.3 V:
connect VCC (pin 8) and GND (pin 4), add a 100 nF supply bypass capacitor and a
10 kΩ RESET pull-up, and connect each of pins 5, 6, 7, and 3 through its own
1 kΩ resistor and LED to ground. With pin 2 (PB3) disconnected from its LED,
briefly connect pin 2 to ground and then release it to start the test. After
releasing the jumper, connect pin 2 through its own 1 kΩ resistor and LED to
ground. Do not ground pin 2 directly after the test starts. The startup trigger
keeps the Target's ISP pins as inputs while it is in the Programmer socket:
the Programmer continues to drive MOSI and SCK after programming.

## Current status

The firmware supports STK500v1 synchronization, programming-mode control, ATtiny85 signature reads, chip erase, and flash page read/write. It also implements saved-image capture and button replay; these paths have not yet been validated on hardware. USB enumeration and an erase/write/verify cycle still need verification on a physical SuperMini and ATtiny85. The perfboard fit remains provisional until checked against the actual module.

## Programming an ATtiny85

After connecting the assembled Programmer over USB, use avrdude to erase the target:

```sh
avrdude -c stk500v1 -p t85 -P /dev/ttyACM0 -b 19200 -e
```

Write an Intel HEX image and verify it:

```sh
avrdude -c stk500v1 -p t85 -P /dev/ttyACM0 -b 19200 -U flash:w:program.hex:i
```

Replace `/dev/ttyACM0` with the Programmer's serial port and `program.hex` with the image to write. avrdude erases before writing by default and verifies after writing unless those behaviors are disabled. The physical USB and target programming path have not yet been validated.

## Repeating a saved image

A successful erased, verified flash upload is eligible to replace the saved image. The programmer checks that the host read back the non-erased written bytes, then compares the complete target flash before saving. This accounts for avrdude padding its final page with `0xFF`. Erase-only, no-erase, no-verify, failed, or interrupted sessions do not replace the previous image. STK500v1 does not explicitly signal the host's verification result; the programmer infers completion from the session and its own checks.

Unplug USB before replacing the target. Reconnect USB power from a computer, charger, or power bank, then press the GPIO1 button once. The programmer checks the ATtiny85 signature, chip-erases, writes, and reads back the complete image. The activity LED stays on during replay, followed by three slow blinks for success or five fast blinks for failure. Missing or invalid images and missing or wrong targets are rejected before erase. Chip erase clears the target's lock bits and may erase EEPROM unless EESAVE preserves it. Replay does not separately program fuses or lock bits.

The image is stored in the ESP32's internal flash, not on the target. The dedicated `images` partition is retained during ordinary firmware uploads. Full-chip erase or a change to the partition layout can remove it. The first upload of this firmware changes the partition table and reduces the existing `spiffs` partition; back up any data there before upgrading.
