# Session 2026-12-29: Create a stand for domino tiles, it should hold up to 10 tiles, each tile is 25m

## User

Create a stand for domino tiles, it should hold up to 10 tiles, each tile is 25mm width by 50mm height by 10mm deep.

## Crew

I've proposed a new Project, `domino-stand/`, for a 3D-printable stand that holds up to 10 tiles of 25 x 50 x 10 mm. It's waiting for your approval in the Change Set. This is only the scaffold (README, Project Instructions and glossary); **the stand itself isn't modelled yet**.

I assumed the tiles stand upright with their faces towards the player, and that the stand has no electronics.

Two answers will settle the design:

1. **Which layout do you want?**
   - **Two tiered rows of 5 (my recommendation):** about 135-140 mm wide, so it fits most printer beds. The back row is raised so its tiles stay visible.
   - **One row of 10:** simpler and shallower, but at least 250 mm wide before clearances and walls. That is too wide for many printers unless it's split into two parts.
2. **What is your printer's bed size?**

If you have no preference, I suggest two tiered rows with a slight backward lean and about 1 mm of slot clearance. Once you approve the scaffold and confirm the layout, the Mechanical Specialist can model it in FreeCAD.

QA: pass

I found no blocking problems. I made one small wording fix.

**Fix proposed**
- `domino-stand/GLOSSARY.md`: "Clearance" was defined as extra slot *depth* beyond the 10 mm tile depth. "Slot depth" usually means how far down the groove goes, so it now reads "extra slot width, front to back".

**Checked**
- Tile size (25 x 50 x 10 mm) and capacity (up to 10) match across the root README, Project README, `AGENTS.md` and glossary.
- The minimum widths are right: 250 mm for one row of 10, and 125 mm for two rows of 5.
- The new table row, heading anchor and folder link in the root `README.md` are consistent.

**Minor, not blocking**
- The new root README paragraph has no closing period, unlike the other Project descriptions.
- The Project README says tiles stand "upright", while `AGENTS.md` and the glossary include a lean angle. Confirm with the user whether the tiles should be vertical or tilted slightly back.
- `firmware/` is included but marked unused, which fits a mechanical-only Project.

## User

where are the 3d model files?

## Crew

There weren't any when you asked: `hardware/` was empty because only the scaffold had been set up. The stand has now been modelled, and the files are in the Change Set. **Once you approve it, they'll be in `hardware/`:**

- `domino_stand.stl`: open this in your slicer to print
- `domino_stand.FCStd`: editable FreeCAD model, with dimensions in the `Params` spreadsheet
- `domino_stand.step`: for other CAD programs

The Change Set also adds design notes in `docs/stand-design.md` and updates `README.md`.

**Design**
- **Layout:** two tiered rows of 5, with the back row raised 35 mm. I went with my earlier recommendation because you hadn't chosen a layout yet.
- **Overall size:** 136 mm wide x 69.5 mm deep x 53.4 mm high, printed as one part. It fits a 220 x 220 mm bed.
- **Fit:** the slots are 11 mm wide, which gives 1 mm of clearance, and the tiles lean back 15°.

**Checks:** the Mechanical Specialist reports that 10 modelled tiles fit without collisions. At eye level, 36 mm of each 50 mm back-row tile is visible. By calculation, the stand doesn't tip under its own load, even with only the back row filled, but a firm knock could tip it.

**Not tested yet:** it hasn't been sliced, printed or tried with real tiles. Supports shouldn't be needed, but check the slicer preview. A bumped tile might fall forward; if so, increase `lean_angle` to 18-20° or raise `front_lip`, then export the STL again.

**Before you print:**
1. Are two rows of 5 what you want? A single row would be about 264 mm wide.
2. What is your printer's bed size?

QA: pass

I found two wording problems in the documents and staged fixes for both. They are part of the Change Set for you to approve.

**Fixed**
1. `README.md` still said tiles "stand upright (50 mm vertical)", which contradicted the 15 degree Lean angle. It now says they stand on their 25 mm edge and lean back.
2. `docs/stand-design.md` described `slot_depth` (12 mm) as the Slot depth on the rear side. In the STEP geometry, the rear face is about 14.9 mm from its own floor corner. The 12 mm is measured from the level of the front floor corner, and the table now says so.

**Checked and consistent**
- **Size:** the STEP file gives 136 x 69.5 x 53.4 mm.
- **Geometry:** the STEP file also matches the 128 mm Slot length, 11 mm Slot width, 4 mm front lip, 35 mm back rise, 15 degree lean and 18 mm rear foot.
- **Arithmetic:** the single-Row width (263.5 mm), the 11.3 degree tile balance angle and the mass estimates are correct.
- **Spot checks:** the back-Row-only weightless stability figures and the 0 degree visibility figure agree with my rough hand calculations.
- **Project Instructions:** the files are in the right folders, dimensions are in millimetres, and no electronics or firmware were added.

**Not verified**
- I could not open `domino_stand.FCStd` or `domino_stand.stl`, because my tools only read text. The named parameters, sketch constraints and STL mesh rest on the reported checks, including "Parametric check: pass".
- I did not recalculate the rest of the visibility and stability tables, the 220 cm³ volume, or the parameter-change rebuilds.
- Nothing has been sliced, test printed or fitted with real tiles, as the design notes say.

**Still for you to decide:** the two-Row layout, your printer bed size, the Clearance, and whether the 15 degree lean with a 4 mm front lip holds the tiles well enough. A test print will answer the last two.

## User

the design is too complex, make one that's simpler and can be stacked. The bed size is sufficient. I'm thinking in something that  looks like an L shape with but with a wider angle.

## Crew

I've replaced the two-tier design with a much simpler one: a single L-shaped part with a 105° opening angle that holds one row of 10 tiles. It's in the Change Set for your approval.

**Design**
- **Size:** 254 mm wide x 28.7 mm deep x 32 mm high, with 3 mm walls. It's about 54 mm high with tiles in.
- **Shape:** a flat base and a leaning back, with no tiers, lip or end walls. The base extends 6 mm behind the back, because a plain L would be close to tipping backwards when full.
- **Stacking:** empty stands nest into each other, each adding only 3 mm of height. **Stack no more than 4**, because each one sits 8.3 mm further forward and a fifth would tip the stack.
- **Printing:** print it base down, without supports. A brim helps prevent warping. If 254 mm plus the brim is too tight along one side of your bed, turn the part diagonally: without a brim, it then needs about 200 x 200 mm.

**Checks:** in the FreeCAD model, 10 tiles fit and up to 4 nested stands don't collide. Stability is calculated only, and nothing has been sliced or printed.

**Check with a test print**
- **Tipping:** the full stand is stable on its own, but a light push backwards at the top of the tiles can tip it (about 0.34 N, or 35 grams of force). If that's too easy, the base can be extended further back.
- **Tile hold:** tiles should stay put without a lip, but nothing stops an end tile sliding off sideways.
- **Nesting fit:** the model has no gap between nested stands, so print two and check they sit together properly.

**Assumptions**
- "Stacked" means nesting empty stands for storage. Stacking stands with tiles in them would need a different design.
- You want all 10 tiles in one row.
- Tiles average no more than about 25.4 mm wide and weigh 8-35 g each.

**Files, once you approve**
- `hardware/domino_stand.stl`: open this in your slicer to print
- `hardware/domino_stand.FCStd`: editable FreeCAD model
- `hardware/domino_stand.step`: for other CAD programs
- `docs/stand-design.md`: design notes

I also updated `README.md` and `GLOSSARY.md` to match the new design.

QA: pass (full report under QA in the Crew panel)

## User

to the flat face where the bottom of the tiles go, add a subtle pattern that will prevent the tiles from sliding off.

Currently we have 2 3d printers. One Bambulab P1S and a cheaper ender 3 v3 se

## Crew

I've added four shallow grooves along the width of the base, where the bottom of the tiles rests. The stand keeps its simple L shape and its size (254 x 28.7 x 32 mm), and it fits both your printers if you turn it diagonally. The grip hasn't been tested with real tiles yet.

**Pattern**
- **Size:** each groove is 0.4 mm deep and 2.4 mm wide, with 1.2 mm between grooves.
- **Sliding forward:** each tile's rear bottom edge sits in the rear groove, against the back. To slide out, it has to climb the groove's edge, and the other grooves can catch it further forward.
- **Sliding sideways:** this helps very little. The grooves are closed at the ends, but a knock can still push an end tile off. Small end walls would stop that better, but they would need designing around the stacking.
- **Rounded tiles:** the more rounded the tiles' bottom edges, the weaker the hold, especially beyond about 1.5 mm radius.
- **Stacking:** the grooves are cut into the base, so empty stands still nest as before, up to 4 high.

**Printing**

| Printer | Placement | Brim |
|---|---|---|
| Bambu Lab P1S | 45°, centred | 5 mm |
| Ender 3 V3 SE | 45°, centred | 3 mm, no skirt |

The P1S is the easier choice because it has more room around the part. On the Ender, check in the slicer preview that the purge line doesn't cross the stand.

**Checks:** in the FreeCAD model, 10 tiles seat without collisions and 2 to 4 stands nest correctly. Printer fit is calculated from the nominal bed sizes, and nothing has been sliced or printed. A light backward push at the top of the tiles can still tip the stand.

**Test first:** print a short piece, about two tiles wide, to try the grip. Print two of them to check nesting as well. If the grip is too weak, increase `groove_depth` in the FreeCAD model.

**Assumptions**
- You're using a 0.4 mm nozzle, 0.2 mm layers and PLA.
- Tiles average no more than 25.2 mm wide, slightly tighter than before, so the end tiles fit inside the closed grooves.

**In the Change Set for your approval**
- The updated model, STEP and STL files in `hardware/`, with the STL being the one to slice.
- Updated design notes and `README.md`.
- Both printers added to your Workshop Profile, so the Crew won't need to ask about bed size again.

QA: pass (full report under QA in the Crew panel)

## User

it needs to be stackable

## Crew

You're right that the stacking was weak. I had assumed "stackable" meant nesting empty stands, and even then each stand sat 8.3 mm further forward than the one below, so the pile leaned and was limited to 4. With tiles in them, the stands couldn't stack at all.

I've asked you one question about how you want them to stack, because the answer decides the shape:

- **Empty stands, for storage:** the simple L shape can stay, but I'd have the nesting reworked so the pile is steadier and there's a real gap between the parts. The current model has none, so printed stands may not fit together properly.
- **Stands with tiles in them:** this needs supports that carry the next stand above the 50 mm tiles, such as end walls or posts. It would be less minimal than a plain L, but end walls would also stop the end tiles sliding off sideways.

I haven't changed anything yet. Because the last Change Set was rejected, the grip grooves and your two printers weren't saved either. I'll include both in the next one.

**Assumptions for the next version**
- It still holds one row of 10 tiles, leaning back, in a shape as close to a simple L as stacking allows.
- You still want the grip pattern on the base.
- It must fit both the Bambu Lab P1S and the Ender 3 V3 SE, turned diagonally if needed.

Questions:

1. How should the stands stack? (A) Empty stands fit closely into each other for storage, or (B) stands with tiles in them stack on top of each other, like shelves? If you can, also say how many you want to stack. (asked by Lead; suggested default: A: empty stands fit closely into each other for storage, in a neat pile of at least 4)

## User

Option A, also, just do an L shape with a wider angle and handle the center of gravity so the tiles don't flip

## Crew

I've reworked the stand as a plain L with a wider 108° angle and moved the centre of gravity well inside the base. By calculation, it won't tip either way on a level table with 0 to 10 tiles. **A light backward push at the top of the tiles can still knock it over**, though it takes more force than before. Nothing has been sliced or printed yet.

**Design**

| | Previous | New |
|---|---|---|
| Opening angle | 105° | **108°** |
| Size (W x D x H) | 254 x 28.7 x 32 mm | **254 x 42.1 x 31.5 mm** |
| Base behind the back | 6 mm | **8 mm** |
| Base in front of the back | 18 mm | **30 mm** |

It also has four 0.4 mm grooves in the base for grip. Only the rear one touches a leaning tile.

**Tipping (calculated with 22 g tiles)**

| | Previous | New |
|---|---|---|
| Backward push to tip, 10 tiles | 0.34 N | **0.46 N** (about 47 grams of force) |
| Backward push to tip, 1 tile | 0.10 N | **0.19 N** (about 19 grams of force) |
| Backward table tilt to tip, 10 tiles | 15° | **20°** |

Each tile also rests more firmly against the back. However, one can fall forward if the table tilts forward about 11°.

**Stacking empty stands**
- **Pile:** stack up to 4. That pile is 41 mm high x 74 mm deep and much steadier than before, with an 11.2 mm tipping margin instead of 2 mm.
- **Fit:** there is now a 0.3 mm gap, so printed stands should nest without jamming.
- **Trade-off:** the pile still isn't vertical. Each stand sits 10.5 mm further forward than the one below (it was 8.3 mm), because the longer rear base that helps prevent tipping also pushes the next stand forward.

**Printing**
- Print it base down, without supports, turned 45° on the bed.
- The P1S is the easier choice. On the Ender 3 V3 SE, a 3 mm brim leaves under 2 mm per side, so turn off the skirt and check that the purge line doesn't cross the part.

**Test first:** print two short pieces, about two tiles wide. Use them to check the grip, how easily they tip and how they nest. End tiles can still slide off sideways because there are no end walls.

**Assumptions**
- All 10 tiles stand in one row on their 25 mm edge.
- Tiles weigh 8–35 g and average no more than about 25.4 mm wide.
- You're printing in PLA with a 0.4 mm nozzle and 0.2 mm layers.

**In the Change Set for your approval**
- `hardware/domino_stand.stl`: open this in your slicer
- `hardware/domino_stand.FCStd` and `hardware/domino_stand.step`: the editable model and a version for other CAD programs
- Updated `docs/stand-design.md`, `README.md` and Project memory

QA: fail (full report under QA in the Crew panel)

## User

The current shape as a y shape instead of an L shape, the trailing part is not needed since the base is wide. Update the design and remember to add fillets to the edges

Attachments: pasted-2026-12-29-192001.png

## Crew

The stand is now a true L: nothing sticks out behind the back, and the edges are rounded. By calculation, it stays upright on a level table with 0 to 10 tiles, but **only a light backward push is needed to tip it**, about the same as before. It hasn't been sliced or printed yet.

The trailing part was helping to stop the stand tipping backwards. To make up for removing it, the back is now thicker, shorter and slightly more upright.

| | Previous | New |
|---|---|---|
| Size (W x D x H) | 254 x 42.1 x 31.5 mm | **254 x 45.2 x 27.3 mm** |
| Opening angle | 108° | **105°** |
| Base / back thickness | 3 / 3 mm | **4 / 10 mm** |
| Plastic (solid PLA) | 65 g | **121 g** |
| Backward push to tip, 10 tiles | 0.46 N | **0.47 N** (about 48 grams of force) |
| Backward push to tip, 1 tile | 0.19 N | **0.21 N** (about 21 grams of force) |
| Backward table tilt to tip, 10 tiles | 20° | **19°** |
| Forward table tilt before a tile leaves the back | 7° | **about 4°** |

**Edges**
- **Fillets:** 6 mm on the front corners, 4 mm along the top of the back, and 1.5 mm on the front top edge and the ends.
- **Bottom edges:** these have a 0.4 mm chamfer, which prints more cleanly against the bed.
- **Left sharp:** the inside of the L, so tiles can sit fully back, and the grip grooves.

**Stacking:** four empty stands still nest, with a 0.3 mm gap. The pile is 39 mm high x 74 mm deep and is steadier than before, though each stand still sits 9.6 mm further forward than the one below.

**Printing**
- **Use 100% infill.** The plastic's weight helps keep the stand upright. At about half that weight, the push needed with 10 tiles drops to 0.38 N.
- Print it base down at 45°, without supports. On the Ender 3 V3 SE, use a 3 mm brim at most and turn the skirt off.
- First print two short pieces, about two tiles wide, to check tipping, grip and nesting. End tiles can still slide off sideways.

**If FreeCAD is open:** close the older document named `domino_stand` **without saving**, or it could overwrite the new model. The new one is `domino_stand_L`. If you change several dimensions in a row, the 1.5 mm fillet may break and need its edges reselected.

**Checks:** the Mechanical Specialist reports that 10 tiles and 4 nested stands fit without collisions in FreeCAD, and that the STL is watertight.

**Assumptions**
- Tiles weigh 8–35 g (22 g in the table) and average no more than about 25.4 mm wide.
- You're using PLA, a 0.4 mm nozzle and 0.2 mm layers.
- You're happy to use nearly twice the plastic to avoid the trailing part.

**In the Change Set for your approval**
- `hardware/domino_stand.stl` to slice, plus the updated `.FCStd` and `.step` files.
- Updated design notes, `README.md`, glossary and Project memory.
- If a `.FCBak` file appears, it's only a leftover backup and isn't needed.

QA: pass (full report under QA in the Crew panel)

