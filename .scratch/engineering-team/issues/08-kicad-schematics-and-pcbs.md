# 08: KiCad schematics and PCBs

**What to build:** The PCB Specialist can create and edit KiCad 9 schematics and PCB layouts through `mixelpixx/KiCAD-MCP-Server`, wrapped in our own CAD Adapter. A setup script installs and builds the server into the Engineering Team's vendor folder. All KiCad output goes to staging, so it joins the **Change Set**. The Change Set card shows schematic and PCB preview images rendered with `kicad-cli`. The startup check and UI report when KiCad or the server is missing.

**Blocked by:** 03 (Change Sets and approval), 05 (The full hierarchical Crew)

**Status:** ready-for-agent

- [ ] A setup script builds the KiCad MCP server and fails with a clear message when KiCad 9 or Node is missing
- [ ] The KiCad adapter connects over stdio and reports whether it is available
- [ ] KiCad output paths outside staging are redirected or refused
- [ ] Changed `.kicad_sch` and `.kicad_pcb` files show preview images in the Change Set card
- [ ] API tests use a fake adapter, covering available and unavailable, and staged output
- [ ] Record which server tools work reliably on KiCad 9 in this ticket's comments
