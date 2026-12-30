# 24: Crew panel role icons and status dots

**What to build:** The Crew panel can be scanned at a glance:
- Each Crew member has a small role icon.
- Status is a coloured dot, not uppercase text: grey idle, pulsing blue working, amber waiting on a Question, green done, red error or stopped.
- The working dot doesn't pulse when I prefer reduced motion.
- The current Assignment is expanded and finished ones are folded.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 35–38.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** 20 (App shell).

**Status:** ready-for-agent

- [ ] Role icons come from lucide-react.
- [ ] Status dots use the palette's ok/warn/error/accent colours, with an accessible text label such as a tooltip or visually hidden text.
- [ ] The pulse animation is disabled under `prefers-reduced-motion`.
- [ ] The current Assignment is open and finished ones are folded. Panel behaviour is otherwise unchanged.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
