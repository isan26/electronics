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

**Status:** resolved

- [x] The Lead and every Specialist have a raise-Question tool taking the question text and an optional suggested default.
- [x] The Lead's and Specialists' instructions include the ask-versus-assume rule and "pass a Specialist's Question on, don't guess".
- [x] A reply with Questions emits a `questions` event listing each Question: number, text, asked-by role, default or none. The reply is saved with them.
- [x] The Question card renders as described. Use suggested defaults is disabled when any default is missing, and the card shows answered after the next user message.
- [x] Offline API tests (stub LLM) cover a Specialist raising a Question: its Assignment ends, the reply ends, the event arrives and the Questions are saved. A Lead-raised Question is covered too.
- [x] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments

**Done (agent).** New `src/engineering_team/questions.py`: `ReplyQuestions` (the current reply's Questions, numbered from 1, cleared as each reply starts, shared by the Flow and `Session.questions`) and `RaiseQuestion` (`raise_question(question, default=None)`), one instance per agent bound to its role. Calling it records `{number, text, asked_by, default|null}`.
- A Specialist that raised a Question: the before-tool-call hook (`_path_guard`) then refuses every tool of that agent except `raise_question`, so it can add more Questions but nothing else, and the tool result tells it to give its final answer at once, saying it is waiting. `run_specialist` appends `[<Role> is waiting on Question(s) N … end your reply.]` to the answer the Lead gets.
- After any Question in a reply, `delegate_to_specialist` starts no Specialist ("A Question for the user is open in this reply…").
- Prompts: `ASK_RULE` (ask when a fit/function/safety fact is missing and not in the Project/Memory/conversation; otherwise a stated Assumption, listed) is in every Specialist's backstory but QA's, and in the Lead's, with: look before asking, lookup facts go to Research, pass a Specialist's Question on and don't guess, don't delegate dependent work, don't repeat Questions in prose (the card shows them), list Assumptions.
- `_turn`: at a normal reply end with Questions, the reply text is sent (if it had not streamed), then CUSTOM `questions {questions: [...]}`, then RUN_FINISHED or the Change Set interrupt. The assistant message is saved with `questions` (also written to the History file; `DraftRecord` and `_adopt` carry it).
- Frontend: Question card (`QuestionCard` in `Session.tsx`) after the reply it belongs to, live and on reload: numbered, "asked by", the suggested default or "No suggested default", a **Use suggested defaults** button (disabled if any default is missing, or while busy / a Change Set is open / read-only). It sends a normal user message: `Use the suggested defaults for the open Questions:` + one line `N. <question> — <default>` each. The card shows "answered" (and hides the button) once any user message follows it.
- Tests: `tests/test_questions.py` (4): Specialist Question (its later `propose_change` is blocked, Assignment ends `done`, the Lead is told it waits, a second delegation starts nothing, `questions` event after the reply text, plain RUN_FINISHED, saved and returned by GET); Lead-raised Questions with and without default; next turn's prompt lists the earlier Questions and a new reply starts with none; QA has no `raise_question`. `uv run pytest`: 83 passed. `npm run build` passes.

Decisions:
- QA gets no `raise_question`: it reviews a Change Set already made, and a question from QA would come after the work it should have blocked. It reports problems in its verdict instead.
- The Lead is not blocked from its own tools after a Question (only from delegating), so independent work such as `propose_new_project` or a scaffold can still be staged (ticket 17 territory). Not carrying on with dependent work is by instruction only.
- Blocking all delegation after any Question is the conservative choice; ticket 17 may relax it for independent Specialist work.
- A Specialist may raise several Questions before it ends (rather than `result_as_answer=True`, which would end on the first one). Its other tool calls are refused by the hook; crewai reports "Tool execution blocked by hook", and the run is still bounded by `max_iter`.
- The Lead's history now lists each earlier reply's Questions (`[Question N (asked by X): … Suggested default: …]`), so an answer or the defaults message makes sense next turn. Marking them open/unanswered, re-asking and Memory are left to ticket 17.
- A stopped or failed reply emits and saves no Questions.
- If a reply has both staged files and Questions, both are emitted (card, then Change Set card). The chat box stays disabled while the Change Set is open, and sending still discards an open Change Set (unchanged; ticket 17 handles coexistence).
- "Answered" is derived in the UI from a later user message; there is no backend answered flag yet.

Manual browser checklist (not yet run; needs an API key):
- [ ] In a Project, ask for a 3D-printed part with no bed size in the Project/Memory (e.g. "make a domino stand for 28 dominoes"). Mechanical's Assignment ends with "waiting on Question…"; the reply is short and says what it waits for; a Question card follows it: "1. …bed size… asked by Mechanical", with a suggested default if given.
- [ ] Crew panel: no Specialist is delegated to after the Question; no Change Set card appears (unless something independent was staged).
- [ ] With every Question having a default, **Use suggested defaults** is enabled; press it: a user message "Use the suggested defaults for the open Questions: 1. … — …" is sent, and the card shows "answered" without the button.
- [ ] Ask something that makes the Lead ask a Question without a default (e.g. "build me a controller board" with no board named): the card shows "No suggested default" and the button is disabled. Typing an answer marks the card answered, and the Lead's next reply uses it.
- [ ] Reload the page / restart the server: the card is still there after its reply, answered or not.
- [ ] Light and dark theme: the card is readable in both.

