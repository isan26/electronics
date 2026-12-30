# 32: Workshop Sessions with the Storekeeper

**What to build (backend):** A Workshop Session, belonging to no Project, in which the user talks directly to the Storekeeper:
- **Agent.** The Storekeeper is an `AgentSpec` outside `SPECIALISTS`, on Opus by default (`ENGINEERING_TEAM_MODEL_STOREKEEPER`).
  - Its backstory covers identifying parts from photos and markings with a stated confidence, web lookup, raising a Question only when identity is in doubt, recording whatever is mentioned in notes, the Item rules, preference changes, and answering questions about the Inventory.
  - Tools: web search, page fetch, `propose_change` limited to the two Workshop Profile paths, and `raise_question`. It has no Project tools and no CAD.
  - Its prompt includes the Workshop Profile context and the raw Inventory CSV.
- **Session kind.**
  - `POST /api/workshop/sessions` returns `201 {id}`, and `GET /api/workshop/sessions` lists Workshop Sessions.
  - The existing `/api/sessions/{id}` endpoints get, delete and resume them, and `POST /api/agent` routes their turns to the Storekeeper.
  - Records, Attachments and staging are stored under a git-ignored workshop folder in the app directory.
  - There is no Memory pass and no QA run.
- **Works like a Project Session.**
  - Image and PDF Attachments are passed natively.
  - Change Sets can be approved or rejected and write only Workshop Profile files.
  - Question card and Stop work as they do today.
  - A reload restores the messages and the pending Change Set.

See the spec: `.scratch/engineering-team/spec-storekeeper-inventory.md`, stories 23, 26–49, and the Implementation Decisions under "The Storekeeper" and "Workshop Sessions".

**Blocked by:** 30 (The Inventory CSV file).

**Status:** ready-for-agent

- [ ] API tests cover every bullet in the spec's Testing Decisions under "Workshop Session tests".
- [ ] No Project's session list includes a Workshop Session, and Workshop Sessions never write inside a Project.
- [ ] README documents the Storekeeper and its model environment variable.
- [ ] All tests pass.

## Comments
