# 15: Stop button

**What to build:** While the Crew is working, a **Stop** button ends the reply. Pressing it:
- starts no further tool or model calls;
- lets a FreeCAD or KiCad call that is already running finish, but makes no more;
- marks every running Assignment as stopped in the Crew panel;
- discards whatever this reply staged, so no half-finished Change Set is left;
- leaves alone a Change Set from an earlier reply that is still waiting for my decision;
- makes the chat box usable straight away;
- saves the stopped reply in the Session, marked as stopped.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 19–25.

**Blocked by:** 12 (Crew panel with live Assignments).

**Status:** ready-for-agent

- [ ] A Stop endpoint, keyed by Session, cancels the running reply. The stream ends with a stopped outcome, and the running Assignments finish with status stopped.
- [ ] After a stop, no new tool or LLM call starts, enforced in the delegate tool and the before-tool-call hook.
- [ ] Files staged during the stopped reply are cleared. An earlier pending Change Set and its approval stay intact.
- [ ] The stopped reply is saved in the Session as stopped, and the Session accepts a new message afterwards.
- [ ] Stop with no running reply is harmless.
- [ ] The UI shows Stop only while busy, and re-enables input after stopping.
- [ ] Offline API tests cover stopping mid-reply (the stub LLM blocks on a tool call until stopped), discarding staging, keeping an earlier pending Change Set, and a harmless Stop.
- [ ] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments
