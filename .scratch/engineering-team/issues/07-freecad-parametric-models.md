# 07: FreeCAD and Parametric Models

**What to build:** The mechanical Specialist can build 3D-printable parts in FreeCAD through `neka-nat/freecad-mcp`, wrapped in our own CAD Adapter. Every part is a **Parametric Model**: PartDesign, with a `Params` spreadsheet holding the key dimensions, one Body per printed part, and clearly named sketch and Pad/Pocket steps driven by the parameters. STL and STEP are exported from the model. All output goes to the Project's staging area, so the files join the **Change Set**. The FreeCAD Python tool is allowed but must write only into staging. The startup check and a UI banner report "FreeCAD not connected" until FreeCAD is running with the RPC add-on started. The Change Set card shows an STL viewer. A check rejects any `.FCStd` part that has no feature history or no parameter spreadsheet.

**Blocked by:** 03 (Change Sets and approval), 05 (The full hierarchical Crew)

**Status:** ready-for-agent

- [ ] The FreeCAD adapter connects over stdio and reports whether FreeCAD is available; the UI shows a banner when it isn't
- [ ] FreeCAD output paths outside staging are redirected or refused
- [ ] The mechanical Specialist's instructions require the Parametric Model rules above
- [ ] STL and STEP exports join the Change Set, and STL files preview in a three.js viewer
- [ ] A part with no feature history or `Params` spreadsheet is marked failing
- [ ] API tests use a fake adapter, covering available and unavailable, staged output, and the parametric check
- [ ] Check the FreeCAD RPC default port against the add-on's docs and correct `.env.example` if needed
