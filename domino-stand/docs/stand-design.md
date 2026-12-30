# Domino Stand design notes

One printed part: an L-shaped profile (base and back) extruded along the width. It holds one Row of 10 Tiles, and empty Stands nest.

Files: `hardware/domino_stand.FCStd` (Parametric Model), `.step`, `.stl`.

## Dimensions (mm)

| Item | Value | `Params` alias |
|---|---|---|
| Tile (W x H x D) | 25 x 50 x 10 | `tile_width`, `tile_height`, `tile_depth` |
| Tile count | 10 | `tile_count` |
| Width | 254 (2 spare at each end) | `width`, `side_allowance` = 4 |
| Overall depth x height | 28.66 x 31.98 | derived |
| Wall thickness | 3 | `wall` |
| Lean angle / opening angle | 15° / 105° | `lean_angle`, `opening_angle` |
| Clearance (flat base in front of a Tile) | 8 (base in front of the back: 18) | `clearance`, `inner_depth` |
| Back length along its inner face | 30 | `back_length` |
| Heel (base behind the back) | 6 | `heel` |
| Base depth | 26.30 | `base_depth` |
| Height with Tiles | 53.9 | derived |

Model tree: `Params`, Body `Stand` with `LProfileSketch` (fully constrained) and `LProfilePad`.

The Stand has no Slot: Clearance here is the spare flat base in front of the Tiles.

## Departure from a plain L

The base runs 6 mm behind the foot of the back (the heel). The centre of gravity of a leaning Tile is 1.64 mm behind its rear bottom edge. Without the heel the full-load margin is only 0.95 mm; with it, 6.9 mm. There is no lip, groove, rib or end wall.

## Backward tipping (calculated)

Margin is the horizontal distance from the centre of gravity of Stand plus Tiles to the rear edge of the base. Stand mass 53 g (solid PLA). Tile mass is assumed, 22 g typical.

| Tiles (22 g) | Margin (mm) | Table tilt to tip |
|---|---|---|
| 0 | 7.7 | 38° |
| 1 | 7.4 | 26° |
| 3 | 7.1 | 20° |
| 10 | 6.9 | 16° |

Over 8 to 35 g per Tile the margin is at least 6.8 mm. A lighter print (less infill) does not take it below 6.7 mm, the margin of the Tiles alone.

A backward push at the top of the Tiles tips the Stand easily: about 0.1 N (10 gf) with one Tile, 0.34 N with ten 22 g Tiles.

## Tile retention (calculated)

A leaning Tile rests on its rear bottom edge and the back. The friction coefficient needed to stop it sliding forward is 0.05 with contact at the top of the back, or 0.11 with contact halfway up. Plastic on PLA is expected to exceed this, so no lip is used. This is not tested with real Tiles.

## Nesting

Each added Stand sits **3.00 mm higher and 8.30 mm further forward** than the one below. Its base lies on the lower base, and its rear edge meets the foot of the lower back.

| Stands | Height x depth (mm) | Smallest forward-tipping margin (mm) |
|---|---|---|
| 2 | 35 x 37 | 10.3 |
| 3 | 38 x 45 | 6.1 |
| 4 | 41 x 54 | 2.0 |
| 5 | 44 x 62 | -2.2 (tips) |

**Nest no more than 4; 3 is comfortable.** The forward step is what limits the stack. A 4 mm heel would give a 6.3 mm step and allow a taller stack, but would reduce the backward-tipping margin by about 2 mm.

Nothing locks the Stands together: an upper one can be slid forward off the stack.

## Printing

- Base flat on the bed. The back overhangs 15° from vertical, so no supports are needed.
- A brim is suggested against warping on the 254 mm length.

## Checks

Run in FreeCAD (boolean and geometry checks):
- Body is one valid solid; sketch fully constrained.
- 10 modelled Tiles: zero overlap with the Stand and with each other.
- 2, 3 and 4 nested Stands: zero overlap. Moving the upper Stand 0.2 mm down or back does create overlap, so they are in contact.
- Rebuild and overlap checks with `lean_angle` 18°, `wall` 4, `tile_count` 8, `clearance` 12 and `heel` 4, each changed alone.
- STEP re-imported as one valid solid; STL is watertight; a copy of the FCStd reopened and recomputed.

Calculated only: tipping, sliding and stack stability.

Not done: slicing, test print, fit and friction with real Tiles.

## Assumptions

- One Row of 10, Tiles standing on the 25 mm edge.
- "Stackable" means empty Stands nest for storage.
- Tile mass 8 to 35 g.
- Tiles are no wider than about 25.4 mm on average; wider ones use up the 4 mm side allowance. Nothing stops an end Tile sliding off sideways.
- The nesting faces are modelled with zero gap; the printed fit is untested.
