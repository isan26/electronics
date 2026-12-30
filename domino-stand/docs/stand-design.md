# Domino Stand design notes

One printed part: a true L profile (Base and Back, no Base behind the Back) extruded along the width, with grip grooves in the Base and rounded edges. It holds one Row of 10 Tiles. Empty Stands nest.

Files: `hardware/domino_stand.FCStd` (Parametric Model), `.step`, `.stl`.

## Dimensions (mm)

| Item | Value | `Params` alias |
|---|---|---|
| Tile (W x H x D) | 25 x 50 x 10 | `tile_width`, `tile_height`, `tile_depth` |
| Tile count | 10 | `tile_count` |
| Overall width x depth x height | 254 x 45.23 x 27.25 | `width`, derived |
| Base depth (sharp profile) | 39.28 | `base_depth` |
| Flat contact with the table, front to back | 38.48 | derived |
| Base thickness / Back thickness | 4 / 10 | `base_thickness`, `back_thickness` |
| Lean angle / opening angle | 15° / 105° | `lean_angle`, `opening_angle` |
| Clearance | 20 (30 in front of the Back) | `clearance`, `inner_depth` |
| Back length along its inner face | 25 | `back_length` |
| Nesting gap / nesting step | 0.3 / 9.59 | `nest_gap`, `nest_step` |
| Grooves: count, depth, width, pitch, end land | 4, 0.4, 2.4, 3.6, 1.6 | `groove_*` |
| Print mass, solid PLA | about 121 g | |

Model tree: `Params`, Body `Stand`: `LProfileSketch`, `LProfilePad`, `GrooveSketch`, `GroovePocket`, `GrooveLinearPattern`, `FrontCornerFillet`, `BackTopFillet`, `OutlineFillet`, `BedChamfer`.

## Edge treatment

| Edges | Treatment | `Params` alias |
|---|---|---|
| Two front vertical corners | 6 mm fillet | `corner_fillet` |
| Top of the Back, front and rear edges | 4 mm fillet | `top_fillet` |
| Front top edge of the Base, its corner arcs, and the outline of both end faces (Base and Back) | 1.5 mm fillet | `edge_fillet` |
| All edges on the bed, including the rear edge (outer corner of the L) | 0.4 mm chamfer | `bed_chamfer` |
| Inside of the L bend | sharp: a fillet would hold the rear Tile edge out of its seat | |
| Groove edges | sharp: 0.4 mm deep grip detail | |

A bed-edge fillet prints poorly, and a large one on the rear edge would move the tipping line forward. `top_fillet` must stay below half of `back_thickness`.

## Why these values

- **No heel:** the Back's outer face runs straight to the bed.
- **Back 10 thick:** moves the tipping line back and adds weight. A 6 mm Back gives only about 0.23 N backward push at 10 Tiles and 0.10 N at 1, about half of the previous design.
- **Base 4 thick:** some counterweight.
- **Lean 15°:** more margin than 18°. A Tile balances at 11.3°, so it has less reserve against leaving the Back.
- **Back length 25:** the top of the Back adds weight far to the rear.

## Stability (calculated)

Tiles 22 g, Stand 121 g (solid PLA). Push is horizontal at the top of the Tiles. "Previous" is the 18° design with the heel (65 g).

| Tiles | Rear margin, previous → new | Rear table tilt | Backward push | Front margin | Forward tilt | Forward push |
|---|---|---|---|---|---|---|
| 0 | 13.2 → 8.1 mm | 58° → 40° | 0.16 → 0.18 N | 30.4 mm | 72° | 0.66 N |
| 1 | 11.7 → 8.0 mm | 42° → 32° | 0.19 → 0.21 N | 30.5 mm | 67° | 0.78 N |
| 3 | 10.3 → 7.9 mm | 29° → 25° | 0.25 → 0.26 N | 30.6 mm | 62° | 1.03 N |
| 10 | 8.7 → 7.6 mm | 20° → 19° | 0.46 → 0.47 N | 30.9 mm | 54° | 1.89 N |

- Push resistance is about the same as before. **Rear margin and table tilt are worse.**
- Worst case over 8 to 35 g: rear margin 7.55 mm, tilt 17.4°, push 0.18 N (empty).
- At half the solid mass (light infill): rear margin 7.46 mm, tilt 15.9°, push 0.09 N empty, 0.38 N with 10 Tiles of 22 g. **Print at 100 % infill.**
- The Tiles alone sit 7.4 mm inside the rear contact edge, so partial loads do not tip the Stand at rest.

## Single Tile (calculated)

- It rests on its rear bottom edge, in the rear groove, and against the Back.
- Tilting the table forward by about 4° makes a Tile leave the Back and stand upright (previously about 7°). It falls forward at about 11°.
- Only the rear groove holds a leaning Tile.

## Nesting (checked in the model)

Each added Stand sits 4 mm higher and 9.59 mm further forward.

| Stands | Height x depth (mm) | Forward-tipping margin (mm) | Table tilt to tip |
|---|---|---|---|
| 2 | 31 x 55 | 25.6 | 65° |
| 3 | 35 x 64 | 20.8 | 56° |
| 4 | 39 x 74 | 16.0 | 45° |
| 5 | 43 x 84 | 11.2 | 32° |

A pile of 4 is the checked size. Nothing locks the Stands together.

## Printing

- PLA, 0.4 mm nozzle, 0.2 mm layers, 100 % infill. Base down, no supports (the Back overhangs 15°).
- Place at 45°. Footprint about 208.5 x 208.5 mm; with a 3 mm brim about 216 x 216 mm. Fits the P1S and the Ender 3 V3 SE (220, under 2.5 mm per side; turn the skirt off).

## Checks

Done in FreeCAD:
- One valid solid; all features up to date.
- 10 modelled Tiles: no overlap with the Stand or each other.
- 4 nested Stands: no overlap.
- STL is watertight; STEP re-imports as one valid solid.
- On a fresh copy of the saved file each, these single changes rebuild with no Tile or nesting overlap: `lean_angle` 13° and 17°, `back_thickness` 9, `base_thickness` 5, `tile_count` 8, `clearance` 16, `groove_count` 3, `nest_gap` 0.4, `top_fillet` 3, `corner_fillet` 4, `edge_fillet` 1, `bed_chamfer` 0.3, `back_length` 30.

Known limit: in an earlier test with several edits in a row in one session, `OutlineFillet` failed (its edge selection was lost). The fillet was rebuilt afterwards; edits in a row were not retested. If it shows an error, reselect its edges.

Calculated only: tipping, sliding, pile stability. Not done: slicing, test print.
