# Toy Synth

A small, sturdy synthesizer for a 5-year-old: press buttons to play notes, turn knobs to change the sound, and watch the LEDs react.

Status: first circuit design on paper and first firmware written. Nothing here has been built, compiled or tested yet.

## Known requirements

- Controller: ESP32-C3 Super Mini
- Power: 5 V from a USB port, no battery
- Controls: push buttons and potentiometers
- Sound: 8 ohm, 50 mm speaker
- Lights: plain LEDs
- Case: 3D printed, with parts in different colors if useful

## Proposed design

The pin map, wiring, component values and power budget are in `hardware/circuit.md`. Build steps, test commands and settings are in `firmware/README.md`.

| Function | Proposal |
| --- | --- |
| Notes | 8 note buttons, C major scale, C5 to C6 |
| Knobs | 4 potentiometers: volume, waveform, filter, and one for vibrato (left), off (center) or echo (right) |
| Encoder | None in this version |
| Audio | PWM from one pin, RC filter, LM386M amplifier chip, one speaker |
| Lights | One plain LED per note button, with a slow idle animation |

## Design notes

### Mixed potentiometer values are fine

Wire each potentiometer as a voltage divider: outer pins to 3.3 V (through a series resistor, see `hardware/circuit.md`) and GND, wiper to an ADC pin. The series resistor is about one third of the pot's value, so the reading depends on the knob position, not on the total resistance.

- About 1k to 100k is usable. Around 10k is ideal.
- Add about 100 nF from wiper to GND, especially for high values.
- Never feed a potentiometer from 5 V: the ESP32-C3 pins are 3.3 V only.
- Linear (often marked B) and logarithmic (often marked A) types feel different. Firmware can correct this per knob.

### An amplifier is required

A GPIO pin cannot drive an 8 ohm speaker, and the ESP32-C3 has no built-in DAC. A filtered PWM signal feeds an LM386M amplifier chip instead. An I2S module such as the MAX98357A would sound cleaner, but it needs three pins and a new pin map.

### Pins are limited

The note buttons and LEDs share pins in a matrix, so no I/O expander is needed. Some button combinations are limited; see `hardware/circuit.md`.

## Open points

- Compile the firmware and run the bring-up checks in `hardware/circuit.md`, section 9
- Check the board pinout, LM386M marking and component values against the real parts
- Button sizes and mounting
- Loudness, to be measured at the child's listening distance before use
- Case size and layout

## Folders

- `hardware/`: circuit, wiring and mechanical parts
- `firmware/`: ESP32-C3 code
- `docs/`: notes and datasheets
