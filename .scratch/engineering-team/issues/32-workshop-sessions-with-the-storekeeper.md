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

**Status:** resolved

- [x] API tests cover every bullet in the spec's Testing Decisions under "Workshop Session tests".
- [x] No Project's session list includes a Workshop Session, and Workshop Sessions never write inside a Project.
- [x] README documents the Storekeeper and its model environment variable.
- [x] All tests pass.

## Comments

### 2026-12-29: built (backend), tests in `engineering-team/tests/test_workshop_sessions.py`

**API shapes (for ticket 33)**
- `POST /api/workshop/sessions` -> `201`, the same Session view `POST /api/projects/{id}/sessions` returns: `{id, project_id: null, workshop: true, created, title, history_file: null, active: true, read_only: false, messages, pending_approval, open_questions, replying}`.
- `GET /api/workshop/sessions` -> `{sessions: [summary, ...]}`, newest first. A summary is `{id, project_id: null, created, title, history_file: null, active: true, read_only: false, workshop: true}`. `title` is null until the first message, as for Project Sessions.
- Every Session summary/view now has a `workshop` boolean: `false` for Project Sessions and Drafts. This is the flag the Session page uses to tell a Workshop Session apart.
- `GET /api/sessions/{id}`, `POST /api/sessions/{id}/attachments`, `GET .../attachments/{aid}`, `POST /api/sessions/{id}/stop` and `POST /api/agent` (messages and resume) work unchanged for a Workshop Session.
- `DELETE /api/sessions/{id}` on a Workshop Session -> `204`. It removes the record, the Session's Attachments and any pending Change Set. It returns `409` while a reply is running, so stop it first. Drafts behave as before, and Project Sessions still get `409`.
- AG-UI: the reply text streams from the Storekeeper, with no `assignment_*` events, because the Storekeeper is not an Assignment. Its own tool calls come as plain `TOOL_CALL_*` events. Questions arrive in the `questions` event with `asked_by: "Storekeeper"`. The Change Set interrupt message reads "Apply N file change(s) to the Workshop Profile?", and `qa_report` is always null. `change_set_applied.value.git_status` is meaningless for a Workshop Session (`.workshop/` is git-ignored), so ignore it.

**Decisions**
- Storage: `engineering-team/.workshop/`, git-ignored. It holds `sessions/<id>.json`, `attachments/<id>/` and `staging/<id>/`, so each Workshop Session has its own Change Set. Workshop Sessions have no History file, as History belongs to a Project. Every Workshop Session stays writable (there is no single "active" one), so several can be open. Overlapping Inventory edits follow ADR 0002: the last approved wins.
- Code: `workshop.py` holds `WorkshopWorkspace` and `WorkshopRecord`, a `SessionRecord` subclass. `SessionRecord.history_dir` is the new hook that lets a record have no History.
- `WorkshopWorkspace.resolve` refuses every path except the root `"."`. The path guard uses `"."` for tool calls without a path, and the Change Set refuses `"."` as a target. So `propose_change` on a Project path is blocked by the hook, and only the two `@engineering-team/...` aliases can be staged.
- `make_session_flow(..., workshop=True)` routes turns to a `STOREKEEPER` step. It reuses the Lead's prompt building (history, open Questions, notes, Attachments with native image/PDF files on kickoff). It never runs QA and never adds the AGENTS.md note. `_turn` already skips the Memory pass for Sessions without a `project_id`, so ticket 31's summariser never runs here.
- The Storekeeper's context is `workshop_context()` (the profile markdown and the rendered Inventory) plus the raw Inventory CSV in a fenced block (`session.storekeeper_context`).
- `crew.STOREKEEPER` is an `AgentSpec` outside `SPECIALISTS` but inside `ALL_SPECS`, so `model_for` and `ENGINEERING_TEAM_MODEL_STOREKEEPER` work. Its tools are `web_search`, `fetch_page`, `propose_change` (with a description naming the two files) and `raise_question`.
- A Storekeeper Question ends its work, as a Specialist's does: its other tools are refused for the rest of the reply, so it never stages a guessed identity. `RaiseQuestion` has its own wording for the Storekeeper.
- `AssignmentTracker` takes a `lead` role, `"Storekeeper"` in a Workshop Session, so the answering agent is not shown as an Assignment.
- README and `.env.example` document the Storekeeper and `ENGINEERING_TEAM_MODEL_STOREKEEPER`.
- The frontend is unchanged. The only API change it sees is the added `workshop` field, so it was not rebuilt here.

