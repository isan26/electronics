# 16: Questions end the reply and get a Question card

**What to build:**
- **Ask instead of guess.** When the Lead or a Specialist is missing a fact that decides whether the work fits, works or is safe (bed size against part size, supply voltage, target board), it raises a **Question** instead of guessing.
- **Smaller gaps.** These are filled with a stated **Assumption**, listed in the reply or the Project's docs.
- **Ask, then end the reply.** A Specialist that raises a Question ends its Assignment and says so to the Lead. The Lead passes the Question on and ends the reply. It does not carry on with the work.
- **Question card.** The Questions appear in a distinct card in the chat, not in reply prose, with:
  - each Question numbered;
  - who asked it;
  - its suggested default, when there is one;
  - a **Use suggested defaults** button, disabled if any Question has no default.
- **Answering.** I answer by typing in the normal chat box. The button sends a normal message saying each Question takes its default. Once I've replied, the card is marked answered.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 26–28 and 31–39. The glossary defines Question and Assumption.

**Blocked by:** 12 (Crew panel with live Assignments).

**Status:** ready-for-agent

- [ ] The Lead and every Specialist have a raise-Question tool taking the question text and an optional suggested default.
- [ ] The Lead's and Specialists' instructions include the ask-versus-assume rule and "pass a Specialist's Question on, don't guess".
- [ ] A reply with Questions emits a `questions` event listing each Question: number, text, asked-by role, default or none. The reply is saved with them.
- [ ] The Question card renders as described. Use suggested defaults is disabled when any default is missing, and the card shows answered after the next user message.
- [ ] Offline API tests (stub LLM) cover a Specialist raising a Question: its Assignment ends, the reply ends, the event arrives and the Questions are saved. A Lead-raised Question is covered too.
- [ ] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments
