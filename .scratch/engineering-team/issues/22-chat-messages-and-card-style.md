# 22: Chat messages and the shared card style

**What to build:** The conversation looks coherent:
- **My messages** are subtle right-aligned bubbles.
- **Lead replies** are full-width, unboxed markdown with a small "Lead" label, icon and time. The QA verdict is a small badge under the reply.
- **One card frame** is shared by Question cards and Change Set cards: an icon and title header, a body, and a footer with buttons on the right.
- **The Change Set card** shows:
  - its state: waiting for you, applied or rejected;
  - verification and QA as badges;
  - files as A/M rows with +/− counts, whose diff opens on click;
  - previews linked from their row;
  - a reason field with Reject and Approve in the footer.

This is a visual change only. Approve, Reject, Questions and diffs behave as before.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 23–27.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** 20 (App shell).

**Status:** resolved

- [x] User bubbles and unboxed Lead replies render both while streaming and when a past Session is reopened.
- [x] The QA verdict shows as a badge.
- [x] Question and Change Set cards use one shared card-frame component.
- [x] Change Set rows show A/M (and delete) with +/− counts. Clicking a row opens its diff, and previews are reachable from their row.
- [x] The card state reads waiting, applied or rejected. The reason field, Reject and Approve sit in the footer.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Decisions**

- **Components** (new files, Session.tsx only wires them): `CardFrame.tsx` (the shared frame: icon + title +
  meta + right-hand status header, body, footer with buttons on the right and an optional left `.card-note`; plus
  `Badge`), `QuestionCard.tsx` and `ChangeSetCard.tsx` (both on `CardFrame`; the `Change`/`Question`/`Verification`
  types moved with them), `Messages.tsx` (`UserMessage` bubble, `LeadReply`), `qa.ts` (verdict parsing).
- **Server data, through the API with tests.** Change Set file entries gain `added`/`removed` line counts (null
  for binary files), in the approval request and in a reopened Session's `pending_approval`
  (`tests/test_change_sets.py`). Saved messages gain `at` (local ISO time, to the second) so a reopened Session shows
  "Lead · 17:14" (`tests/test_history_memory.py`); a streamed reply uses the browser's time of its first token.
  Old messages without `at` show no time.
- **QA verdict badge.** The server still appends "QA: pass (full report under QA in the Crew panel)" to the reply
  (History keeps it); the frontend strips that exact trailing line from the markdown and shows "✓ QA pass · report
  in the Crew panel" (fail: red, unclear: grey "QA: see report"). The Change Set card shows the same verdict as a
  badge, read from the QA report with the server's regex, beside one badge per verification check (pass/fail/"·
  not checked"; messages in the tooltip, failing ones also listed under the badges). The full QA report is behind a
  "QA report ›" toggle (collapsed by default).
- **Change Set card.** Header: "Change Set · N files" and the state: "Waiting for you" pill / "✓ Applied to the
  Project" / "✕ Rejected, nothing applied". Rows: A/M/D letter (green/amber/red), path, Parametric Model mark,
  `+n −m` (or "binary"), chevron; a row is a button (`aria-expanded`) that opens its diff (file headers dropped,
  added/removed lines tinted). Rows start collapsed. An STL/KiCad preview row also gets a "Preview" link on the row
  that opens it; the preview sits above the diff (still only while the Change Set is open, as before). Footer: reason
  field, Reject (outline, red text), Approve (primary). Uncommitted git files after applying stay in the card body.
- **Stopped replies** keep their "[stopped …]" note and get a red "Stopped" badge instead of the red left border.
- **CSS** is one section at the end of `index.css`, "Chat messages and cards (ticket 22)"; the old `.msg`,
  `.changeset`, `.decide`, `.verdict`, `.check`, `.diff` and Question-card rules were removed. Cards are indented
  42 px to line up with the reply text (0 below 560 px).

**Screenshots** (headless Chrome, puppeteer-core, demo server on port 8772) in
`/tmp/claude-1000/s/210282551050/scratchpad/shots/t22/`: `before-*` and `after-*` for `domino` (replies + Question),
`fume` (pending Change Set) and `fume-diff` (first row opened), each `-light` and `-dark`; plus
`after-decided-approve-light.png`, `after-decided-reject-light.png` (the card after each decision) and
`after-streamed-light.png` (a message sent live in Tile Counter).

Review against the mockups (Session light/dark, and "Change Set waiting for a decision"): user bubbles are
right-aligned accent bubbles with the 14/14/4/14 corner; Lead replies are unboxed with the round users avatar,
"**Lead** · time" and the green QA pill under the text; the Question card has the circle-help header, "Waiting for
your answer" on the right, the numbered circle, "Asked by Mechanical · Suggested: 220 × 220 mm" and the subtle footer
with "Use suggested defaults" on the right; the Change Set card matches the mockup's header pill, badge row with
"QA report ›", monospace A/M rows with +/− counts and chevrons, tinted diff lines and the reason/Reject/Approve footer.
Both themes read well. Differences: the time follows the browser locale ("05:14 PM" in the headless en-US Chrome);
the mockup's "New Project scaffold" subtitle is not shown (no such data on the card); the message box is still the old
one (ticket 21) and the Crew panel text statuses are ticket 24. Not covered by a demo scene: a failing verification,
a delete row and an STL/KiCad preview row (code paths reviewed; the demo has no CAD).

**Manual check** (scripted in puppeteer): sending "Count tiles with a hall sensor." in Tile Counter streams an
unboxed Lead reply ("Lead · 05:15 PM", transparent background, no shadow) beside a right-aligned bubble; reopening
Domino Stand shows the same look with saved times. Tab reaches QA report → each file row → reason → Reject →
Approve, each with a visible ring (the reason field uses Pico's focus ring); Enter on a row sets
`aria-expanded="true"` and shows its diff; "QA report" shows the report. Approve turned the card to "Applied to the
Project" with "Uncommitted in git: none"; Reject (with a reason typed) to "Rejected, nothing applied". `uv run pytest`:
107 passed. `npm run build` ok; `npm run lint` 0 errors (warnings: the existing ref/effect ones, including
`KicadPreview`'s, which moved from Session.tsx into ChangeSetCard.tsx).

**After merging `ui-polish-attachments`** (tickets 23, 24): one conflict in `index.css` (the old Question-card rules,
removed here, beside ticket 24's new Crew panel section; kept 24's section, then this ticket's). `uv run pytest`: 108
passed; build ok; lint 0 errors. `merged-domino-*` and `merged-fume-*` in the screenshot folder show the chat and
cards unchanged beside the new Crew panel.

**Code review fixes**

- **QA report unfolded again.** The Change Set card shows the full QA report unfolded while it waits for a
  decision and folded once it is decided, as before this branch (the old `<details open>`); the
  "QA report" toggle still folds and unfolds it.

