# Memory

- Project: 3D-printed stand holding one row of 10 domino tiles, leaning back.
- User wants a simple design that must be stackable; the earlier two-tier design was rejected as too complex.
- Shape requested by user: like an L, but with a wider angle.
- User wants a grip pattern (grooves) on the base; not in the saved design yet, to be included in the next Change Set.
- Last Change Set was rejected. Its base design: single L-shaped part, 105° opening angle, 254 mm wide x 28.7 mm deep x 32 mm high, 3 mm walls, base extends 6 mm behind the back; no tiers, lip or end walls.
- Stacking problem in that design: each nested empty stand sits 8.3 mm further forward, so the pile leans (max 4); no gap modelled, so printed parts may not nest; stands holding tiles cannot stack.
- Open question to user: stack empty stands for storage (keep simple L, rework nesting with a real gap) or stack stands with tiles in them (needs end walls or posts carrying the next stand above the 50 mm tiles; end walls would also stop end tiles sliding off)?
- Printing: must fit both of the user's printers, diagonally if needed; base down, no supports, brim recommended; the rejected design placed diagonally without a brim needs about 200 x 200 mm.
- Assumptions not confirmed by user: all 10 tiles in one row; tiles average no more than about 25.4 mm wide and weigh 8-35 g each.
- Not yet sliced or printed; test print should check backward tipping (about 0.34 N at tile tops), end tiles sliding off sideways, and stacking fit.
- Files once approved: `hardware/domino_stand.stl`, `.FCStd`, `.step`; design notes in `docs/stand-design.md`.
