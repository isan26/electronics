# Domino Stand design notes

One printed part: an L-shaped profile (Base and Back) extruded along the width, with grip grooves in the Base. It holds one Row of 10 Tiles. Empty Stands nest.

Files: `hardware/domino_stand.FCStd` (Parametric Model), `.step`, `.stl`.

## Dimensions (mm)

| Item | Value | `Params` alias |
|---|---|---|
| Tile (W x H x D) | 25 x 50 x 10 | `tile_width`, `tile_height`, `tile_depth` |
| Tile count | 10 | `tile_count` |
| Width | 254 | `width`, `side_allowance` = 4 |
| Base depth x overall depth x height | 40.18 x 42.12 x 31.53 | `base_depth`, derived |
| Wall thickness | 3 | `wall` |
| Lean angle / opening angle | 18° / 108° | `lean_angle`, `opening_angle` |
| Clearance (extra Base in front of the Back beyond a Tile) | 20 (30 in front of the Back) | `clearance`, `inner_depth` |
| Back length along its inner face | 30 | `back_length` |
| Heel (Base behind the foot of the Back) | 8 | `heel` |
| Nesting gap | 0.3 | `nest_gap` |
| Grooves: count, depth, width, pitch, end land | 4, 0.4, 2.4, 3.6, 1 | `groove_*` |
| Chamfer on the rear bottom edge | 0.4 | `foot_chamfer` |

Model tree: `Params`, Body `Stand`: `LProfileSketch`, `LProfilePad`, `GrooveSketch`, `GroovePocket`, `GrooveLinearPattern`, `RearFootChamfer`. Both sketches are fully constrained.

## Why these values

- **Lean 18°** (was 15°): the centre of gravity of a Tile is 3.0 mm behind its rear bottom edge (was 1.6 mm), so it stays on the Back more surely. A larger angle moves weight towards the rear edge of the Base.
- **Heel 8** (was 6): more rear margin. The cost is a larger nesting step.
- **Base 30 in front of the Back** (was 18): counterweight, and support under a nested pile.
- **Wall 3**: a 4 mm wall adds stand weight but also adds to the nesting step.

## Stability (calculated)

Margins are horizontal distances from the combined centre of gravity to the rear and front edges of the Base. Tiles 22 g, Stand 65 g (solid PLA). Push force is horizontal, at the top of the Tiles. "Old" is the previous 15° design.

| Tiles | Rear margin old → new | Front margin old → new | Backward table tilt to tip | Forward table tilt to tip | Backward push | Forward push |
|---|---|---|---|---|---|---|
| 0 | 7.7 → 13.2 mm | 18.6 → 26.9 mm | 38° → 58° | 62° → 73° | 0.07 → 0.16 N | 0.16 → 0.32 N |
| 1 | 7.4 → 11.7 mm | 18.9 → 28.4 mm | 26° → 42° | 50° → 65° | 0.10 → 0.19 N | 0.24 → 0.45 N |
| 3 | 7.1 → 10.3 mm | 19.2 → 29.9 mm | 19° → 29° | 43° → 59° | 0.15 → 0.25 N | 0.40 → 0.72 N |
| 10 | 6.9 → 8.7 mm | 19.4 → 31.5 mm | 15° → 20° | 38° → 53° | 0.34 → 0.46 N | 0.95 → 1.65 N |

Old forward figures are approximate. Over 8 to 35 g per Tile the new rear margin is at least 8.3 mm. A lighter print (less infill) moves it towards 7.3 mm, the margin of the Tiles alone.

A backward push is still the weak direction: about 20 to 50 gf tips the Stand.

## Single Tile (calculated)

- It rests on its rear bottom edge, in the rear groove, and against the Back.
- Friction needed under the Tile to stop it sliding forward: about 0.10 (contact at the top of the Back) to 0.20 (halfway up), ignoring the groove.
- Tilting the table forward by about 7° makes a Tile leave the Back and stand upright. It falls forward at about 11°.

## Grip grooves

Four grooves along the width, closed 1 mm from each end. A leaning Tile touches the Base only with its rear edge, so **only the rear groove holds it**. The other three are under the raised part of the Tile and matter only for a Tile stood upright or placed further forward.

## Nesting (calculated and checked in the model)

Each added Stand sits 3.00 mm higher and **10.50 mm further forward**. Its Base lies flat on the lower Base, with a 0.3 mm gap at the foot of the lower Back. It can move back 0.44 mm before touching.

Step = `wall` x (1/cos(lean) − tan(lean)) + `heel` + `nest_gap`/cos(lean) = 2.18 + 8 + 0.32.

| Stands | Height x depth (mm) | Forward-tipping margin (mm) | Table tilt to tip |
|---|---|---|---|
| 2 | 35 x 53 | 21.7 | 66° |
| 3 | 38 x 63 | 16.4 | 56° |
| 4 | 41 x 74 | 11.2 | 42° |
| 5 | 44 x 84 | 6.0 | 23° |

The step is larger than the old 8.3 mm, but the deeper Base raises the 4-Stand margin from 2.0 to 11.2 mm. A 6 mm heel would give an 8.5 mm step at the cost of rear margin. **Nest up to 4.** Nothing locks the Stands together.

## Printing

- PLA, 0.4 mm nozzle, 0.2 mm layers. Base down, no supports (the Back overhangs 18° from vertical).
- Place at 45° on both printers. Bare footprint is about 209.4 x 209.4 mm; with a 3 mm brim about 216.5 x 216.5 mm. This fits the Ender 3 V3 SE (220) with under 2 mm per side, so turn any skirt off. A 4 mm brim leaves almost no room.

## Checks

Done in FreeCAD:
- One valid solid; all features up to date.
- 10 modelled Tiles: no overlap with the Stand or each other.
- 4 nested Stands: no overlap.
- Changing `lean_angle` (15°, 22°), `wall`, `tile_count`, `clearance`, `heel`, `nest_gap` and `groove_count` one at a time rebuilds with no Tile or nesting overlap.
- STEP re-imports as one valid solid of the same volume; STL is watertight; a copy of the FCStd reopens and recomputes.

Calculated only: tipping, sliding, pile stability. Not done: slicing, test print.
