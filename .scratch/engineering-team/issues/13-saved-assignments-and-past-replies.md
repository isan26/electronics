# 13: Saved Assignments and the panel for earlier replies

**What to build:**
- **Saved with the Session.** The Assignments of every reply are kept, so reopening a Session after closing the browser or restarting the server still shows them in the Crew panel.
- **Default view.** The panel shows the latest reply's Assignments.
- **Earlier replies.** Each earlier Lead reply has a "Specialists" link that shows that reply's Assignments, so I can see how an earlier Change Set came about.
- **Past Sessions.** Read-only past Sessions show their Assignments too.
- **Narrow windows.** The panel folds into a collapsible strip above the chat.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 9–13.

**Blocked by:** 12 (Crew panel with live Assignments).

**Status:** ready-for-agent

- [ ] The Session record stores, per Lead reply, its Assignments: role, task, status, tool calls and answer. Older Session files without them still load.
- [ ] The Session view returned by the API includes the saved Assignments, and they survive an app rebuild (restart).
- [ ] The panel shows the latest reply's Assignments by default. A "Specialists" link on any earlier reply switches the panel to that reply.
- [ ] Read-only past Sessions show their Assignments.
- [ ] Below a narrow breakpoint, the panel becomes a collapsible strip above the chat.
- [ ] Offline API tests cover persistence across a rebuild and loading an old Session file.
- [ ] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments
