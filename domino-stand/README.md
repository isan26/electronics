# Domino Stand

A 3D-printable stand that holds up to 10 domino tiles. Empty stands nest into each other for storage.

## Requirements

- Capacity: up to 10 tiles
- Tile size: 25 mm wide x 50 mm high x 10 mm deep
- Simple shape: an L profile with an opening angle wider than 90 degrees
- Stackable

## Design

- One row of 10 tiles on a single L-shaped part, 254 mm wide x 28.66 mm deep x 31.98 mm high
- Opening angle 105 degrees (lean angle 15 degrees), wall thickness 3 mm
- The base extends 6 mm behind the back so the loaded stand does not tip backwards easily
- Nest no more than 4 empty stands

See `docs/stand-design.md` for details and check results.

## Decisions

- The two-tier design was rejected as too complex.
- The user confirmed that the printer bed is big enough. The bed dimensions are not recorded.

## Assumptions (to be confirmed)

- One row of 10, with tiles standing on their 25 mm edge, leaning back, faces visible to the player.
- "Stackable" means empty stands nest for storage, not that loaded stands pile up.
- Tiles average no more than about 25.4 mm wide, so 10 fit in the 254 mm width.
- Tiles weigh 8 to 35 g each.
- The stand is a passive, 3D-printed part with no electronics or firmware.

## To check with a test print

- Tiles stay in place without a front lip.
- The stand is steady enough in normal use: a light backward push at the top of the tiles can tip it.
- Printed stands nest properly. The nesting faces are modelled with no gap.

## Folders

- `hardware/`: Parametric Model and printable exports
- `firmware/`: unused for this Project
- `docs/`: design notes
