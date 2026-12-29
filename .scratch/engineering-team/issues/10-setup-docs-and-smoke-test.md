# 10: Setup docs and manual smoke test

**What to build:** A README for the Engineering Team that takes me from a fresh checkout to a working app. It covers prerequisites (KiCad 9, the FreeCAD AppImage with the MCP add-on, Node, uv), `.env` setup, the KiCad server setup script, and starting the app. Then a recorded manual smoke test with real Claude models, FreeCAD and KiCad on a throwaway Project: generate a small enclosure as a Parametric Model and a simple schematic, review and approve the Change Set, then check History and Memory. Add Engineering Team to the root README only if it should be listed; it isn't a Project.

**Blocked by:** 04, 06, 07, 08, 09

**Status:** ready-for-human

- [x] The README covers prerequisites, setup and starting the app
- [ ] The smoke test is done and recorded in this ticket's comments, including any issues found
- [x] The throwaway Project is deleted afterwards

## Comments

**Docs (done):** `engineering-team/README.md` now covers prerequisites, `.env`, `scripts/setup-kicad-mcp.sh`, frontend build, starting the app (and a no-browser `uvicorn --factory` variant), Specialists, Change Set/approval, `.crew/` layout (Sessions, History, Memory, staging), tests and known limitations. Root README: a one-line "Tool (not a Project)" note under the intro, not an index row — placed there rather than at the end because the scaffold appends new Project sections at the end of the file. The Catalog already excludes `engineering-team/` (`EXCLUDED`); all 62 tests pass.

**Partial smoke test, 2026-12-29 (no API key, no KiCad; FreeCAD AppImage running with RPC server):**
- [x] `npm install && npm run build` in `frontend/` — OK (chunk-size warning only)
- [x] Server via `uv run uvicorn --factory engineering_team.app:create_app` (`main.py` always opens a browser) — started
- [x] `GET /` (Project picker) — 200
- [x] `GET /api/projects` — lists `attiny-esp32-programmer` and `fume extractor` with titles/descriptions from the root README, plus the new-project card
- [x] `GET /api/cad/status` — `FreeCAD connected (127.0.0.1:9875)`
- [x] `GET /api/kicad/status` — `KiCad not available: KiCad 9 is not installed…` (expected)
- [x] `POST /api/sessions` (new Project draft) and `POST /api/projects/attiny-esp32-programmer/sessions` — 201; `GET …/sessions` lists it
- [x] Server stopped; the `attiny-esp32-programmer/.crew/` it created was deleted; tree clean

**Remaining manual steps (user):**
- [x] Add `ANTHROPIC_API_KEY` to `engineering-team/.env`
- [ ] Install KiCad 9 (`kicad-cli`, `pcbnew`), run `scripts/setup-kicad-mcp.sh`; confirm startup prints KiCad available
- [x] Start FreeCAD, MCP Addon workbench → Start RPC Server; `uv run engineering-team`
- [x] Create a throwaway Project via **Create new project**; approve its scaffold Change Set
- [x] Ask for a small enclosure: check the `.FCStd` passes the Parametric Model check, STL preview shows, STEP exported
- [ ] Ask for a simple schematic: check the SVG preview, ERC result in the verification section
- [ ] Review and approve the Change Set; confirm files land in the Project and QA verdict shown
- [x] Check `.crew/history/` got an entry and a Memory update was proposed in `.crew/memory.md`
- [ ] Record which KiCad tools worked reliably (ticket 08: `create_project`, `open_project`, `save_project`, `create_schematic`, component/wire tools, `export_svg`; known bad: `get_board_info`, `refill_zones`)
- [x] Record any issues found here, then delete the throwaway Project (folder + its root README row/section)

### Smoke test run 2026-12-29 (real Claude models, FreeCAD, PlatformIO; no KiCad)

Driven through the Web API (AG-UI) against the real repo on a throwaway Project `smoke-test-blinker`; the browser UI itself was not clicked through.

- [x] New-project Session: Lead proposed the scaffold + root README index row/section; approve applied 8 files; Project appears in the picker with its last Session date.
- [x] Firmware: ATtiny85 sleep/watchdog blink as a PlatformIO project; QA's real `pio run` compile passed; Memory update was proposed inside the Change Set and written only on approve.
- [x] Reject with reason ("2 mA target") left the Project byte-identical and cleared staging; next turn used the reason (Electronics Specialist proposed 560 Ω).
- [x] Restart: server killed while a Change Set was pending; after restart the Session still showed the pending approval and approving it applied the change.
- [x] FreeCAD enclosure: Mechanical Specialist drove FreeCAD via `execute_code`; `.FCStd` + per-part STL/STEP landed only in staging and joined the Change Set; STL served for preview (200). Parametric check passed, and inspection confirmed 2 Bodies, a `Params` sheet, 11 named sketches, 7 Pads, 4 Pockets, 120 expressions referencing `Params`. Approve applied all 7 files.
- [x] History appended every turn.

Issues found:
- The Lead did an electrical change itself instead of delegating to the Electronics Specialist; it only delegated when told to. Its instructions should push harder to delegate discipline work.
- KiCad steps not run (KiCad 9 not installed): schematic SVG preview, ERC/DRC, and which KiCad tools work reliably are still open.
