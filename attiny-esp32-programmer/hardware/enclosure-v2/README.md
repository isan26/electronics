# ATtiny85 programmer enclosure — v2

Two-piece, screw-ear enclosure built from the sketch in
`../../pictures/IMG_0670.HEIC`. The base holds the perfboard on a solid bed;
the transparent lid covers the components and is fastened with four M3 screws
into brass heat-set inserts in external corner ears.

## Files

- `build_enclosure.py` — builds the parametric FreeCAD document and exports.
- `enclosure_v2.FCStd` — editable FreeCAD model (open this to modify).
- `enclosure_v2.step` — assembled base and lid.
- `enclosure_v2_base.stl` — base, floor on the bed.
- `enclosure_v2_lid.stl` — lid, roof on the bed (print in clear PLA+).
- `test_enclosure.py` — geometry/fit checks.

## Editing

All dimensions live in the **Params** spreadsheet. The **Base** and **Lid**
PartDesign bodies contain numbered features (`S01_Shell`, `S04_Bed`,
`S05_Esp32Pocket`, `L04_AttinyOpening`, …) whose sizes and positions are
expressions referencing the spreadsheet. Change a value, press Recompute, and
the model rebuilds. Each feature in the tree is one construction step.

## Key dimensions

- Perfboard 54 × 43 × 1.3 mm, USB-C on a 54 mm edge, projecting 2 mm.
- ESP32-C3 17 × 23 mm, 17 mm from the left / 20 mm from the right edge
  (component side up), underside 2.9 mm below the perfboard; USB-C goes a
  further 1.3 mm deeper.
- 0.4 mm board clearance, 2 mm walls, 2.8 mm floor, 3 mm bed, 1.6 mm roof.
- ESP32 pocket through the bed (1 mm clearance); USB pocket 4.5 mm deep, leaving
  1.3 mm of floor; USB-C cable notch 12.5 mm wide, open to the top of the base.
- Body 58.8 × 47.8 mm; 71.8 × 60.8 mm over the ears; 16.7 mm tall assembled.
- Ears Ø10 mm: Ø4.2 × 5.7 mm insert bores in the base, Ø3.4 holes with Ø6.2
  counterbores in the lid (4 mm under the head). Use M3 × 10–12 mm screws.
- Lid: plain rectangular cavity 6 mm deep under a 1.6 mm roof (7.6 mm total,
  `LidDepth` in Params); the pushbutton passes through its opening. ATtiny
  socket opening 16 × 18 mm, Ø9 mm button opening, LEDs visible through
  the clear roof.

## Rebuild and test

```sh
FC="$HOME/AppImages/freecad.appimage --appimage-extract-and-run freecadcmd"
$FC -c "import sys; sys.path.insert(0, '.'); import build_enclosure; build_enclosure.build()"
$FC test_enclosure.py
```

Run both from this directory. In the FreeCAD GUI you can instead run
`build_enclosure.py` as a macro.
