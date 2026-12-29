# 08: KiCad schematics and PCBs

**What to build:** The PCB Specialist can create and edit KiCad 9 schematics and PCB layouts through `mixelpixx/KiCAD-MCP-Server`, wrapped in our own CAD Adapter. A setup script installs and builds the server into the Engineering Team's vendor folder. All KiCad output goes to staging, so it joins the **Change Set**. The Change Set card shows schematic and PCB preview images rendered with `kicad-cli`. The startup check and UI report when KiCad or the server is missing.

**Blocked by:** 03 (Change Sets and approval), 05 (The full hierarchical Crew)

**Status:** resolved

- [x] A setup script builds the KiCad MCP server and fails with a clear message when KiCad 9 or Node is missing
- [x] The KiCad adapter connects over stdio and reports whether it is available
- [x] KiCad output paths outside staging are redirected or refused
- [x] Changed `.kicad_sch` and `.kicad_pcb` files show preview images in the Change Set card
- [x] API tests use a fake adapter, covering available and unavailable, and staged output
- [ ] Record which server tools work reliably on KiCad 9 in this ticket's comments

## Comments

Implemented in `engineering_team/kicad.py`: `KiCadAdapter` (status = `node` on PATH + built `vendor/KiCAD-MCP-Server/dist/index.js` + `kicad-cli` found via `KICAD_CLI`/PATH; tools via `MCPServerAdapter` over stdio `node dist/index.js`, process `cwd` = staging, env `KICAD_AUTO_LAUNCH=false`). Each tool is wrapped in the existing `StagedCadTool` (path regex extended with KiCad extensions); the workspace path guard hook also blocks absolute paths outside staging. Opened only for the PCB Specialist, only when available. `scripts/setup-kicad-mcp.sh` clones commit `5fd371f` (kicad-mcp 2.10.0) into `engineering-team/vendor/` (git-ignored), runs `npm install && npm run build`; it fails up front if git/Node 18+/npm, `kicad-cli` (9+) or `pcbnew` are missing (`--skip-kicad-check` builds anyway — verified here: clone + build OK, without the flag it fails with the KiCad message). `.kicad_sch`/`.kicad_pcb` entries carry `preview: "kicad"`; `GET /api/sessions/{id}/preview/{path}` renders SVG with `KiCadCli` (`kicad-cli sch|pcb export svg`) into `.crew/staging/previews/` (outside the staged files) and returns 404 with a reason when kicad-cli is missing or fails; the card shows the image or the reason. `GET /api/kicad/status` + UI banner + startup print. Tests: `tests/fake_kicad.py`, `tests/test_kicad.py`.

**Tool reliability on KiCad 9 (from docs only — KiCad is not installed on this machine, so nothing was run; the smoke test in ticket 10 must confirm):** upstream `docs/STATUS_SUMMARY.md` claims KiCad 9.0 "verified", 229 tools, SWIG (file-based, default, stable) backend with experimental IPC backend. `docs/KNOWN_ISSUES.md` lists: `get_board_info` fails on KiCad 9 (`'BOARD' object has no attribute 'LT_USER'`; use `get_project_info`); zone filling via SWIG may segfault (`refill_zones` unreliable; zones fill when opened in KiCad); IPC backend experimental and needs KiCad running with the IPC API enabled; SWIG changes need a manual reload in an open KiCad. Core tools to try first: `create_project`, `open_project`, `save_project`, `create_schematic`, schematic component/wire tools, `export_svg`.
