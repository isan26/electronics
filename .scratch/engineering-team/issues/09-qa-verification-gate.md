# 09: QA verification gate

**What to build:** Before any **Change Set** reaches me, the QA Specialist runs deterministic checks that don't go through MCP:
- `kicad-cli` ERC on every changed schematic;
- DRC on every changed PCB, plus a Gerber export;
- a firmware compile using the Project's toolchain (PlatformIO or `arduino-cli`, detected from the Project), never flashing a device.

The verdict (pass or fail, with the messages) shows on the Change Set card. ERC/DRC errors or a failed compile mark the Change Set as failing; I can still choose to approve or reject it.

**Blocked by:** 03 (Change Sets and approval), 05 (The full hierarchical Crew)

**Status:** ready-for-agent

- [ ] ERC and DRC run only on changed KiCad files; a run with errors makes the Change Set fail and lists the errors
- [ ] Gerbers for a changed PCB are exported into staging
- [ ] The firmware toolchain is detected per Project, and changed firmware is compiled
- [ ] No upload or flash command can be run
- [ ] The Change Set card shows the verdict and its messages
- [ ] API tests with fake `kicad-cli` and compiler runners cover pass, fail and missing-tool cases
