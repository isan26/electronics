# 17: Open Questions block dependent work; answers go to Memory

**What to build:**
- **Kept until answered.** Unanswered Questions stay open in the Session, across a server restart, and are fed into the Lead's next turn.
- **No answer means ask again.** If my next message doesn't answer them, the Lead asks again instead of proceeding. A message like "where are the 3d model files?" is not taken as "go ahead". The Lead moves on when I answer, or when I say "use your defaults" (or press the button).
- **Look before asking.** Before asking me, the Lead checks Memory, Project Instructions and the Session so far. It sends facts that can be looked up, such as a part's dimensions, to the Research Specialist.
- **Independent work goes ahead.** Work that doesn't depend on an open Question, such as a new Project's scaffold, can still be offered in a Change Set in the same reply as the Question card. Work that depends on the answer is not staged until I answer.
- **Answers reach the work.** My answers go to the Specialist on its next Assignment, and are proposed as Memory updates in the next Change Set.

This is the domino-stand case. The Lead asked about layout and bed size. I replied "where are the 3d model files?", and Mechanical modelled the stand on an assumed 220×220 mm bed.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 29–30 and 40–46.

**Blocked by:** 16 (Questions end the reply and get a Question card).

**Status:** resolved

- [x] Open Questions are saved in the Session record, survive an app rebuild, and are injected into the Lead's next turn as unanswered.
- [x] The Lead's instructions:
  - re-ask when a message doesn't answer the open Questions;
  - move on with the defaults on "use your defaults";
  - check Memory, Project Instructions and the Session first;
  - route lookup facts to Research.
- [x] A new-Project reply can carry both a scaffold Change Set and a Question card. The UI shows the Question card above the Change Set card.
- [x] Answers to Project Questions are proposed as Memory updates in the next Change Set.
- [x] Offline API tests:
  - Questions persist across a rebuild and appear in the next turn's prompt (assert on what the stub LLM received);
  - a scaffold Change Set and Questions come in the same reply;
  - an answer appears in the Memory proposal.
- [x] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments

**Done (agent).**
- The Session record now has `open_questions` (the Questions waiting for an answer) and `answered_questions` (closed ones, each with the `answer`: the user message that closed it). Both are saved in `.crew/sessions/<id>.json`, so they survive a restart. `DraftRecord` has them too, and `_adopt` copies them onto the new Project's record. `GET /api/sessions/{id}` returns `open_questions`.
- `make_session_flow(open_questions=…)`: at the start of a turn with open Questions, the Lead's prompt gets a block between "Conversation so far" and "User's new message". It lists the Questions as **UNANSWERED open Questions from your previous reply**, numbered, with who asked and the default. It also states the rule: if the message doesn't answer one, raise it again with raise_question instead of proceeding, and stage or delegate nothing that depends on it; on an answer or "use your defaults", go on; any Question not raised again counts as answered. The Lead's backstory gets `REASK_RULE`: a message that doesn't answer is not permission to go ahead; re-ask before delegating; put answers in the Specialist's task; the defaults wording and the defaults-button message mean go on with the defaults and list them as Assumptions. It also says to check Memory, Project Instructions, the Project files and the Session first, and to send lookup facts to Research (wording updated from ticket 16).
- Answers reach the work: on that turn, each Specialist's task (but not QA's) gets the open Questions and the user's reply to them added at the end.
- Closing (`questions.close_questions`), after a reply ends normally: an open Question that the reply raised again (same text, ignoring case and spacing) stays open; one it did not raise again is closed and gets the user's message as its answer; Questions new in this reply are open. A stopped or failed reply leaves the open Questions as they were. Approving or rejecting a Change Set doesn't touch them.
- Memory: `propose_memory(answered=…)` gives the summariser the Questions just closed and the answer ("Questions the Crew asked, which the user's message answers: … The user's answer: …"), and its prompt says to record them as lasting Project facts. The update is staged in that turn's Change Set, which is the next one after the answer.
- UI: the Question card still sits above the Change Set card, live and on reload. While a Change Set is open, an unanswered card says: "**First approve or reject the Change Set below**, then answer here in the chat box, by number. These Questions stay open until you answer." Sending still discards an open Change Set, and the chat box stays disabled while one is open (unchanged).
- Tests: `tests/test_open_questions.py` (4):
  - domino-stand case: scaffold and Question in one reply, Question event before the interrupt; approve; Questions move to the new Project's record; restart; "where are the 3d model files?". Asserts the Lead's prompt has the UNANSWERED block before the message, the re-ask rule and the backstory rules; the re-raised Question stays open; Memory got no answers.
  - answer: closes the Question, which is persisted with its answer; the answer is in the Mechanical task; the Memory prompt has the Question and the answer, and `.crew/memory.md` is in the next Change Set and applies.
  - the defaults message closes the Questions; the next turn has no block.
  - a failed reply keeps them open.
- `uv run pytest`: 87 passed. `npm run build` passes.

Decisions:
- Close by "raised again or not": the Lead decides whether a message answers, which is the only thing that can understand it, and the app records the result. Side effect: a Question the Lead rephrases when re-asking closes the old one and opens a new one. The old one is then given to the Memory pass with a non-answer. The summariser prompt says to record only real answers, and the user reviews the Memory diff anyway.
- Delegation is still blocked only after a Question in the *current* reply (ticket 16). An open Question from an earlier turn does not block delegation in code, because the app can't tell whether the new message answers it. Holding back dependent work is by instruction (block and rule) only.
- Every closed Question goes to Memory. Sending workshop facts to the Workshop Profile is left to tickets 18/19.
- The UI's "answered" mark is still "any later user message". If the Lead re-asks, a new card appears. The UI doesn't use the backend `open_questions` yet.

Manual browser checklist (not yet run; needs an API key):
- [ ] "Create new project", then describe a domino stand without a bed size. The reply shows a Question card (bed size) **above** a scaffold Change Set card, and the card says to approve or reject the Change Set first. The chat box is disabled.
- [ ] Approve. The chat box unlocks, the Question card is still waiting, and **Use suggested defaults** is enabled if a default is given.
- [ ] Send "where are the 3d model files?". The Lead answers briefly and asks the bed-size Question again in a new card, with no Mechanical Assignment and no model staged.
- [ ] Restart the server and reload. The card is still there; `GET /api/sessions/<id>` shows `open_questions`.
- [ ] Answer "256 x 256 mm". Mechanical's Assignment task in the Crew panel includes the Question and your answer, and the Change Set includes a `.crew/memory.md` diff recording the bed size.
- [ ] Repeat with "use your defaults". The Lead goes on with 220 × 220 mm and lists it as an Assumption.
