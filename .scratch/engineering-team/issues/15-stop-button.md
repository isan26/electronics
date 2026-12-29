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

**Status:** resolved

- [x] A Stop endpoint, keyed by Session, cancels the running reply. The stream ends with a stopped outcome, and the running Assignments finish with status stopped.
- [x] After a stop, no new tool or LLM call starts, enforced in the delegate tool and the before-tool-call hook.
- [x] Files staged during the stopped reply are cleared. An earlier pending Change Set and its approval stay intact.
- [x] The stopped reply is saved in the Session as stopped, and the Session accepts a new message afterwards.
- [x] Stop with no running reply is harmless.
- [x] The UI shows Stop only while busy, and re-enables input after stopping.
- [x] Offline API tests cover stopping mid-reply (the stub LLM blocks on a tool call until stopped), discarding staging, keeping an earlier pending Change Set, and a harmless Stop.
- [x] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments

**Done (agent).** `POST /api/sessions/{id}/stop` sets the Session's cancel flag (a `threading.Event` shared with its Flow) while a reply is running and returns `{"stopping": true}`. When nothing is running it returns `{"stopping": false}` and changes nothing. Once the flag is set:
- the before-tool-call hook (`_path_guard`) refuses every tool call of that Session's agents;
- a new before-LLM-call hook (`_stop_guard`) blocks every model call, which raises out of the agent's kickoff;
- `delegate_to_specialist` and `run_specialist` start no Specialist, and QA is skipped.

The reply's Flow stream now runs on its own pump thread, so `_turn` polls the flag and ends the AG-UI stream right away. It does this even while a FreeCAD/KiCad call (or a model call) is still in flight, and the run ends with:
- `assignment_finished` events with status `stopped` for every open Assignment;
- a CUSTOM `reply_stopped` event `{message}`;
- `RUN_FINISHED` with AG-UI's `{"type": "cancelled"}` outcome.

The reply is saved as the user message plus an assistant message whose content is the partial streamed text and `[Stopped by the user before the reply finished.]`, with `stopped: true` and the `crew` entry. The Session lock is held until the Flow thread has actually ended (`_end_reply`, on a background thread). Staging is cleared at once and again after that, so files written by the in-flight call are discarded too. A new message sent during that window waits for the lock (up to 120 s) instead of getting a 409. Frontend: while busy, the Send button becomes **Stop** (then "Stopping…"). The stopped reply shows the note and a red left border; the panel shows stopped Assignments (CSS already existed). The textarea is never disabled by busy, and Send is back after the stream ends. Tests: `tests/test_stop.py` (6 tests; 79 pass in total); the frontend builds.

Decisions:
- "An earlier pending Change Set" can only exist when no reply is running: sending a message still discards an open Change Set, and the UI blocks sending while one is open. So Stop with an open Change Set is the harmless no-op, and the tests confirm the approval still applies. As an extra guard, staging is only cleared when the Session has no `interrupt_id`.
- Stop ends the stream at once. It does not wait for the in-flight call; "let it finish" is done by draining in the background while holding the Session lock.
- Stopping a reply never runs the Memory summariser, and QA is not run.
- If the client disconnects mid-reply, it is treated like Stop: cancel, drain, clear staging. The messages are not saved in that case.
- If Stop races with a reply that already finished its Flow, the reply is still treated as stopped. If the reply has already moved on to its Memory/Change Set step, Stop is a no-op.
- Tool calls that were in flight at Stop keep their "pending" mark in the panel: their result frames arrive after the stream has ended.

Manual browser checklist:
1. Send a message that delegates to a Specialist. While it works, the Send button reads **Stop**. Press it: the button shows "Stopping…", then the reply ends with "[Stopped by the user before the reply finished.]" and a red left border.
2. Crew panel: the running Assignment shows status "stopped" ("Answer (stopped)"). No new Assignment or tool call appears after Stop.
3. No Change Set card appears, even if the Specialist had already proposed a file. `.crew/staging/` is empty and the Project files are unchanged.
4. Type and send a new message straight away: it runs normally, and the Lead's history includes the stopped note.
5. With FreeCAD connected, press Stop during an `execute_code` call: the chat frees up at once. A message sent right away starts after the FreeCAD call finishes, and no further FreeCAD call is made.
6. Reload the page: the stopped reply is still marked stopped, and its "Specialists" link shows the stopped Assignment.
7. With a Change Set open (Stop is hidden then), `curl -X POST /api/sessions/<id>/stop` returns `{"stopping": false}`. The card still approves.
