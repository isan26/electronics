# Mission: Build an ATtiny85 programmer

## Why
Build and document an ESP32-C3 SuperMini programmer that can program a
socketed ATtiny85, and understand the circuit well enough to assemble and
check it.

## Success looks like
- Explain the power, ground, reset, programming, and indicator connections.
- Choose and identify the documented component values and understand their limitations.
- Check the wiring and socket supply before inserting an ATtiny85.
- Build an ATtiny85 program, upload it through avrdude, and verify the flash.
- Reuse a successfully saved image with the programmer's replay button.

## Constraints
- The actual SuperMini pin labels and physical layout must be checked before assembly.
- The current prototype has physically identified and programmed an ATtiny85.
- Button replay and saved-image persistence still need physical validation.
- The enclosure model still needs a print and fit check.

## Out of scope
- UPDI-only targets, a custom host application, and Wi-Fi programming.
