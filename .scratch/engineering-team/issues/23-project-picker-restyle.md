# 23: Project picker restyle

**What to build:** The picker matches the Session view:
- It sits under the same top bar, with a "Projects" heading and a short line of explanation.
- Project cards have equal height and show the title, description, folder name and last Session date.
- "New project" is a dashed outline card with a + icon.
- Pagination is simple Previous/Next with "Page N of M".

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 31–34.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** 20 (App shell).

**Status:** resolved

- [x] Cards are equal height in the grid and use the catalog's existing data.
- [x] The "New project" card is dashed with a + icon, and is keyboard reachable.
- [x] Previous/Next pagination shows "Page N of M".
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Decisions**

- **Component.** The picker moved out of `App.tsx` into `frontend/src/ProjectPicker.tsx` (`App` keeps the fetch and
  page state). Its CSS replaces the old `.grid-cards`/`.card`/`.pager` rules in one labelled section of
  `index.css`: "Project picker (ticket 23)" … "end Project picker".
- **Cards are `<button>`s** in a `<ul>` (were `article tabIndex=0` with an Enter handler), so Tab, Enter and Space
  work natively and screen readers announce them as buttons. Pico's button look is reset in the picker section.
- **Equal height.** `grid-auto-rows: 1fr`, a 176 px minimum (the mockup's), and the description clamped to three
  lines (full text in its tooltip), so one long description doesn't stretch every row. The footer (folder in
  monospace with a trailing `/`, then "Last Session 29 Dec" or "No Sessions yet") sits at the bottom of each card.
- **Catalog API.** Folder name (`id`) and page count (`pages`) were already there. Added `total` (Projects across
  all pages) for the mockup's "N Projects" count beside the heading, with a test at the Web API seam
  (`test_page_reports_total_projects`).
- **Dates** use the browser locale like the Session date chip (year only when not the current one); the
  `YYYY-MM-DD` date is read as a local day, so it doesn't shift by one west of UTC. Full date is the tooltip.
- **Pagination** shows only when there is more than one page (the mockup shows it disabled on a single page; the
  spec is silent, so I kept the old behaviour). Previous/Next stay in place and are disabled at the ends;
  "Page N of M" is `aria-live`. Changing page scrolls to the top.
- "Create new project" is now "New project" (mockup and spec wording); README updated to match.

**Screenshots** (headless Chrome via puppeteer-core, against the demo server on port 8773) are in
`/tmp/claude-1000/s/210282551050/scratchpad/shots/t23/`: `before-*` and `after-*` for `picker` (the demo's 4
Projects), `picker-page2` (10 extra folders, page 2), plus `after-picker-long` (page 1 of 14 with one long
description), each at 1400 px and `-narrow` (420 px), `-light` and `-dark`.

Review against the "Project picker" artboard: heading, lead line and the count on the right match; the dashed
"New project" card with the round accent-soft + badge, "New project" and "Describe a device to the Crew" matches;
white/dark-surface cards with 12 px radius, title, muted description, divider, folder left and last Session right
match; Previous / "Page N of M" / Next are the mockup's small outlined buttons. Dark uses the `--et-*` dark
tokens and reads well. Before: a solid blue "Create new project" block, uneven card heights (the Last-session
line only on some cards, raw ISO dates), no folder, no lead line, Pico's tall buttons in the pager. Differences:
the folder uses the system monospace font (the app bundles no JetBrains Mono); at 420 px the count wraps under the
lead line, which reads fine.

**Manual check** (scripted in puppeteer, results): all card heights 176 px, including with a 5-sentence
description. Tab order from the top: Workshop Profile → Theme → New project → Bench Power Supply → Domino Stand →
…, each with a solid 2 px focus outline. The New project card's border is `dashed`. With 14 Projects: "Page 1 of
2", Previous disabled; Next → "Page 2 of 2", no New project card, 3 cards; Previous → page 1. Space on New project
opens an empty Session ("Engineering Team › New project"); Enter on Domino Stand opens its Session.
`uv run pytest`: 105 passed. `npm run build` ok; `npm run lint` 0 errors (the existing warnings in `Session.tsx`
and `CrewPanel.tsx`).
