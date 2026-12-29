# 10: Setup docs and manual smoke test

**What to build:** A README for the Engineering Team that takes me from a fresh checkout to a working app. It covers prerequisites (KiCad 9, the FreeCAD AppImage with the MCP add-on, Node, uv), `.env` setup, the KiCad server setup script, and starting the app. Then a recorded manual smoke test with real Claude models, FreeCAD and KiCad on a throwaway Project: generate a small enclosure as a Parametric Model and a simple schematic, review and approve the Change Set, then check History and Memory. Add Engineering Team to the root README only if it should be listed; it isn't a Project.

**Blocked by:** 04, 06, 07, 08, 09

**Status:** ready-for-agent

- [ ] The README covers prerequisites, setup and starting the app
- [ ] The smoke test is done and recorded in this ticket's comments, including any issues found
- [ ] The throwaway Project is deleted afterwards
