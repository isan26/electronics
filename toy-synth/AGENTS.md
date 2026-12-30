# Project Instructions: Toy Synth

## Goal

A safe, sturdy and fun synthesizer for a child. Prefer simple and robust over feature-rich.

## Fixed constraints

- Controller: ESP32-C3 Super Mini.
- Power: 5 V from USB. No battery unless the user asks for one.
- Speaker: 8 ohm, 50 mm diameter.
- Use the user's existing push buttons, LEDs, potentiometers and encoders where practical.
- Printers: see the Workshop Profile.

## Electronics

- ESP32-C3 GPIOs are 3.3 V only. Never apply 5 V to a pin.
- Wire potentiometers as voltage dividers from 3.3 V. Their values differ, so do not rely on a specific resistance.
- Use ADC1 pins (GPIO0 to GPIO4) for analog inputs. Avoid ADC2 (GPIO5).
- Treat GPIO2, GPIO8 and GPIO9 as strapping pins: check their boot state before using them.
- Drive the speaker through an amplifier, never from a GPIO.
- Keep the total current within 500 mA unless a stronger supply is agreed.
- Keep the pin map in one document under `hardware/` and keep firmware consistent with it.

## Firmware

- Sound must start promptly when a button is pressed, without clicks or dropouts.
- Smooth potentiometer readings and support per-knob calibration and taper correction.
- Limit maximum volume in firmware, and start at a low level.

## Child safety

- No small detachable parts. Knobs and button caps must be captive or firmly retained.
- Close the case with screws. No accessible electronics, sharp edges or pinch points.
- Provide strain relief for the USB cable.
- Limit loudness in hardware as well as firmware, and check it at the child's listening distance.

## Documentation

- Use metric units.
- Mark untested designs as untested, and record assumptions.
- Use the terms in `GLOSSARY.md`.
