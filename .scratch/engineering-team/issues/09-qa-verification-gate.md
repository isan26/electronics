# 09: QA verification gate

**What to build:** Before any **Change Set** reaches me, the QA Specialist runs deterministic checks that don't go through MCP:
- `kicad-cli` ERC on every changed schematic;
- DRC on every changed PCB, plus a Gerber export;
- a firmware compile using the Project's toolchain (PlatformIO or `arduino-cli`, detected from the Project), never flashing a device.

The verdict (pass or fail, with the messages) shows on the Change Set card. ERC/DRC errors or a failed compile mark the Change Set as failing; I can still choose to approve or reject it.

**Blocked by:** 03 (Change Sets and approval), 05 (The full hierarchical Crew)

**Status:** resolved

- [x] ERC and DRC run only on changed KiCad files; a run with errors makes the Change Set fail and lists the errors
- [x] Gerbers for a changed PCB are exported into staging
- [x] The firmware toolchain is detected per Project, and changed firmware is compiled
- [x] No upload or flash command can be run
- [x] The Change Set card shows the verdict and its messages
- [x] API tests with fake `kicad-cli` and compiler runners cover pass, fail and missing-tool cases

## Comments

Implemented in `src/engineering_team/verify.py`. Before the QA Specialist runs, `Verifier` copies the Project into a temp folder (skipping `.crew`, `.git`, `.pio`, `build`), lays the staged Change Set over it, and runs: `kicad-cli sch erc` / `pcb drc` (JSON reports, only errors count) on changed `.kicad_sch`/`.kicad_pcb` files; `pcb export gerbers` into `.crew/staging/outputs/gerbers/<path>/`, which is outside the staged files so it is never applied; and a firmware compile (`pio run -d` when a parent folder has `platformio.ini`, `arduino-cli compile` for a `<dir>/<dir>.ino` sketch). `guard_command` refuses upload/monitor/target/port arguments before any subprocess starts. A missing tool gives `not_checked: tool missing`, which doesn't fail the Change Set. The verdict is saved as `staging/verification.json`, passed to the QA prompt, and sent in the interrupt metadata and `pending_approval.verification`, where the card shows it. Tests: `tests/test_verification.py` (fake kicad-cli and `FakeFirmware`).
