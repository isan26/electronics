# 12: Crew panel with live Assignments

**What to build:** While the Crew works on a reply, a side panel next to the chat shows the whole Crew: the Lead, the six Specialists and QA. Each has a status for the current reply: idle, working (with a spinner) or done.

Every time the Lead hands work to a Specialist, that **Assignment** appears under the Specialist in the panel:
- the task the Lead gave it;
- each tool call it makes (name, arguments, pending or finished);
- once done, its final answer to the Lead, which I can expand.

A Specialist given two Assignments in one reply shows both. The inline tool-call rows and the "X is working…" line leave the chat, so the chat shows only my messages, the Lead's replies and Change Set cards. The panel follows the light/dark theme. In this ticket the panel is live only; saving Assignments comes in ticket 13.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md` (Side panel and Assignments, stories 1–8 and 14). The terms are in the Engineering Team glossary (Assignment, Specialist, Lead).

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] The agent stream carries Assignment lifecycle events: started (id, Specialist role, task), tool call and tool result (tagged with the Assignment id), and finished (id, status, answer). The Lead's own tool calls are attributed to the Lead.
- [x] A Specialist delegated to twice in one reply produces two distinct Assignments.
- [x] The Session view has a Crew panel listing the Lead, six Specialists and QA, with an idle, working or done status driven by those events.
- [x] Each Assignment shows its task, its tool calls with pending or finished marks, and an expandable final answer.
- [x] Tool-call rows and the "is working…" line are removed from the chat.
- [x] The panel is readable in light and dark mode.
- [x] Offline API tests (stub LLM) cover the Assignment events for one and two delegations, and tool-call attribution.
- [x] The frontend builds and all existing tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments

Implemented 2026-12-29.

- Backend: `src/engineering_team/assignments.py` (`AssignmentTracker`) wraps the AG-UI translator in `_turn`. It builds the Assignment events from the CrewAI stream frames already flowing through `stream_turn`: each Specialist's `lite_agent_execution_started/completed` brackets one Assignment; the task is taken from the Lead's `delegate_to_specialist` args (queued per Specialist role). No change to the delegate tool or the threading was needed.
- Event shapes: `assignment_started {id, role, task}`, `assignment_tool_call {assignment_id, role, tool_call_id, name, args}`, `assignment_tool_result {assignment_id, role, tool_call_id, result}`, `assignment_finished {id, role, status, answer}`. The Lead's own calls are sent as `assignment_tool_call/result` with `role: "Lead"` and `assignment_id: null`. The plain TOOL_CALL_* and STEP_* events are still streamed unchanged.
- Decisions:
  - QA's review is also an Assignment (role QA, task = the QA prompt), so QA's panel status works now; ticket 14 will move the report.
  - A delegation to an unknown Specialist makes no Assignment (nothing ran).
  - A failed reply finishes any open Assignment with status `error` (a fourth status next to working/done/stopped; `stopped` comes with ticket 15). The UI marks anything still `working` when the stream ends as `error` too.
  - Tool calls are attributed by agent role, so two Assignments of the *same* Specialist running in parallel could not be told apart. Delegation is synchronous today, so this cannot happen.
  - The Lead's `delegate_to_specialist` calls are not listed under the Lead in the panel; the Assignment itself shows them.
  - The panel stacks above the chat below 900 px (no collapse toggle yet; story 13).
- Frontend: `frontend/src/CrewPanel.tsx` (panel + reducer over the CUSTOM events), `Session.tsx` two-column layout, tool-call rows and the "is working…" line removed.
- Tests: `tests/test_assignments.py` (5 tests: one delegation, two delegations to one Specialist, Lead attribution, QA Assignment, unknown Specialist). `uv run pytest`: 67 passed. `npm run build` passes.

Manual browser checklist (not yet run; needs an API key):
- [ ] Open a Project Session: the Crew panel on the right lists Lead, Electronics, Firmware, Research, Mechanical, PCB, QA, all idle.
- [ ] Send a message that needs a Specialist: Lead shows working with a spinner; the Specialist turns working when delegated to, then done.
- [ ] The Assignment shows the task (expand for the full text), each tool call with a spinner while pending and a ✓ when finished, and an expandable "Answer to the Lead".
- [ ] Ask for something that makes the Lead delegate twice to the same Specialist: two Assignments appear under it ("Assignment 1", "Assignment 2").
- [ ] The Lead's own reads (read_file, list_files…) appear under the Lead.
- [ ] A run that stages changes: QA turns working after the Lead, then done, with its answer.
- [ ] The chat shows only user messages, Lead replies and Change Set cards — no tool rows, no "is working…" line.
- [ ] Switch light/dark via the theme menu: the panel stays readable in both.
- [ ] Narrow the window below 900 px: the panel moves above the chat.
- [ ] Sending a new message resets the panel to the new reply; reopening a Session shows an idle panel (persistence is ticket 13).

