# Spec: Crew panel, Questions and Workshop Profile

**Status:** ready-for-agent

## Problem Statement

While the Crew works, the user cannot see which Specialists are running, what the Lead asked them to do, or what they reported back. All they get is one line, "X is working…", and raw tool-call rows mixed into the chat. QA's full report is appended to the Lead's reply, which buries everything else.

When a Specialist needs a fact that only the user knows, such as the printer's bed size, nothing stops the reply. In the domino-stand Session, the Lead asked about layout and bed size, but the Questions were buried in a reply that also carried a Change Set and a long QA report. The user's next message, "where are the 3d model files?", was taken as permission to carry on. The Mechanical Specialist then modelled the stand on an assumed 220×220 mm bed. The user never got a chance to answer and had no way to stop the reply.

Facts about the user's workshop, such as printers, tools, stock parts and preferences, apply to every Project. Today they would have to be asked again in each Project.

## Solution

**Side panel.** A side panel next to the chat shows the Lead, each Specialist and QA, with a status for the current reply. For each **Assignment** it shows the task the Lead handed over, the Specialist's tool calls and its final answer. Assignments are saved in the Session, so earlier replies can be inspected too.

**QA.** QA's report moves into the panel and the Change Set card. The reply keeps a one-line verdict.

**Stop.** A Stop button ends a running reply and discards whatever that reply staged.

**Questions.** When the Lead or a Specialist is missing a fact that decides whether the work fits, works or is safe, it raises a **Question** instead of guessing. Smaller gaps get a listed **Assumption**.
- Before asking the user, the Lead looks for the answer in the Workshop Profile, Memory, Project Instructions and the Session so far. Facts that can be looked up go to Research instead.
- A Question ends the reply and appears in a Question card that shows who asked it and a suggested default. The card has a "Use suggested defaults" button.
- Work that depends on an open Question waits for the answer. Independent work, such as a scaffold, can still be offered in a Change Set.
- Answers are proposed into Project Memory through the Change Set.

**Workshop Profile.** A Workshop Profile holds facts that hold across Projects. It is a git-ignored file inside the Engineering Team, created from a tracked template on first start.
- It is given to every Session.
- It changes only through a Change Set the user approves.
- The Lead proposes updates whenever a Session turns up a new or contradicting workshop fact.
- The project picker shows it read-only.

## User Stories

### Side panel and Assignments

1. As a user, I want a side panel listing the Lead, the six Specialists and QA, so that I can see the whole Crew at a glance.
2. As a user, I want each Crew member in the panel to show idle, working or done for the current reply, so that I know who is busy right now.
3. As a user, I want a working Specialist to show a spinner, so that I can tell at a glance that it is still running.
4. As a user, I want to see the task the Lead handed to a Specialist, so that I understand why it is working.
5. As a user, I want to see each Specialist's tool calls listed under its Assignment, with a pending or finished mark, so that I can follow what it is doing in FreeCAD, KiCad or the Project files.
6. As a user, I want to expand an Assignment to read the Specialist's final answer to the Lead, so that I can check what it reported.
7. As a user, I want a Specialist that is delegated to twice in one reply to show two Assignments, so that I can see each piece of work separately.
8. As a user, I want the chat to show only my messages, the Lead's replies, Question cards and Change Set cards, so that the conversation stays readable.
9. As a user, I want Assignments saved in the Session, so that reopening a Session after closing the browser or restarting the server still shows them.
10. As a user, I want each earlier reply to have a "Specialists" link that shows that reply's Assignments in the panel, so that I can see how an earlier Change Set came about.
11. As a user, I want the panel to show the latest reply's Assignments by default, so that I don't need to click anything during normal use.
12. As a user reading a past, read-only Session, I want its Assignments to be visible too, so that History stays explainable.
13. As a user on a narrow window, I want the panel to fold into a collapsible strip above the chat, so that the chat stays usable.
14. As a user, I want the panel to follow the light/dark theme, so that it matches the rest of the UI.

### QA

15. As a user, I want QA's full report shown under QA in the panel, so that it doesn't bury the Lead's reply.
16. As a user, I want QA's report also shown in the Change Set card next to the verification results, so that I review them together before approving.
17. As a user, I want the Lead's reply to keep only a one-line QA verdict such as "QA: pass (1 fix proposed)", so that I still see the outcome.
18. As a user reopening a Session, I want the saved QA reports to still be visible, so that nothing is lost on reload.

### Stop

19. As a user, I want a Stop button while the Crew is working, so that I can end a reply that is going in the wrong direction.
20. As a user, I want Stop to mark running Assignments as stopped in the panel, so that I can see what was interrupted.
21. As a user, I want Stop to discard whatever the stopped reply staged, so that no half-finished Change Set is left behind.
22. As a user, I want Stop to leave alone a Change Set from an earlier reply that is still waiting for my decision, so that I don't lose work I haven't reviewed.
23. As a user, I want the chat box usable again right after Stop, so that I can redirect the Crew straight away.
24. As a user, I want a stopped reply recorded in the Session as stopped, so that History shows it didn't finish.
25. As a user, I want a FreeCAD or KiCad call that is already running to be allowed to finish while no further calls are made, so that the CAD program is not left in a broken state.

### Questions

26. As a user, I want a Specialist missing a fact that decides whether the work fits, works or is safe to ask me instead of guessing, so that the design is built on real numbers.
27. As a user, I want smaller gaps filled with a stated Assumption, so that I'm not asked about trivia.
28. As a user, I want Assumptions listed in the reply or in the Project's docs, so that I can correct them.
29. As a user, I want the Lead to check the Workshop Profile, Memory, Project Instructions and earlier messages before asking me, so that I'm never asked something I've already said.
30. As a user, I want facts that can be looked up, such as a part's dimensions, sent to the Research Specialist instead of to me, so that I only answer what only I know.
31. As a user, I want a reply that raises a Question to end there, so that the Crew doesn't carry on without my answer.
32. As a user, I want Questions shown in a distinct Question card instead of in reply prose, so that I can't miss them.
33. As a user, I want each Question numbered, so that I can answer them by number.
34. As a user, I want each Question to show which Specialist or the Lead asked it, so that I understand the context.
35. As a user, I want each Question to show a suggested default when one exists, so that I can accept it quickly.
36. As a user, I want a "Use suggested defaults" button that answers every Question with its default, so that I can move on in one click.
37. As a user, I want that button disabled when any Question has no default, so that I'm not tricked into skipping a Question that needs a real answer.
38. As a user, I want to answer by typing in the normal chat box, so that there is only one way to talk to the Crew.
39. As a user, I want the Question card marked answered after I reply, so that I know it has been handled.
40. As a user, I want the Lead to re-ask instead of proceeding when my next message doesn't answer the open Questions, so that something like "where are the 3d model files?" is not taken as "go ahead".
41. As a user, I want the Lead to move on when I explicitly say "use your defaults", so that I can still skip Questions in words.
42. As a user, I want work that doesn't depend on an open Question, such as a scaffold, to still be offered in a Change Set in the same reply, so that independent progress is not blocked.
43. As a user, I want work that depends on an open Question not staged until I answer, so that I never review a Change Set built on a guess.
44. As a user, I want open Questions kept across a server restart, so that a restart doesn't make the Crew forget what it was waiting for.
45. As a user, I want my answer handed to the Specialist on its next Assignment, so that the answer actually changes the work.
46. As a user, I want my answers about this Project proposed as Memory updates in the next Change Set, so that they are not asked again in later Sessions.
47. As a user, I want my answers about my workshop proposed for the Workshop Profile instead of Memory, so that every Project benefits from them.

### Workshop Profile

48. As a user, I want a Workshop Profile holding my printers and bed sizes, tools, stock parts, filament and standing preferences, so that the Crew knows my workshop in every Project.
49. As a user, I want the Workshop Profile kept inside the Engineering Team and ignored by git, so that my personal equipment list stays out of the repository's history.
50. As a user on a fresh clone, I want the Workshop Profile created from a tracked template on first start, so that the app works without setup.
51. As a user, I want the template to have headings such as Printers, Tools, Stock and Preferences, so that it is clear what belongs there.
52. As a user, I want the Workshop Profile given to every Session in every Project, so that the Crew never needs to ask what's already there.
53. As a Mechanical Specialist user, I want parts sized against the printer bed in the Workshop Profile, so that they fit without a stated Assumption.
54. As a user, I want the Workshop Profile changed only through a Change Set I approve, so that a bad update can't slip in, especially as there is no git history to undo it.
55. As a user, I want the Lead to propose a Workshop Profile update when I answer a Question about my workshop, so that the answer is remembered.
56. As a user, I want the Lead to propose an update when I mention a new piece of equipment in passing, such as "I just got a P1S", so that the profile keeps up with me.
57. As a user, I want a fact that contradicts the profile to replace the old line instead of adding a second one, so that the profile stays short and consistent.
58. As a user, I want a Workshop Profile update with nothing else staged to come as a small Change Set of its own, so that it doesn't have to wait for other work.
59. As a user, I want the Workshop Profile update shown as a diff in the Change Set card like any other file, so that I review exactly what changes.
60. As a user, I want a "Workshop Profile" link in the project picker that shows it rendered and read-only, so that I can check what the Crew knows about me.
61. As a user, I want to edit the Workshop Profile in my own editor and have the next Session pick it up, so that I stay in control.
62. As a user, I want the Crew still unable to read or write anything else inside the Engineering Team, so that the path guard keeps protecting the app.

## Implementation Decisions

### Assignments

- An Assignment is recorded each time the Lead's delegate tool runs a Specialist. Its fields are an id, the Specialist role, the task text, the status (working, done or stopped), the ordered tool calls (name, arguments, result summary, finished flag) and the final answer.
- The backend emits Assignment lifecycle events on the existing AG-UI stream as CUSTOM events:
  - `assignment_started` with the id, role and task;
  - `assignment_tool_call` and `assignment_tool_result`, each tagged with the Assignment id;
  - `assignment_finished` with the id, status and answer.
  The existing STEP_* events may stay, but the UI uses the Assignment events.
- Tool calls are attributed to the Assignment that made them. Lead's own tool calls are attributed to the Lead.
- The Session record gains, per reply, the list of Assignments and the QA report. Older Session files without them still load.
- Session messages remain saved when a reply ends. A stopped reply is saved too, marked stopped.

### QA

- QA's report is kept separately from the Lead's reply.
  - The reply text gets a one-line verdict.
  - The full report travels in the Change Set approval interrupt metadata and in a QA Assignment.
  - Both are saved in the Session.

### Stop

- A Stop endpoint, keyed by Session, marks the running reply as cancelled.
- The delegate tool and the before-tool-call hook check the cancel flag, so no further tool or LLM calls start. An in-flight CAD call is allowed to finish.
- The stream ends with a RUN_FINISHED carrying a stopped outcome, and every running Assignment is marked stopped.
- Staged files from the stopped reply are cleared. An earlier pending Change Set's interrupt is preserved.
- The app must know which staged files belong to the current reply: any reply with a pending Change Set refuses new messages today, so a running reply's staging is all its own.

### Questions

- Specialists and the Lead get a "raise Question" tool. Its arguments are the question text and an optional suggested default.
  - Calling it records the Question on the reply.
  - A Specialist that raised a Question ends its Assignment, and its answer to the Lead says so.
- The Lead's instructions are updated:
  - pass Specialist Questions on rather than guessing;
  - check the Workshop Profile, Memory, Project Instructions and the Session before asking;
  - send lookup facts to Research;
  - not delegate work that depends on an open Question.
- Specialist instructions get the ask-versus-assume rule: ask when the fact decides fit, function or safety; otherwise state an Assumption.
- At the end of a reply with open Questions, the stream emits a CUSTOM `questions` event with the list of Questions (number, text, asked-by role, default or none). The reply is saved with them.
  - If independent work was staged, the Change Set interrupt still follows.
- Open Questions are saved in the Session record, so they survive a restart, and are injected into the Lead's next turn as unanswered.
  - The Lead decides whether the user's message answers them. If not, it re-asks and raises them again.
  - "Use suggested defaults" sends a normal user message stating that each Question takes its default.
- Answers go into the Memory update proposal, or the Workshop Profile proposal for workshop facts, on the existing Memory-update path.

### Workshop Profile

- The Workshop Profile is a markdown file in the Engineering Team folder, git-ignored, next to a tracked example template. On startup, if the file is missing, the app copies the template to it.
- Its content is injected into the Lead's and every Specialist's context for every Session.
- The Change Set gains one allowed target outside the Project: the Workshop Profile. The path guard still blocks the Crew from reading or writing any other path in the Engineering Team. Applying it follows the existing all-or-nothing apply.
- The proposal is made in the same pass that proposes Memory updates: new facts are added and contradictions replace lines.
  - If nothing else is staged and the profile changed, a Change Set containing only the profile update is offered.
- A read-only endpoint returns the profile's markdown. The project picker links to a rendered, read-only view of it.

### Frontend

- The Session view gets a two-column layout: chat and Crew panel. Below a breakpoint, the panel folds into a collapsible strip above the chat.
- The panel is driven by the Assignment events live and by the saved Assignments on reload.
- The chat:
  - drops the inline tool-call rows;
  - adds a Question card, with an answered state and the defaults button;
  - adds a Stop button while busy.
- The Change Set card shows the QA report beside the verification results.

## Testing Decisions

- **Seam.** Tests use the existing Web API seam: the FastAPI TestClient with the stub LLM and fake FreeCAD/KiCad/firmware. They assert on the AG-UI events streamed from the agent endpoint, the Session view, the new Stop and Workshop Profile endpoints, and files on disk.
- **What makes a good test.** It tests behaviour visible through the API: events, saved Session contents, staged and applied files. It does not test internals such as how the cancel flag is passed.
- **What to cover:**
  - Assignment events and their persistence (delegate once and twice).
  - The QA report split from the reply.
  - Stop discarding staged work and keeping an earlier interrupt.
  - A Specialist raising a Question: the reply ends, the `questions` event arrives, no dependent staging happens, and the Questions persist across an app rebuild.
  - Re-asking when a message doesn't answer.
  - The scaffold Change Set alongside a Question.
  - Workshop Profile creation from the template, injection into prompts (assert on the prompts the stub LLM received), updates only on approve, a standalone profile Change Set, and the path guard still refusing other Engineering Team paths.
- **Prior art:** the existing tests for Session chat, Change Sets, History/Memory, new Projects and the crew, with the stub LLM scripting tool calls.
- **Frontend:** a build check plus a manual browser checklist in each ticket, as in earlier tickets.

## Out of Scope

- Pausing a Specialist mid-Assignment and resuming it after the answer: the reply ends and the Specialist starts over.
- Streaming Specialist text token by token.
- Editing the Workshop Profile in the UI.
- Several Workshop Profiles or per-machine profiles.
- Cancelling an in-flight FreeCAD or KiCad call.
- The pending domino-stand Change Set, which the user decides in the UI.

## Further Notes

- Glossary terms added: Question, Assumption, Assignment, Workshop Profile.
- The domino-stand Session is the reproduction case: the Lead asked about layout and bed size, the user asked "where are the 3d model files?", and Mechanical modelled the stand on an assumed 220×220 mm bed.
