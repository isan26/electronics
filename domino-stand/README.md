# Domino Stand

A 3D-printable stand that holds up to 10 domino tiles. Empty stands nest into each other for storage.

## Requirements

- Capacity: up to 10 tiles
- Tile size: 25 mm wide x 50 mm high x 10 mm deep
- Simple shape: a true L profile (nothing behind the Back), opening angle wider than 90 degrees, rounded edges
- Empty stands nest into a neat pile of at least 4
- Prints on a Bambu Lab P1S and an Ender 3 V3 SE

## Design

- One row of 10 tiles on a single L-shaped part, 254 mm wide x 45.23 mm deep x 27.25 mm high
- Opening angle 105 degrees (lean angle 15 degrees), Base 4 mm, Back 10 mm thick
- Fillets: 6 mm front corners, 4 mm top of the Back, 1.5 mm other exposed edges; 0.4 mm chamfer on bed edges; inside bend sharp
- Four shallow grip grooves in the base; the rear one holds the rear tile edge
- Nest up to 4 empty stands (9.59 mm forward step, 0.3 mm gap)
- About 121 g of PLA at 100 % infill

See `docs/stand-design.md` for stability figures and check results.

## Decisions

- The two-tier design was rejected as too complex.
- Stacking means empty stands nesting (confirmed by the user).
- The printer bed is big enough (confirmed by the user).
- The base behind the Back was removed (user request).

## Assumptions (to be confirmed)

- One row of 10, with tiles standing on their 25 mm edge, leaning back.
- Tiles average no more than about 25.4 mm wide, so 10 fit in the 254 mm width.
- Tiles weigh 8 to 35 g each.
- PLA, 0.4 mm nozzle, 0.2 mm layers, 100 % infill (stability relies on the weight).
- A thicker Back and more filament are acceptable in exchange for keeping push resistance.

## To check with a test print

- Tiles stay on the back and do not slide or fall forward.
- A light backward push at the top of the tiles can still tip the stand; check that this is acceptable.
- Nothing stops an end tile sliding off sideways.
- Printed stands nest without binding and the bases rest flat (watch for warping or elephant's foot).
- The 254 mm part with brim (3 mm at most) fits the Ender 3 V3 SE usable area.

## Folders

- `hardware/`: Parametric Model and printable exports
- `firmware/`: unused for this Project
- `docs/`: design notes
