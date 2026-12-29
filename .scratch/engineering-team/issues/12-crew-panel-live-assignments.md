# 12: Crew panel with live Assignments

**What to build:** While the Crew works on a reply, a side panel next to the chat shows the whole Crew: the Lead, the six Specialists and QA. Each has a status for the current reply: idle, working (with a spinner) or done.

Every time the Lead hands work to a Specialist, that **Assignment** appears under the Specialist in the panel:
- the task the Lead gave it;
- each tool call it makes (name, arguments, pending or finished);
- once done, its final answer to the Lead, which I can expand.

A Specialist given two Assignments in one reply shows both. The inline tool-call rows and the "X is working…" line leave the chat, so the chat shows only my messages, the Lead's replies and Change Set cards. The panel follows the light/dark theme. In this ticket the panel is live only; saving Assignments comes in ticket 13.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md` (Side panel and Assignments, stories 1–8 and 14). The terms are in the Engineering Team glossary (Assignment, Specialist, Lead).

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The agent stream carries Assignment lifecycle events: started (id, Specialist role, task), tool call and tool result (tagged with the Assignment id), and finished (id, status, answer). The Lead's own tool calls are attributed to the Lead.
- [ ] A Specialist delegated to twice in one reply produces two distinct Assignments.
- [ ] The Session view has a Crew panel listing the Lead, six Specialists and QA, with an idle, working or done status driven by those events.
- [ ] Each Assignment shows its task, its tool calls with pending or finished marks, and an expandable final answer.
- [ ] Tool-call rows and the "is working…" line are removed from the chat.
- [ ] The panel is readable in light and dark mode.
- [ ] Offline API tests (stub LLM) cover the Assignment events for one and two delegations, and tool-call attribution.
- [ ] The frontend builds and all existing tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments
