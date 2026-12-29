# 02: Chatting with the Lead about a Project

**What to build:** Clicking a Project card opens a **Session**: a chat where my messages go to a conversational CrewAI Flow over AG-UI SSE, and the reply streams back as it is written. The Flow loads the Project's **Project Instructions** (`AGENTS.md`), `GLOSSARY.md`, `README.md` and **Memory** at the start. For this slice it runs only the **Lead**, which has read-only tools (list, read, search). A before-tool-call hook refuses any path outside the selected Project, including symlink escapes, `.git/` and the Engineering Team folder. The frontend uses our own components on `@ag-ui/client`.

**Blocked by:** 01 (Walking skeleton and project picker)

**Status:** ready-for-agent

- [ ] Opening a card starts a Session bound to that Project
- [ ] A message streams AG-UI events back: text chunks, tool-call start and end, and run finished
- [ ] The Project context files are loaded into the run when they exist, and missing ones are skipped without errors
- [ ] Reading and listing work inside the Project; outside paths, symlink escapes, `.git/` and the Engineering Team folder are refused by the hook
- [ ] API tests use the stub LLM to script tool calls and check the streamed events and the refused tool calls
