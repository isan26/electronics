# ATtiny85 USB ISP Programmer

A USB-powered tool for programming removable ATtiny85 DIP-8 chips. An ESP32-C3
SuperMini runs the programmer firmware and translates avrdude's STK500v1
commands into AVR ISP signals for the ATtiny85. This is useful for developing
and loading code without soldering each target to the programmer. After an
eligible successful upload, the device can retain that flash image and replay
it to another target using its button, with USB power but no computer.

![Finished device](<Finished Device.jpg>)

The current version supports a classic ATtiny85 in the on-board socket at
3.3 V. It is not a general-purpose AVR programmer and does not support UPDI
targets or fuse programming.

## Get started

Read the [device user guide](docs/USER_GUIDE.md) for the complete workflow:
build an ATtiny program, find the USB serial port, flash and verify it with
avrdude, update the ESP32-C3 programmer firmware, or replay a saved image.
On macOS and Linux, the guide also covers the `flash_attiny.py` helper, which checks the
target, opens a graphical project-folder picker, builds, flashes, and verifies.

Before using the socket, check the target notch against the pin-1 mark and
disconnect USB before inserting or removing the chip. See the [perfboard
assembly guide](hardware/perfboard.md) for the circuit, pin assignments, and
pre-power checks.

## Project files

- [docs/USER_GUIDE.md](docs/USER_GUIDE.md) — how to use the device and upload
  ATtiny85 code.
- [hardware/perfboard.md](hardware/perfboard.md) — circuit, parts, wiring, and
  assembly.
- [hardware/enclosure/README.md](hardware/enclosure/README.md) — two-part
  enclosure model, print files, and fit notes.
- [firmware/](firmware/) — ESP32-C3 programmer firmware and host-side protocol
  tests.
- [target-test/](target-test/) — example ATtiny85 program built to Intel HEX.
- [flash_attiny.py](flash_attiny.py) — guided macOS/Linux flashing helper.
- [GLOSSARY.md](GLOSSARY.md) — project terms.
- [docs/adr/0001-attiny85-stk500v1.md](docs/adr/0001-attiny85-stk500v1.md) —
  target and host-protocol decision.

## Firmware development

Run these commands from the `attiny-esp32-programmer/` directory:

```sh
pio run -d firmware
bash firmware/tests/run-native.sh
pio run -d target-test
python3 -m unittest discover -s tests -v
```

The ESP32-C3 programmer firmware and the ATtiny85 target program are separate
projects. See the user guide before uploading either one.

## Project status

The assembled prototype identified an ATtiny85 (signature `1E 93 0B`) and
successfully wrote and verified the 124-byte test image. Physical button replay
and saved-image persistence still need validation. The two-part enclosure model
is complete, but has not yet been physically printed and fit-tested.
