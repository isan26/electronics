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

**Status:** ready-for-agent

- [ ] Open Questions are saved in the Session record, survive an app rebuild, and are injected into the Lead's next turn as unanswered.
- [ ] The Lead's instructions:
  - re-ask when a message doesn't answer the open Questions;
  - move on with the defaults on "use your defaults";
  - check Memory, Project Instructions and the Session first;
  - route lookup facts to Research.
- [ ] A new-Project reply can carry both a scaffold Change Set and a Question card. The UI shows the Question card above the Change Set card.
- [ ] Answers to Project Questions are proposed as Memory updates in the next Change Set.
- [ ] Offline API tests:
  - Questions persist across a rebuild and appear in the next turn's prompt (assert on what the stub LLM received);
  - a scaffold Change Set and Questions come in the same reply;
  - an answer appears in the Memory proposal.
- [ ] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments
