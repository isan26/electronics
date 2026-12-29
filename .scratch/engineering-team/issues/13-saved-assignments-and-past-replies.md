# 13: Saved Assignments and the panel for earlier replies

**What to build:**
- **Saved with the Session.** The Assignments of every reply are kept, so reopening a Session after closing the browser or restarting the server still shows them in the Crew panel.
- **Default view.** The panel shows the latest reply's Assignments.
- **Earlier replies.** Each earlier Lead reply has a "Specialists" link that shows that reply's Assignments, so I can see how an earlier Change Set came about.
- **Past Sessions.** Read-only past Sessions show their Assignments too.
- **Narrow windows.** The panel folds into a collapsible strip above the chat.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 9–13.

**Blocked by:** 12 (Crew panel with live Assignments).

**Status:** resolved

- [x] The Session record stores, per Lead reply, its Assignments: role, task, status, tool calls and answer. Older Session files without them still load.
- [x] The Session view returned by the API includes the saved Assignments, and they survive an app rebuild (restart).
- [x] The panel shows the latest reply's Assignments by default. A "Specialists" link on any earlier reply switches the panel to that reply.
- [x] Read-only past Sessions show their Assignments.
- [x] Below a narrow breakpoint, the panel becomes a collapsible strip above the chat.
- [x] Offline API tests cover persistence across a rebuild and loading an old Session file.
- [x] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments

**Done (agent).** Each Lead reply in `.crew/sessions/<id>.json` now carries `crew: {lead_calls, assignments}`, in the same shape as the panel's state (`assignments[]`: id, role, task, status, answer, calls[{id, name, args, done}]). `AssignmentTracker` builds it from its own Assignment events, the same way the frontend `crewReducer` does. `GET /api/sessions/{id}` returns it on each message. The panel shows the latest reply's Assignments, and earlier replies get a "Specialists" link. Below 900px the panel is a strip above the chat, folded by default, with a ▸/▾ toggle. Tests: `tests/test_assignments.py` (saved and survives a restart; old file without `crew` loads). 69 pass; the frontend builds.

Decisions:
- An old message without `crew` shows no "Specialists" link, and the panel stays empty for it.
- A reply that fails (exception) is not saved as a message, so its Assignments are not kept either.
- Saved tool-call args have each string trimmed to 300 chars (e.g. `write_file` content), and tool results are not saved. The panel only shows a 120-char summary.
- The latest reply has no link; the panel shows it by default, and "Back to the latest reply" returns to it.

Manual browser checklist:
- [ ] Send a message that delegates. After the reply, reload the page: the panel still shows its Assignments.
- [ ] Restart the server and reopen the Session: same result.
- [ ] Send a second message. The first reply now has "Specialists", and clicking it shows "Crew — earlier reply" with its Assignments. "Back to the latest reply" returns.
- [ ] Open a read-only past Session: the panel shows its last reply's Assignments, and the links work.
- [ ] Open a Session saved before this ticket: it loads, the panel is empty, and there are no links.
- [ ] Narrow the window below 900px: the panel becomes a folded strip ("Crew ▸ … working" or "N Assignments") above the chat. ▸ opens it.
