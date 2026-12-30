# Toy Synth firmware

**Status: UNTESTED.** This code has not been compiled or run on hardware. Do not give the toy to the child until every check in `../hardware/circuit.md`, section 9, passes.

## Build and flash

1. Install [VS Code](https://code.visualstudio.com/) and its PlatformIO extension.
2. Open this `firmware` folder in VS Code.
3. Connect the ESP32-C3 Super Mini with a USB data cable.
4. In the PlatformIO panel, choose an environment, then **Upload**.

| Environment | Use | Command line |
| --- | --- | --- |
| `bringup` | Building and testing: the toy plus test commands | `pio run -e bringup -t upload` |
| `toy` | The child's toy: no test commands | `pio run -e toy -t upload` |

If uploading fails, hold BOOT, press and release RESET, release BOOT, and upload again. Press RESET afterwards.

The platform version is pinned in `platformio.ini`. Newer versions need code changes.

## Knobs

| Knob | Left to right |
| --- | --- |
| Volume | Silent to the firmware limit |
| Waveform | Sine, triangle, square, sawtooth |
| Filter | Soft to bright (600 Hz to 7 kHz) |
| Vibrato or echo | Left: more vibrato. Center: off. Right: more echo |

At startup the toy is silent for about 0.2 s. The volume then rises from a low level to the Knob position over 2 s.

## Note buttons

- The notes are C5 to C6 (523 to 1047 Hz).
- With two or more COLs reading both notes, new notes are ignored until this clears. Notes already sounding continue.
- During such a combination, a released note can still read as pressed. It then stops when the combination clears. Only the diode upgrade avoids this.
- A note held for 30 s fades out, in case a button sticks. Release it to play it again.

## Test commands

Flash `bringup`, open the PlatformIO serial monitor, type `test` and press Enter. The monitor may not show what you type. In test mode the note buttons make no sound.

| Command | Action | Section 9 check |
| --- | --- | --- |
| `knobs` | Print mV and position twice per second, on/off | 3 |
| `buttons` | Print raw and accepted notes and `AMBIGUOUS`, on/off | 4, 5 |
| `led 1` to `led 8` | Light one LED | 5 |
| `leds`, `ledoff` | All LEDs on or off | 5 |
| `loud 1` to `loud 8` | **Loud:** full-scale square wave, stops after 5 min | 10 |
| `limit 1` to `limit 8` | Square wave at the firmware volume limit, stops after 5 min | 10, extra |
| `maxload` | **Loud:** all LEDs and a full-scale square wave, stops after 35 min | 9, 11 |
| `stop` | Stop the sound, leaving a steady 50 % output | 7 |
| `stats` | Audio timing, free memory and last reset reason, then reset the counters | |
| `help`, `exit` | List commands, return to normal play | |

Keep your ears away from the speaker before using `loud` or `maxload`. They ignore the volume Knob and the firmware limit, so they show the loudest sound the hardware can receive. Use `loud` for the pass or fail decision.

**When testing is finished, flash `toy`.** It contains no test commands.

### Audio timing check

Play chords and turn the Knobs for a minute, then run `test` and `stats`. Underruns must be 0. A few late ticks may be harmless, but if you hear a faint buzz, note the numbers. Reading the Knobs briefly delays the audio interrupt and is the first suspect.

## Calibrate the Knobs

1. In test mode, run `knobs`.
2. Turn each Knob fully both ways and note the lowest and highest mV.
3. In `include/config.h`, set `minMv` about 20 mV above the lowest and `maxMv` about 20 mV below the highest.
4. If a Knob works backwards, set `reversed` to `true`.
5. At half a turn the position should be about 50 %. If it is near 15 %, set the taper to `Taper::Log`. If it is near 85 %, use `Taper::ReverseLog`.
6. Flash again and check that each Knob reaches 0 % and 100 %.

## Settings

All pins and settings are in `include/config.h`, with units. The most useful are:

| Setting | Meaning |
| --- | --- |
| `MAX_VOLUME` | Firmware loudness limit. Raise it only after the loudness check passes |
| `NOTE_HZ` | Notes |
| `ATTACK_MS`, `RELEASE_MS` | How notes start and stop |
| `ECHO_MS`, `VIBRATO_MAX_DEPTH` | Effects |
| `LED_IDLE_PEAK`, `IDLE_AFTER_MS` | Idle animation |
| `HAS_NOTE_DIODES` | Set to 1 only after fitting all eight diodes |

Pins must match `../hardware/circuit.md`.

## How it works

- A timer interrupt runs 19,531 times per second. It outputs one sample and advances the matrix by one step of 51.2 microseconds.
- A high-priority task prepares sound 64 samples at a time, about 7 ms ahead. Knobs, LED animation and serial run at low priority.
- If the sound task stops, the output holds still, which is silent. The watchdog restarts the board after 3 s.

`pio test -e native` tests the note button logic on a computer. It is optional and needs a C++ compiler there.
