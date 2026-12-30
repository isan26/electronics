# Session 2026-12-29: I want to create a toy synthesizer for my kid, using rotary encoders and or pote

## User

I want to create a toy synthesizer for my kid, using rotary encoders and or potentiometers but the potentiometers that I have are of different values all.
I also have push buttons and ESP 32 c3 super mini that I can use, the whole thing can work with 5 volts from a usb port. I also have LEDs and 8 ohms speakers of 50mm diameter. We can print different parts in different colors if needed.

## Crew

I've proposed a new Project, `toy-synth`, with a README, Project Instructions and a glossary. It's waiting for your approval in the Change Set, and nothing has been designed or tested yet.

**Your mixed potentiometers should be fine.** Each one is wired as a voltage divider from 3.3 V, so the ESP32 reads the knob's position rather than its resistance. Anything from about 1k to 100k should work. Linear and logarithmic types feel different when turned, but firmware can correct for that.

**Two things shape the design:**
- **Sound:** the ESP32-C3 can't drive an 8 ohm speaker directly, so you need a small amplifier module.
- **Pins:** the Super Mini has few of them. Buttons, LEDs, knobs and audio probably won't all fit directly, so we may need an I/O expander chip or a button matrix.

**Starting concept:**
- 8 note buttons playing one major scale, each with its own LED
- Up to 4 knobs: volume, waveform, filter, and vibrato or echo
- An optional encoder to choose the instrument or scale
- One 50 mm speaker in a screwed-shut, multicolor printed case

**Assumptions:**
- It runs only from USB, with no battery, and draws no more than 500 mA.
- It uses one speaker, even if you have several.
- Volume is limited in both hardware and firmware to protect your kid's hearing.

I'm waiting for your answers on your kid's age, the amplifier and your parts before starting the circuit, firmware and case.

QA: pass (full report under QA in the Crew panel)

Questions:

1. How old is your kid? This decides the small-parts safety rules, the size of the knobs and buttons, and how complex the controls should be. (asked by Lead; suggested default: 3 to 5 years: large captive knobs, 8 big note buttons, no detachable small parts)
2. Do you have an audio amplifier module (e.g. MAX98357A or PAM8403), or can you buy one? The ESP32-C3 cannot drive the speaker directly. (asked by Lead; suggested default: Buy one MAX98357A I2S amplifier module)
3. Roughly how many push buttons, LEDs (plain or addressable), encoders and potentiometers do you have, and what values are printed on the potentiometers (e.g. B10K, A100K)? (asked by Lead; suggested default: Design for 8 buttons, 8 plain LEDs, 4 potentiometers between 1k and 100k, and 1 encoder)

## User

My kid is 5 years old. I have a TDA2030A audio amp. Also LM 386M and TDA2822

## User

the amplifiers are chips,

## Crew

Thanks, bare chips are workable. Your **LM386M is the one I'd use**, so you don't have to buy an amplifier module.

| Chip | Works from 5 V USB? | Verdict |
| --- | --- | --- |
| **LM386M** | Yes, most versions run from 4 V | **Best fit.** Simple circuit with few parts, and roughly 0.2 W into 8 ohms, which should be enough for a toy and helps limit loudness. |
| **TDA2822** | Yes | Good backup. It's a stereo chip, so half would go unused with one speaker. |
| **TDA2030A** | No, it needs about 12 V or more | Not suitable. |

**What changes with a bare chip**
- **Sound signal:** the ESP32-C3 has no analog audio output, and these chips don't accept I2S. The firmware would create the sound as a fast pulse signal on one pin, and a small resistor-capacitor filter would smooth it before the amplifier.
- **Pins:** this needs one pin instead of the three for I2S, which leaves more for buttons and knobs.
- **Extra parts:** you'll need a few resistors and capacitors, including one of about 220-470 µF in series with the speaker.
- **Soldering:** the "M" usually means a small surface-mount chip, so you may need an SO-8 to DIP adapter board. If yours has long legs, it fits a breadboard directly.

**The trade-off** is a little more hiss and more soldering than with a MAX98357A module. If you'd prefer cleaner sound and simpler wiring, buying that module is still a good option.

**Assumptions**
- Your kid is 5, so I'm planning large captive knobs, 8 big note buttons and no detachable small parts.
- We use the LM386M with one speaker, unless you tell me you'd rather buy the module.
- Power is USB only, up to 500 mA in total.
- Loudness is limited in both hardware and firmware, and must be measured at your kid's listening distance before use.

I haven't designed or changed anything yet. I'm waiting for your parts count before starting the pin map and circuit, and a rough count is fine.

Questions:

1. Roughly how many push buttons, LEDs (plain or addressable), encoders and potentiometers do you have, and what values are printed on the potentiometers (e.g. B10K, A100K)? (asked by Lead; suggested default: Design for 8 buttons, 8 plain LEDs, 4 potentiometers between 1k and 100k, and 1 encoder)

## User

I have basic resistors, capacitors electrolitic and ceramic. I pot values of 1k, 50k,20k, 500k,100k, 1m, 2k, 5k. I also have transistors specially the 2n2222 and a few mosfets

## Crew

Your parts cover most of the circuit, and you have enough usable pots for all four knobs. Each pot's position sets a voltage, so the different values don't matter much.

| Pots | Use |
| --- | --- |
| **5k, 20k, 50k, 100k** | **Best choice for the four knobs**, each with a 100 nF ceramic capacitor from the middle pin to ground |
| **1k, 2k** | Good spares; they draw only about 3.3 mA and 1.7 mA from 3.3 V |
| **500k, 1M** | Best avoided, as readings are more likely to be noisy or inaccurate |

If a pot has a letter by its value, **B usually means linear and A logarithmic**. Either works, and firmware can correct the feel.

**Your other parts**
- **Resistors and capacitors:** these can make the audio filter, the supply smoothing and a fixed volume limit your kid can't turn up. Please check that you have a 220-470 µF electrolytic rated 10 V or more for the speaker.
- **2N2222:** useful for switching LEDs if they need more current than a pin should supply. They shouldn't replace the LM386M as the speaker amplifier.
- **MOSFETs:** probably not needed. Many don't switch fully on from 3.3 V, so I'd need the part numbers before using one.

**Assumptions**
- The four knobs are volume, waveform, filter, and vibrato or echo.
- The LM386M drives one speaker, with USB power only and up to 500 mA in total.
- You have at least one working pot of each value listed.

I've proposed adding these parts to your Workshop Profile, which is waiting for your approval in the Change Set. The circuit itself hasn't been designed yet. I'm waiting for your button, LED and encoder counts before starting the pin map, and rough numbers are fine.

QA: pass (full report under QA in the Crew panel)

Questions:

1. Roughly how many push buttons, LEDs and rotary encoders do you have, and are the LEDs plain (2 legs) or addressable (e.g. WS2812)? This decides the pin map, because the Super Mini has few pins. (asked by Lead; suggested default: Design for 8 push buttons, 8 plain LEDs and 1 encoder)

## User

I have a box of push buttons of different sizes, that's not a problem. For LEDs I also have a lot of them in red, green, yellow, blue and white, 5 mm and 3mm. I don't have a WS2812

## Crew

Plain LEDs and a box of buttons are enough, so the first circuit is now on paper. Everything fits on the Super Mini using 12 pins, with no expander chip. It's **untested**, and the pinout and part limits haven't been checked against datasheets, so check them against your board and parts before soldering.

| GPIO | Use |
| --- | --- |
| 0, 1, 3, 4 | Four knobs: volume, waveform, filter, vibrato or echo |
| 2 | Sound output to the LM386M |
| 5, 6, 7, 10 | Shared by the note buttons and LEDs |
| 8 | Selects which group of LEDs is lit |
| 9 | Left free for the BOOT button |
| 20, 21 | Read the note buttons |

**How it will behave**
- **Chords:** any two notes work together, and so do chords like C-E-G. Some combinations of three or more notes will drop a note. Eight 1N4148 diodes would fix that.
- **LED colors:** D, F, A and high C must be **blue or white**, or the buttons may misread. C, E, G and B can be any color.
- **Loudness:** a fixed resistor limits the speaker, and the volume knob can't bypass it. Measure the loudness before your kid uses it.
- **Power:** the estimated worst case is 116 mA with Wi-Fi off, well under the 500 mA limit.

**Please check**
1. **LM386M marking:** it should say **LM386M-1**. If it's surface-mount, you'll need an SO-8 to DIP adapter.
2. **Speaker capacitor:** 220 µF, rated 10 V or more.
3. **Amplifier supply resistor:** 10 ohm, 0.25 W, fusible or flameproof. You may need to buy this one.

**Assumptions**
- There's no encoder, since you didn't mention having any.
- The buttons are the momentary type that connect only while pressed.
- The scale is C major, and your kid listens from about 30 cm away.

The Change Set has the full circuit in `hardware/circuit.md`, matching README and glossary updates, and your buttons and LEDs added to the Workshop Profile.

If you approve it, the next step is a breadboard test with one button, one LED and the speaker, before the full firmware and case. For the case, please pick 8 matching buttons and send me their body size and height.

QA: pass (full report under QA in the Crew panel)

## User

generate an image for me to see the enclosure.

## Crew

I've drawn the enclosure as a picture with a top view and a side view: `docs/enclosure-concept.svg`. It's in the Change Set for your approval, and once approved it opens in any web browser. I can't generate photo-style images, so this is a flat, colored drawing, and I haven't been able to preview how it renders.

**What it shows**
- **Case:** a teal top with rounded corners and a dark base, about 200 x 140 x 45 mm, not counting the knobs and buttons. The base closes with screws from below.
- **Note buttons:** eight large caps along the front, C to high C, each 19 x 40 mm and held from inside.
- **Lights:** one LED above each button behind a fixed window, so it can't be pulled out. The colors match the circuit, and I matched the button caps to them.
- **Knobs:** four 25 mm orange knobs for volume, waveform, filter, and vibrato or echo.
- **Speaker:** at the back left, behind a grille of small holes.
- **USB cable:** leaves from the back and is clamped inside so it can't be yanked loose.

**Assumptions**
- All sizes are provisional, because I don't have measurements of your buttons, pots or speaker depth.
- The colors are only suggestions and depend on the filament you have.
- The case should fit flat on either of your printers, with the top, base, caps and knobs printed separately.

This is a concept picture, **not a printable model**. For the 3D model, I need:
1. The body size and total height of the 8 matching buttons you pick
2. The shaft diameter and shape (round, D-shaped or splined) of the four pots
3. The depth of the speaker

Is this the look you want, or would you change the shape, colors or layout? It's easiest to change now, before the 3D model.

QA: pass (full report under QA in the Crew panel)

## User

generate the firmware

## Crew

The first complete firmware is ready for your approval in the Change Set. It's **untested: it hasn't been compiled or run on a board**, so the first build may need small fixes, most likely in the sound output code (`pwm_out`).

**How it plays**
- **Notes:** eight notes from C5 to C6, with several at once and soft starts and stops to avoid clicks. Each note lights its LED.
- **Startup:** the sound fades in gently from a low level.
- **Stuck button:** a note held for 30 seconds fades out.

| Knob | Left to right |
| --- | --- |
| Volume | Silent to the firmware limit (60% of full scale) |
| Waveform | Sine, triangle, square, sawtooth |
| Filter | Soft to bright |
| Vibrato or echo | Vibrato on the left, off in the center, echo on the right |

**I now recommend adding the eight 1N4148 diodes.** Without them:
- Pressing C, D and E at the same moment makes no sound, and a 5-year-old using a flat hand will probably do this often.
- With C, D, E and F all held, letting go of one may not stop its note until another is released or 30 seconds pass.

If you fit them, set `HAS_NOTE_DIODES` to 1 in `firmware/include/config.h`.

**What to do next**
1. Approve the Change Set and open the `firmware` folder in PlatformIO.
2. Compile both versions, `bringup` and `toy`. If you get errors, paste them here.
3. Flash `bringup` for the breadboard test. It has USB test commands for the knobs, buttons, LEDs and sound, and `firmware/README.md` explains them.
4. Calibrate the knobs, then listen for a faint buzz, which reading the knobs could cause.
5. Flash `toy` before your kid uses it. It leaves out the test commands.

**Before your kid plays with it**, complete all the checks in section 9 of `hardware/circuit.md`, including loudness. The 60% limit is only a starting value, not a proven safe level.

**Assumptions**
- You use PlatformIO with the Arduino framework (`espressif32@6.10.0`).
- The pots are linear until you calibrate them.
- The diodes aren't fitted yet.

The pin map hasn't changed. I also updated the main README to match the firmware.

QA: pass (full report under QA in the Crew panel)

