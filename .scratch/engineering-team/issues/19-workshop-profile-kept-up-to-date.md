# 19: Workshop Profile kept up to date

**What to build:** The Crew keeps the Workshop Profile current as I work on more Projects:
- **Checked first.** The Lead checks the Workshop Profile before anything else when deciding whether to ask me. Once my bed size is there, no Specialist asks again, and Mechanical sizes parts against it without stating an Assumption.
- **Routed by kind.** When I answer a Question about my workshop, the answer is proposed for the Workshop Profile instead of Project Memory. Answers about this Project still go to Memory.
- **Facts mentioned in passing.** When I mention a new or changed workshop fact in passing, such as "I just got a P1S" or "my bed is actually 256 mm", the Lead proposes a profile update.
- **One line per fact.** A fact that contradicts the profile replaces the old line instead of adding a second one, so the profile stays short.
- **Standalone update.** If a reply has nothing else staged, the profile update comes as a small Change Set of its own.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 29, 47, 53 and 55–58.

**Blocked by:** 17 (Open Questions block dependent work), 18 (Workshop Profile file, template, injection and read-only view).

**Status:** ready-for-agent

- [ ] The pass that proposes Memory updates also proposes Workshop Profile updates. It separates workshop facts from Project facts, adds new facts and replaces contradicting lines.
- [ ] A reply with nothing else staged, but a changed profile, offers a Change Set containing only the profile update.
- [ ] The Lead's instructions put the Workshop Profile first in the order of what to check before asking.
- [ ] Offline API tests cover:
  - a workshop answer routed to the profile, not Memory;
  - a contradiction replacing a line;
  - a profile-only Change Set;
  - a Project answer still going to Memory.
- [ ] All tests pass. A short manual check is recorded in this ticket's comments.

## Comments
