# 04: History, Memory and Sessions that survive restarts

**What to build:** Every turn of a **Session** is appended automatically to a markdown file in the Project's **History**, without asking me. At the end of each run, a short summarising step proposes updates to the Project's **Memory**, and they appear inside the **Change Set**, so Memory changes only when I approve. The Flow state is persisted, so I can restart the app and continue a Session. Each Project lists its past Sessions, and I can reopen one to read it. Only one Session per Project can be active; opening another shows it read-only.

**Blocked by:** 03 (Change Sets and approval)

**Status:** resolved

- [x] Every user message and Crew reply is appended to a per-Session History file without approval
- [x] Proposed Memory updates appear in the Change Set; Memory is unchanged after a rejection
- [x] A Session continues where it left off after the app restarts, including one waiting on approval
- [x] Past Sessions are listed per Project and can be reopened
- [x] A second Session on a Project with an active Session opens read-only and can't send messages
- [x] The picker's last Session date reflects History
- [x] API tests cover each criterion with the stub LLM

## Comments

Implemented without crewai `@persist`: the app persists each Session as `.crew/sessions/<id>.json` (transcript, pending notes, open approval id) via `store.py` (`SessionRecord`); staged files stay in `.crew/staging/`, so a Session waiting on approval resumes after a restart. The Flow is rebuilt from the saved transcript on first lookup. History: `.crew/history/<YYYY-MM-DD>-<slug-of-first-message>-<id6>.md`, appended after each turn. Memory: after each run a summariser (`llm_factory("Memory")`) replies `NO_CHANGE` or `<memory>…</memory>`; an update is staged as `.crew/memory.md` in the Change Set. Active Session = the newest one created for a Project (`.crew/sessions/active`); older ones open read-only and `/api/agent` returns 409. New routes: `GET /api/projects/{id}/sessions`; `GET /api/sessions/{id}` now returns messages, active/read_only and pending_approval. Agents can't propose into `.crew/sessions|history`. Frontend reopens the active Session, has New Session and a Past Sessions picker. Tests: `tests/test_history_memory.py`.
