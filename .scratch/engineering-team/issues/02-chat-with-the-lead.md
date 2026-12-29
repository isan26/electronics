# 02: Chatting with the Lead about a Project

**What to build:** Clicking a Project card opens a **Session**: a chat where my messages go to a conversational CrewAI Flow over AG-UI SSE, and the reply streams back as it is written. The Flow loads the Project's **Project Instructions** (`AGENTS.md`), `GLOSSARY.md`, `README.md` and **Memory** at the start. For this slice it runs only the **Lead**, which has read-only tools (list, read, search). A before-tool-call hook refuses any path outside the selected Project, including symlink escapes, `.git/` and the Engineering Team folder. The frontend uses our own components on `@ag-ui/client`.

**Blocked by:** 01 (Walking skeleton and project picker)

**Status:** resolved

- [x] Opening a card starts a Session bound to that Project
- [x] A message streams AG-UI events back: text chunks, tool-call start and end, and run finished
- [x] The Project context files are loaded into the run when they exist, and missing ones are skipped without errors
- [x] Reading and listing work inside the Project; outside paths, symlink escapes, `.git/` and the Engineering Team folder are refused by the hook
- [x] API tests use the stub LLM to script tool calls and check the streamed events and the refused tool calls

## Comments

Implemented in `engineering-team/`: `workspace.py` (Project Workspace: resolve/list/read/search, refuses outside paths, symlink escapes, `.git/`, the Engineering Team folder), `session.py` (conversational `SessionFlow` routing every turn to the Lead with `list_files`/`read_file`/`search_files`; context files reloaded each turn, missing skipped; a global before-tool-call hook refuses disallowed `path` args per Lead agent), `agui_bridge.py` (copied from the build-chat-frontend skill), and routes `POST /api/projects/{id}/sessions`, `GET /api/sessions/{id}`, `POST /api/agent` (AG-UI SSE, threadId = Session id, 409 on a busy Session). Sessions are in memory for now (persistence is a later ticket). Lead model defaults to `anthropic/claude-opus-5-6`, override with `ENGINEERING_TEAM_LEAD_MODEL`. Frontend: `Session.tsx` on `@ag-ui/client` `HttpAgent`. Tests: `tests/test_session_chat.py` (7, stub LLM).
