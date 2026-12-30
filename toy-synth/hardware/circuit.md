# Toy Synth circuit and pin map, version 1

**Status: UNTESTED.** Nothing here has been built or measured. Chip and board facts are from general knowledge, not from datasheets in this Project. Check them against the datasheets and your board's silkscreen before soldering. Do not give the toy to the child until section 9 is complete.

This is the only pin map. Firmware must follow it.

## 1. Pin map

The usual Super Mini exposes 13 GPIOs: 0 to 10, 20 and 21. USB uses GPIO18 and GPIO19 internally, so flashing and debugging do not use any pin below. This design uses 12 pins.

| GPIO | Name | Use | State at power-up |
| --- | --- | --- | --- |
| 0 | POT_VOL | Volume Knob (ADC1) | Input |
| 1 | POT_WAVE | Waveform Knob (ADC1) | Input |
| 2 | AUDIO | PWM audio output | Strapping pin, must be high: R1 pulls it up |
| 3 | POT_FILT | Filter Knob (ADC1) | Input |
| 4 | POT_FX | Vibrato or echo Knob (ADC1) | Input |
| 5 | COL1 | Notes C and D | Input |
| 6 | COL2 | Notes E and F | Input |
| 7 | COL3 | Notes G and A | Input |
| 8 | LED_SEL | LED bank select | Strapping pin: any level for normal boot, high for flashing. Pulled up by the onboard LED |
| 9 | none | **Leave unconnected** | Strapping pin: low enters flashing mode. Used by the BOOT button |
| 10 | COL4 | Notes B and high C | Input |
| 20 | ROW_A | Note buttons C, E, G, B | UART input |
| 21 | ROW_B | Note buttons D, F, A, high C | UART output: sends boot text, harmless here |

**Note buttons held at power-up:** they connect only to GPIO5, 6, 7, 10, 20 and 21. They cannot pull GPIO2 or GPIO9 low, so the toy boots normally.

**Do not add** external pull resistors to the COL pins or GPIO8. They would upset button reading or the boot state.

## 2. Note buttons

Each Note button connects a ROW to a COL through its own 1 k resistor:

`ROW ---- button ---- 1 k ---- COL`

| Note | ROW | COL |
| --- | --- | --- |
| C | ROW_A (20) | COL1 (5) |
| D | ROW_B (21) | COL1 (5) |
| E | ROW_A (20) | COL2 (6) |
| F | ROW_B (21) | COL2 (6) |
| G | ROW_A (20) | COL3 (7) |
| A | ROW_B (21) | COL3 (7) |
| B | ROW_A (20) | COL4 (10) |
| High C | ROW_B (21) | COL4 (10) |

On a 4-leg button, use two diagonally opposite legs, and confirm with a multimeter that they connect only when pressed.

### Why this scheme

- One pin per button and per LED needs 16 pins. Only 9 remain after the Knobs.
- Sharing one pin per note would need all three strapping pins.
- Wiring each LED to its button would prevent light animations.
- This matrix uses only stock parts, and the LEDs stay independent of the buttons.

### Which combinations work

The pairs sharing a COL are C-D, E-F, G-A and B-high C.

| Pressed | Result |
| --- | --- |
| Any one or two Note buttons | Correct |
| Any chord with at most one button from each pair | Correct, e.g. C-E-G, F-A-high C, G-B-D, C-E-G-high C |
| Both buttons of a pair plus any other button | Ambiguous: a false extra note appears, e.g. C+D+E also reads as F |

Firmware must detect the last case (two or more COLs with both notes active), keep the notes already sounding and ignore new ones until it clears.

**Optional upgrade:** eight 1N4148 diodes make every combination work. Put one in series with each button, anode towards ROW and banded end towards COL. No other change is needed.

## 3. Note LEDs

Each COL drives two LEDs, wired in opposite directions to LED_SEL (GPIO8). The long leg is the anode (+).

| Note | Color | Anode side | Cathode side | Resistor |
| --- | --- | --- | --- | --- |
| C | Red | COL1 | LED_SEL | 470 ohm |
| E | Yellow | COL2 | LED_SEL | 470 ohm |
| G | Green | COL3 | LED_SEL | 330 ohm |
| B | Red | COL4 | LED_SEL | 470 ohm |
| D | Blue | LED_SEL | COL1 | 150 ohm |
| F | White | LED_SEL | COL2 | 150 ohm |
| A | Blue | LED_SEL | COL3 | 150 ohm |
| High C | White | LED_SEL | COL4 | 150 ohm |

Put each resistor in series with its LED, on either side.

- **D, F, A and high C must be blue or white.** Their high forward voltage blocks a false path during button reading. The other four can be red, yellow or green.
- Blue and white need about 2.6 to 3.0 V, leaving little from 3.3 V. Expect about 1 to 4 mA, and some variation in brightness. Do not supply them from 5 V.
- Expected current is at most about 4 mA per LED and 20 mA on GPIO8, including the onboard LED. Do not lower the resistor values.
- The onboard LED flickers while the C, E, G, B bank is active. This is normal.

### Drive sequence

Repeat about every 2 ms:

| Step | LED_SEL | COL pins | ROW pins |
| --- | --- | --- | --- |
| 1. C, E, G, B LEDs | Low | High = on, low = off | High-impedance |
| 2. D, F, A, high C LEDs | High | Low = on, high = off | High-impedance |
| 3. Discharge, a few microseconds | High-impedance | Low | High-impedance |
| 4. Read ROW_A | High-impedance | Inputs, internal pull-down | A high, B high-impedance |
| 5. Read ROW_B | High-impedance | Inputs, internal pull-down | B high, A high-impedance |

Repeat step 3 between steps 4 and 5. Wait about 50 microseconds before each reading. High-impedance means input with no pull. Turn COLs into inputs before driving a ROW. If the sequence is wrong, the 1 k resistors limit the current to a safe level.

## 4. Knobs

`3V3 ---- Rs ---- outer pin | wiper ---- GPIO | other outer pin ---- GND`

| Knob | GPIO | Pot | Rs |
| --- | --- | --- | --- |
| Volume | 0 | 20k | 6.8 k |
| Waveform | 1 | 5k | 1.8 k |
| Filter | 3 | 50k | 18 k |
| Vibrato or echo | 4 | 100k | 33 k |

- Fit 100 nF from each wiper to GND, close to the ESP32-C3.
- Rs keeps the highest reading near 2.5 V, about where the ADC stops being accurate. Without Rs the circuit is still safe, but roughly the last quarter of the turn does little.
- If a Knob works backwards, swap the two outer connections, keeping Rs on the 3V3 side.
- Firmware must calibrate each Knob and correct its taper.
- Never connect a pot to 5 V.

## 5. Audio

### Input filter and level

```
3V3 -- R1 10 k --+
                 |
GPIO2 -----------+-- R2 4.7 k --+-- C2 100 nF -- R3 47 k --+-- LM386 pin 3
                                |                          |
                            C1 4.7 nF                  R4 2.7 k and C3 10 nF
                                |                      (each to GND)
                               GND
```

- PWM: about 78 kHz, 10 bit. The filter passes sound up to roughly 5 kHz.
- A full-scale signal gives about 80 mV peak at pin 3, well below the LM386 input limit of 0.4 V.

### LM386

| Pin | Connect to |
| --- | --- |
| 1 and 8 | Leave open (gain 20) |
| 2 (-in) | GND |
| 3 (+in) | Input filter above |
| 4 | GND |
| 5 (output) | Zobel network and C7 |
| 6 (supply) | AMP_5V |
| 7 (bypass) | C6 10 uF to GND, + at pin 7 |

- **AMP_5V:** board 5V pin, then R5 10 ohm, then pin 6. From pin 6 to GND fit C4 47 uF (+ at pin 6) and C5 100 nF, both close to the chip.
- **Zobel network:** pin 5, then R6 10 ohm, then C8 47 nF, then GND. 100 nF also works.
- **Speaker:** pin 5, then C7 220 uF (+ at pin 5), then R7 33 ohm, then speaker, then GND. C7 can be 100 to 470 uF.

The LM386M-1 needs at least 4 V, so 5 V is enough. An LM386N-4 needs at least 5 V and is not suitable. At 5 V into 8 ohm, the chip could deliver roughly 0.15 to 0.2 W (estimate). This design deliberately uses far less.

### Fixed loudness limit

R7 is the hardware limit. The volume Knob is read only by firmware and cannot bypass it.

| Case | Estimated speaker power |
| --- | --- |
| Full-scale sine | 6 mW |
| Full-scale square wave | 12 mW |
| Amplifier fully clipped by a fault | At most about 30 mW |

With an assumed speaker sensitivity of 85 dB at 1 W and 1 m, a full-scale sine gives about 74 dB at 30 cm. The real figure may differ by many dB, so it must be measured.

**Never bypass R7.** If the toy is too loud, increase it to 47, 68 or 100 ohm. Lower it only after a measurement shows there is room.

### Quiet startup

R1 holds the audio pin high during boot instead of leaving it floating. C2 blocks the steady voltage. Firmware must start with the output constantly high, fade to 50 % over about 200 ms, and then start sound at a low level. A soft thump at plug-in is possible, and R7 limits it.

## 6. Power and ground

- Power only through the board's USB socket. 3V3 comes from the board's own regulator.
- Join the LM386 and speaker grounds together, and run one wire from there to board GND. Connect the pot, C1, C3 and R4 grounds to board GND separately from the speaker return.
- Keep the wire to LM386 pin 3 short and away from the LED and speaker wires.
- R5 limits the C4 charging current to about 0.5 A for under 1 ms. Do not add a large capacitor directly to the board's 5V pin: USB allows only about 10 uF there, and the board already has some.
- Use a flameproof or fusible type for R5. A short after it could put about 2.5 W into it.

### Power budget

| Load | Radio off (normal) | Radio on by mistake |
| --- | --- | --- |
| ESP32-C3 | 40 mA | 350 mA peak |
| LEDs, one bank at a time | 20 mA | 20 mA |
| Current through pressed buttons | 10 mA | 10 mA |
| Pots and pull-up | 1 mA | 1 mA |
| Board power LED | 5 mA | 5 mA |
| LM386, fully clipped | 40 mA | 40 mA |
| **Total** | **116 mA** | **426 mA** |

Both are below 500 mA. Firmware must keep Wi-Fi and Bluetooth off.

## 7. Parts

### From stock: check values and quantities

| Part | Quantity |
| --- | --- |
| ESP32-C3 Super Mini, LM386M, 8 ohm speaker | 1 each |
| Push buttons, same type | 8 |
| LEDs: 2 red, 1 yellow, 1 green, 2 blue, 2 white | 8 |
| Pots 5k, 20k, 50k, 100k | 1 each |
| 1 k resistor | 8 |
| 150 ohm resistor | 4 |
| 470 ohm resistor | 3 |
| 330 ohm resistor | 1 |
| 10 ohm resistor (R6) | 1 |
| 33 ohm resistor, at least 0.25 W (R7) | 1 |
| 1.8 k, 2.7 k, 4.7 k, 6.8 k, 10 k, 18 k, 33 k, 47 k resistors | 1 each |
| 100 nF ceramic: 4 pots, C2, C5 | 6 |
| 4.7 nF, 10 nF, 47 nF ceramic | 1 each |
| 10 uF, 47 uF, 220 uF electrolytic, 10 V or more | 1 each |

The 2N2222 transistors and MOSFETs are not needed.

### To buy

| Part | Needed? |
| --- | --- |
| SO-8 to DIP adapter | Only if the LM386M is surface-mount, which the M suffix suggests |
| 10 ohm fusible or flameproof resistor, 0.25 W (R5) | Yes, unless in stock |
| Any missing value above | Yes |
| 8 x 1N4148 diodes | Optional, for unrestricted chords |

The TDA2822 is not a drop-in backup: its pinout and gain differ, so section 5 would need redesign.

## 8. Assumptions

- The board has the usual Super Mini pinout and an onboard LED from 3V3 to GPIO8, lit when the pin is low.
- The amplifier is an LM386M-1.
- The LEDs are ordinary two-leg types without built-in resistors.
- The Note buttons are normally open and momentary.
- The scale is C major. Firmware can change the notes, but the pairs above stay the same.
- The child's listening distance is about 30 cm.
- The 75 dB(A) limit below is a cautious project target, not proof of compliance with a toy standard.

## 9. Bring-up checks

Stop and unplug if anything gets hot or smells.

1. **Before power:** check that 5V to GND and 3V3 to GND are not shorted. Check LED, C4, C6 and C7 polarity.
2. **Board alone:** flash a test program over USB. Compare the silkscreen with section 1. If a USB-C to USB-C cable gives no power, try a USB-A to USB-C cable.
3. **Knobs:** add the pots. Each wiper must stay between 0 and about 2.6 V, and never exceed 3.3 V.
4. **Note buttons:** test every button, every pair and the chords in section 2. Confirm that C+D+E is handled as ambiguous.
5. **LEDs:** light each one alone, then all together. Repeat while holding buttons. Check button reading again with the LEDs running.
6. **Boot:** power up 10 times with no buttons held, then 10 times with all 8 held. It must start every time. Also flash once with all 8 held.
7. **Amplifier without speaker:** AMP_5V must stay at or above 4.0 V, and pin 5 must be about half of it. After C7, the voltage must settle near 0 V. For this test, connect 1 k from the C7 negative end to GND.
8. **Speaker:** start at low volume. Listen for startup thump, hum and noise from LED switching.
9. **Current:** measure the USB current with all LEDs on and maximum sound. Expect about 120 mA or less. Investigate anything above 200 mA.
10. **Loudness, required before use:** in the finished case, play a full-scale square wave at maximum volume and try several notes, since the speaker may have a loud resonance. Measure in dB(A) at 30 cm and, if closer, at the child's real distance. If any reading exceeds 75 dB(A), increase R7 and repeat. Also measure at about 2.5 cm, in case the child puts an ear to the speaker, and increase R7 if it exceeds 85 dB(A). A phone app is only a rough guide, so use a sound level meter.
11. **Heat:** after 30 minutes at maximum sound and light, R5, R7, the LM386 and the board must be comfortable to touch.

Record the results here and keep the UNTESTED mark until every check passes.
