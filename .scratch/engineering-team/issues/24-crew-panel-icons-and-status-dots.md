# 24: Crew panel role icons and status dots

**What to build:** The Crew panel can be scanned at a glance:
- Each Crew member has a small role icon.
- Status is a coloured dot, not uppercase text: grey idle, pulsing blue working, amber waiting on a Question, green done, red error or stopped.
- The working dot doesn't pulse when I prefer reduced motion.
- The current Assignment is expanded and finished ones are folded.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 35–38.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** 20 (App shell).

**Status:** resolved

- [x] Role icons come from lucide-react.
- [x] Status dots use the palette's ok/warn/error/accent colours, with an accessible text label such as a tooltip or visually hidden text.
- [x] The pulse animation is disabled under `prefers-reduced-motion`.
- [x] The current Assignment is open and finished ones are folded. Panel behaviour is otherwise unchanged.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Decisions**

- **Icons** (lucide-react, 16 px, faint when idle): Lead `Users`, Electronics `Cpu`, Firmware `Code`, Research
  `Search`, Mechanical `Box`, PCB `CircuitBoard`, QA `ShieldCheck`, as in the mockup.
- **Dots.** `Dot` in `CrewPanel.tsx` is a `span.dot[data-state]` with `role="img"`, `aria-label` and `title` (the
  tooltip): `idle` (`--et-faint`), `working` (`--et-accent`, pulsing), `waiting` ("waiting on a Question",
  `--et-warn`), `done` (`--et-ok`), `error` / `stopped` (`--et-error`). Next to a non-idle dot the header shows the
  same word in small muted lowercase (mockup), `aria-hidden` so it isn't read twice. The pulse is `@keyframes
  et-pulse`, switched off under `prefers-reduced-motion: reduce`.
- **Waiting** is derived in the frontend, with no API change: `Session.tsx` passes `waiting` = the `asked_by` of the
  Questions still open (no user message after the Question card; the card's own "answered" rule). An earlier reply
  shown in the panel gets none. A member is waiting when it has no working Assignment and one of its Questions is
  open; the waiting Assignment is the role's last one that called `raise_question` (else its last). The Lead can
  be waiting too. A member whose last Assignment ended in error or stopped is red.
- **State is a `data-state` attribute** on `.member` and `.assignment`, not a class: `.error` is a global class in
  `index.css` (the chat error line) and coloured the role name red.
- **Assignments** are now one card each, a `<details>` that is open while the Assignment is working or waiting on a
  Question, and folded when finished. Its summary is the dot and the task's first line; the full task shows inside
  only when it is longer than that line. Tool calls and the "Answer to the Lead" fold are inside, as before.
  Everything else (fold strip below 900 px, earlier-reply view, Specialists link, reducer) is unchanged.
- **CSS.** The old `.member` / `.status` / `.assignment` rules were removed from the Session block; the new rules are
  in one section at the end of `index.css`, "Crew panel: role icons, status dots, Assignment cards (ticket 24)".

**Checks.** No backend behaviour changed, so no new Web API tests. `check24.mjs` (headless Chrome against the demo
server, plus a local proxy that holds a scripted live run open with Electronics working and Firmware finished in
error) asserts: a lucide icon per member, no uppercase status text, a text label on every dot, colours read from
the `--et-*` tokens (Mechanical amber, Lead green, idle grey, working blue, error red), the pulse and its absence
under reduced motion, the waiting/working Assignment open and finished ones folded. It failed 13/13 before the
change and passes 13/13 after. Scripts: `/tmp/claude-1000/s/210282551050/scratchpad/shot-tool-t24/check24.mjs`
and `shoot24.mjs`.

**Screenshots** in `/tmp/claude-1000/s/210282551050/scratchpad/shots/t24/`: `before-*` and `after-*` for `domino`
(Mechanical waiting), `fume` (finished Firmware and QA) and `domino-narrow` (420 px, panel unfolded), each `-light`
and `-dark`, full page and `-panel-` crops; `check-live-panel.png` (working + error) and `check-domino-panel.png`.

Review against the mockup's Crew panel: rows match (icon, name, muted state word, dot on the right; idle rows grey
with a faint icon), and the open Assignment is the mockup's bordered card with its dot, task, tool calls with ticks
and the accent "Answer to the Lead" link. Before: uppercase DONE/IDLE text, a left accent rule and a separate fold
for the task, so the task and the answer were both folds and tool names wrapped in code chips. Differences kept on
purpose: the mockup's header note ("This reply · 2 Assignments") and selected-row tint are not added (no such
behaviour today); the card header shows the task rather than "Mechanical · waiting on Question 1" (the Question
number is not in the panel's data); assignment cards sit under their member instead of below the list, so several
Assignments stay readable. Dark mode uses the dark tokens throughout; at 420 px the strip still folds and the card
fits.

**Manual check.** The cards are native `<details>`, so their summaries are focusable and keyboard-toggleable. The
`open` prop follows the Assignment's state (open while working or waiting, folded once finished); between changes
it stays as the user set it. The live fold-on-finish transition was not checked in the browser (the scripted run
starts and finishes Firmware's Assignment at once). After merging ticket 23: `check24.mjs` 13/13 (picker selector
updated for the new `.project-card`), `merged-*` screenshots taken; `uv run pytest`: 105 passed. Before the merge: 104 passed.
`npm run build` ok; `npm run lint` 0 errors (7 warnings, all existing ones in `Session.tsx` and `CrewPanel.tsx`).
