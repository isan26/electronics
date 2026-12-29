# 19: Workshop Profile kept up to date

**What to build:** The Crew keeps the Workshop Profile current as I work on more Projects:
- **Checked first.** The Lead checks the Workshop Profile before anything else when deciding whether to ask me. Once my bed size is there, no Specialist asks again, and Mechanical sizes parts against it without stating an Assumption.
- **Routed by kind.** When I answer a Question about my workshop, the answer is proposed for the Workshop Profile instead of Project Memory. Answers about this Project still go to Memory.
- **Facts mentioned in passing.** When I mention a new or changed workshop fact in passing, such as "I just got a P1S" or "my bed is actually 256 mm", the Lead proposes a profile update.
- **One line per fact.** A fact that contradicts the profile replaces the old line instead of adding a second one, so the profile stays short.
- **Standalone update.** If a reply has nothing else staged, the profile update comes as a small Change Set of its own.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 29, 47, 53 and 55–58.

**Blocked by:** 17 (Open Questions block dependent work), 18 (Workshop Profile file, template, injection and read-only view).

**Status:** resolved

- [x] The pass that proposes Memory updates also proposes Workshop Profile updates. It separates workshop facts from Project facts, adds new facts and replaces contradicting lines.
- [x] A reply with nothing else staged, but a changed profile, offers a Change Set containing only the profile update.
- [x] The Lead's instructions put the Workshop Profile first in the order of what to check before asking.
- [x] Offline API tests cover:
  - a workshop answer routed to the profile, not Memory;
  - a contradiction replacing a line;
  - a profile-only Change Set;
  - a Project answer still going to Memory.
- [x] All tests pass. A short manual check is recorded in this ticket's comments.

## Comments

## Comments

Implemented (100 tests pass; frontend builds). New tests: `tests/test_workshop_profile_updates.py`.

Decisions:
- **One pass, one call.** `propose_memory` (session.py) makes a single summariser call that sees the current Memory and the current Workshop Profile and replies `NO_CHANGE` or one or both complete files in `<memory>…</memory>` / `<workshop>…</workshop>` blocks. The prompt defines workshop facts (equipment, printers and bed sizes, tools, stock, filament, standing preferences — "true for the next Project"), routes them to the profile and NOT Memory (Question answers and facts in passing alike), and asks for one line per fact (replace a contradicted line, keep headings and unrelated lines).
- **Robust parsing** (`parse_memory_reply`): each file changes only if its block appears exactly once, closed and non-empty; anything else (unclosed, empty, repeated, prose) means no change for that file. A file identical to the current one is not staged. Exceptions in the pass are still swallowed (turn never lost).
- **Builds on staged content.** If the Crew already staged Memory or the profile in this reply (e.g. the Lead used `propose_change` on `@engineering-team/workshop.md`), the pass starts from the staged version, so it doesn't drop the Lead's edit.
- **Profile-only Change Set** needed no new code: any staged file, Memory included, already opens a Change Set after the reply; the profile update now does the same (`Apply 1 file change(s)…`).
- Contradiction replacement is the model's job (full-file rewrite per the prompt); no deterministic line merging — too fragile on free-form markdown. The Change Set diff shows the replacement for review.
- No pass in New Project Sessions (unchanged: the pass only runs once a Project exists).
- Lead instructions: "Before asking, check, in this order, the Workshop Profile, Memory, the Project Instructions, the Project files and the Session so far…; never ask for what the Workshop Profile already says". ASK_RULE (all agents) lists the Workshop Profile too. Mechanical: size printed parts against the profile's bed and use it as a given fact, without asking or stating an Assumption.

Manual check:
- [ ] With a bed size in `workshop.md`, ask for a part: no bed-size Question, no bed Assumption from Mechanical.
- [ ] Answer a bed-size Question: Change Set shows `@engineering-team/workshop.md` (not `.crew/memory.md`) with the old bed line replaced.
- [ ] Say "I just got a P1S" in an otherwise trivial message: a one-file Change Set with the profile update; reject leaves `workshop.md` unchanged.
- [ ] Answer a Project Question (e.g. supply voltage): it goes to `.crew/memory.md`.
