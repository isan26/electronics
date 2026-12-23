# ATtiny85 programmer enclosure

This FreeCAD model is a two-piece enclosure for the perfboard programmer. The
component side faces the lid; the ESP32-C3 is soldered to the copper side and
faces the base floor. A USB-C opening is in the base at the board's USB edge.
Four M3 screws join the lid to brass heat-set inserts in the base.

The outside dimensions are 76 x 49 x 19.4 mm, excluding screws. The lid is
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

1. **Base:** floor and walls; 2 mm rounded outside vertical corners; flat
   support bed with an ESP32 cutout; four insert bosses; insert pilot bores;
   lid-key reliefs; and the USB-C side opening.
2. **Lid:** blank; 2 mm rounded outside vertical corners; hollow cavity and
   roof; oversized ATtiny and pushbutton openings; alignment ribs; reinforced
   screw pads; M3 clearance holes and counterbores.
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
- Measured thicknesses: perfboard 1.3 mm; ESP32 board plus perfboard 4.2 mm;
  USB-C, ESP32 board and perfboard 5.5 mm. The assumed underside projection
  for the flat bed is 3 mm, including solder joints.
- ESP32 board footprint: 18 x 23 mm. Its centered position at the USB edge is
  approximate and must be checked. The ESP32 cutout has 1 mm clearance at
  its sides and inner end and opens toward the USB edge.
- USB connector housing: 9 mm wide x 3.4 mm long, with an assumed 2 mm
  projection beyond the perfboard edge. Its height and exact position remain
  approximate.
- ATtiny socket height without the chip: 6 mm. Pushbutton/perfboard height:
  13.3 mm. LED/perfboard height: 8 mm.
- Component offsets are entered from the component-side view, measured from
  the left edge and the USB-C edge: socket center (31, 33) mm; button opening
  center (15, 36) mm; yellow LED center (13.4, 11) mm; red LED center
  (48.5, 26) mm. The button opening was moved 3 mm away from the USB edge
  after the first fit check.
- The socket opening is 16 x 18 mm and the button opening is 9 mm diameter to
  allow for placement measurement error. Confirm the ATtiny can be inserted
  and removed through the socket opening.
- The USB-C slot is 12.5 x 6.5 mm. Check that the plug fits and that its shell
  aligns with the port; the connector body dimensions were not measured.
- The board has no mounting holes. A flat bed sits 3 mm below the perfboard
  underside, with a cutout around the ESP32 open toward USB. The 3 mm uniform
  projection is a simplifying assumption: actual solder joints and wires are
  irregular, so the bed may press on them or leave gaps. Check that the board
  rests securely without stressing components or shorting solder joints.
  The ESP32 and USB-C fit-reference positions are approximate. The USB
  connector has only 0.6 mm nominal floor clearance, and the board's far edge
  has 1.2 mm nominal wall clearance; verify fit before final printing.
- Insert bores are 4.0 mm diameter by 5.0 mm deep. Measure the actual brass
  inserts and adjust `INSERT_PILOT_DIAMETER` and `INSERT_PILOT_DEPTH` if needed.
  The lid has 3.3 mm screw clearance holes and 6.2 mm counterbores; M3 x 14 mm
  screws suit the current stand-off geometry. Local 3 mm thick pads reinforce
  the lid around the counterbores.

Print the base flat on its bottom and the lid in the supplied orientation. The
lid roof is 1.5 mm thick except at the reinforced screw pads; tune clearances
for the printer and verify fit before
printing the final enclosure.
