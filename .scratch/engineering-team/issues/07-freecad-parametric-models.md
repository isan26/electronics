# 07: FreeCAD and Parametric Models

**What to build:** The mechanical Specialist can build 3D-printable parts in FreeCAD through `neka-nat/freecad-mcp`, wrapped in our own CAD Adapter. Every part is a **Parametric Model**: PartDesign, with a `Params` spreadsheet holding the key dimensions, one Body per printed part, and clearly named sketch and Pad/Pocket steps driven by the parameters. STL and STEP are exported from the model. All output goes to the Project's staging area, so the files join the **Change Set**. The FreeCAD Python tool is allowed but must write only into staging. The startup check and a UI banner report "FreeCAD not connected" until FreeCAD is running with the RPC add-on started. The Change Set card shows an STL viewer. A check rejects any `.FCStd` part that has no feature history or no parameter spreadsheet.

**Blocked by:** 03 (Change Sets and approval), 05 (The full hierarchical Crew)

**Status:** resolved

- [x] The FreeCAD adapter connects over stdio and reports whether FreeCAD is available; the UI shows a banner when it isn't
- [x] FreeCAD output paths outside staging are redirected or refused
- [x] The mechanical Specialist's instructions require the Parametric Model rules above
- [x] STL and STEP exports join the Change Set, and STL files preview in a three.js viewer
- [x] A part with no feature history or `Params` spreadsheet is marked failing
- [x] API tests use a fake adapter, covering available and unavailable, staged output, and the parametric check
- [x] Check the FreeCAD RPC default port against the add-on's docs and correct `.env.example` if needed

## Comments

Implemented in `engineering_team/cad.py`: `FreeCADAdapter` (status = TCP probe of the add-on's RPC at `FREECAD_RPC_HOST`:9875; tools via `MCPServerAdapter` over stdio `uvx freecad-mcp --host …`, added dep `crewai-tools[mcp]`). Each MCP tool is wrapped in `StagedCadTool`: path-like string args (and string literals in Python code) outside `.crew/staging/files/` are refused; code tools are prefixed with `os.chdir(staging)`. Files written into staging are adopted into the Change Set manifest by `ChangeSet.entries()`. `.FCStd` entries carry a `check` (offline Document.xml inspection: Body, Sketch + Pad/Pocket-type feature, spreadsheet named/labelled `Params`), passed to QA; `.stl` entries carry `preview: "stl"`, served by `GET /api/sessions/{id}/staged/{path}`. `GET /api/cad/status` drives a UI banner; `main.py` prints the startup check. CAD tools are opened only for the Mechanical Specialist and only when FreeCAD is available. Port 9875 verified (hard-coded in freecad-mcp `server.py`; not configurable), so `FREECAD_RPC_PORT` was dropped from `.env.example`. Tests use `tests/fake_cad.py`.
