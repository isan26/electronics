# ATtiny85 programmer enclosure

This FreeCAD model is a two-piece enclosure for the perfboard programmer. The
component side faces the lid; the ESP32-C3 is soldered to the copper side and
faces the base floor. A USB-C opening is in the base at the board's USB edge.
Four M3 screws join the lid to brass heat-set inserts in the base.

The outside dimensions are 76 x 64 x 22.4 mm, excluding screws. The lid is
intended for transparent PLA+ so the LEDs can be seen through its solid roof.
Only the ATtiny socket and pushbutton have roof openings; neither LED has an
opening.

## Files

- `generate_enclosure.FCMacro` — regenerates the model and all exports.
- `attiny_programmer_enclosure.FCStd` — native FreeCAD document with numbered
  construction snapshots, design parameters, and hidden fit references.
- `attiny_programmer_enclosure.step` — assembled base and lid.
- `enclosure_base.stl` — base tray, bottom face on the print bed.
- `enclosure_lid.stl` — lid pre-oriented with its outside roof face on the bed.

## FreeCAD construction history

Expand **Base tray - construction steps** and **Lid - construction steps** in
the model tree. Each numbered feature is a cumulative shape snapshot; hide the
latest feature and show an earlier one to inspect a step.

1. **Base:** floor and walls; 2 mm rounded outside vertical corners; board
   support rails; four insert bosses; insert pilot bores; lid-key reliefs; and
   the USB-C side opening.
2. **Lid:** blank; 2 mm rounded outside vertical corners; hollow cavity and
   roof; oversized ATtiny and pushbutton openings; alignment ribs; M3
   clearance holes and counterbores.
3. **Fit references:** toggle the hidden group to view the board and estimated
   component envelopes. Running the macro in the FreeCAD GUI gives the lid a
   pale-blue translucent preview; this display effect is not part of the STL.
   Use transparent PLA+ when printing.

To regenerate, open `generate_enclosure.FCMacro` in FreeCAD and run it. The
design parameters and component offsets near the top of the macro are the
source values.

## Measured inputs and remaining fit checks

- Perfboard: 54 x 43 mm. With the USB-C connector, the overall length at that
  edge is 45 mm (about 2 mm of connector projection).
- ESP32/perfboard stack on the copper side: 2.5 mm; USB-C/perfboard stack:
  5.5 mm.
- ATtiny socket height without the chip: 6 mm. Pushbutton/perfboard height:
  13.3 mm. LED/perfboard height: 8 mm.
- Component offsets are entered from the component-side view, measured from
  the left edge and the USB-C edge: socket center (31, 33) mm; button center
  (15, 33) mm; yellow LED center (13.4, 11) mm; red LED center (48.5, 26) mm.
- The socket opening is 16 x 18 mm and the button opening is 9 mm diameter to
  allow for placement measurement error. Confirm the ATtiny can be inserted
  and removed through the socket opening.
- The USB-C slot is 12.5 x 6.5 mm. Check that the plug fits and that its shell
  aligns with the port; the connector body dimensions were not measured.
- The board has no mounting holes. The base uses narrow edge rails; check that
  the rails do not press on solder joints or wires on the copper side. The
  ESP32 and USB-C envelopes in the fit-reference group are approximate.
- Insert bores are 4.0 mm diameter by 5.0 mm deep. Measure the actual brass
  inserts and adjust `INSERT_PILOT_DIAMETER` and `INSERT_PILOT_DEPTH` if needed.
  The lid has 3.3 mm screw clearance holes and 6.2 mm counterbores; M3 x 14 mm
  screws suit the current stand-off geometry.

Print the base flat on its bottom and the lid in the supplied orientation. The
lid roof is 3 mm thick; tune clearances for the printer and verify fit before
printing the final enclosure.
