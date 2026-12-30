# 20: App shell: top bar, theme button, banners, icons and the demo server

**What to build:** Every page sits under one compact top bar, so the app feels like one finished tool.
- **Top bar.** A breadcrumb ("Engineering Team › Domino Stand") whose first part goes back to the picker. The current Session's date sits next to the Project name. New Session, Past Sessions, Workshop Profile and the theme are small icon buttons with tooltips and accessible labels.
- **Theme button.** One icon button cycles auto → light → dark, with a tooltip naming the current mode. It keeps the stored mode and the no-flash load.
- **Banners.** FreeCAD/KiCad warnings become slim strips with a short message, a setup link and a dismiss button. A dismissed strip stays hidden until the tool's status changes or the page reloads.
- **Look.** A slightly smaller base size (about 15 px, Inter font) and consistent spacing. The light and dark palettes are set as CSS custom properties over Pico, using the mockup palette. Unicode arrows and ticks are replaced by lucide-react icons.
- **Tooling.** A reusable "demo server" script starts the app with the stub LLM and scripted replies (domino-stand case: a scaffold applied, then Mechanical waiting on the bed-size Question), so later UI tickets can take screenshots without an API key.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 1–13, and "Look and frontend" in Implementation Decisions.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Pico stays the base. Palette tokens (ground, surface, border, text, muted, accent, ok/warn/error) and a type scale are defined for light and dark.
- [x] Inter and lucide-react are installed as frontend dependencies, with no CDN, so the app works offline.
- [x] The picker and the Session view share the top bar component. The breadcrumb's first part navigates to the picker and the old back button is gone.
- [x] Icon buttons have tooltips and accessible labels. Every control is reachable with Tab and shows a visible focus ring.
- [x] The theme button cycles auto → light → dark, persists the mode and does not flash on reload.
- [x] The banner component is dismissible. A dismissed warning reappears only when the tool's status changes or the page reloads.
- [x] On a narrow window the top bar wraps or condenses without overlapping.
- [x] The demo server script exists and is documented in the README. It runs with no API key.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Decisions**

- **Tokens.** `frontend/src/index.css` defines the mockup palette as `--et-*` custom properties for light and dark,
  on the same selectors Pico uses for its themes (`data-theme` wins, else the system preference): `--et-ground`,
  `--et-surface`, `--et-subtle`, `--et-chip`, `--et-border`, `--et-border-strong`, `--et-text`, `--et-muted`,
  `--et-faint`, `--et-accent` (+ `-hover`, `-soft`, `--et-on-accent`), `--et-user-bg`/`--et-user-text`, `--et-ok`
  (+ `-text`, `-bg`), `--et-warn` (+ `-text`, `-bg`), `--et-error` (+ `-bg`), `--et-mod`, `--et-shadow`. Type scale:
  `--et-text-xs/sm/md/base/lg/xl`, `--et-radius`, `--et-radius-lg`, `--et-space`. Pico's variables are mapped onto
  them in one `:root:root:root` block (that specificity outranks Pico's theme selectors, so one mapping serves both
  themes). Base size is `--pico-font-size: 93.75%` (15 px) at every breakpoint.
- **Font and icons.** `@fontsource-variable/inter` (bundled into the build, no CDN) and `lucide-react`.
- **Components.** `TopBar` (breadcrumb, Session date chip, page `actions`, then Workshop Profile and theme),
  `IconButton` (aria-label = tooltip text, Pico `data-tooltip`), `ThemeButton` (replaces `ThemeMenu`; mode helpers
  in `themes.ts`), `Banner` + `ToolBanner` (in `Banner.tsx`), `PastSessions` (icon button + menu, replaces the
  select), `WorkshopDialog` (the Workshop Profile is now a modal reachable from both pages, so an open Session is
  not unmounted).
- **Banners.** `ToolBanner` polls `/api/{cad,kicad}/status` every 30 s; dismissal is kept in component state keyed
  on the status (`available` + message), so it returns when the status changes or on reload. The full status
  message is the strip's tooltip; "Setup guide" links to the README section on GitHub (the app serves no docs).
  The read-only notice is a non-dismissible info `Banner`.
- **Session date** uses the browser locale ("Dec 29" in en-US, "29 Dec" in en-GB), with the year only when it is
  not the current one; the full timestamp is its tooltip.
- **Picker** got the top bar and a "Projects" `h1` only; its cards are ticket 23. Unicode ticks/arrows in the
  Change Set checks and the Crew panel (fold toggle, tool-call ticks) are lucide icons now; the rest of the Crew
  panel look is ticket 24.
- **Demo server** `scripts/demo_server.py` (documented in the README; tested in `tests/test_demo_server.py` at the
  Web API seam). It plays scripted Sessions through the real API with per-role stub LLMs, then serves the same app
  with uvicorn: Domino Stand (scaffold approved, Mechanical waiting on the bed-size Question), Fume Extractor (pending
  Change Set, QA pass), two plain Projects. It uses a temp repository and its own `workshop.md`, and symlinks the
  real `frontend/` so the current build is served. Note: an applied Change Set card is not restored on reload
  (existing behaviour), so the Change Set scene is the pending one in Fume Extractor.

**Screenshots** (headless Chrome via puppeteer-core, against the demo server) are in
`/tmp/claude-1000/s/210282551050/scratchpad/shots/t20/`: `before-*` and `after-*` for `picker`, `domino`
(reply + Question), `fume` (pending Change Set), `empty` (new-project Session) and `domino-narrow` (420 px), each
`-light` and `-dark`; plus `after-focus-theme.png`, `after-past-sessions-dark.png`, `after-workshop-dark.png`.

Review against the mockups (Session light/dark artboards): the top bar matches (brand mark, breadcrumb with chevron,
date chip, ghost icon buttons on the right, surface background with a bottom border) and the banners are the
mockup's slim warn strips with icon, bold tool name, short note, "Setup guide" and ×. Palette, Inter at 15 px and
the dark surfaces match. Before: tall Pico buttons against the top edge, a wide Past Sessions select and Theme
dropdown, two tall yellow boxes. At 420 px the actions wrap to a second row, the "Engineering Team" text collapses to
the brand mark (its accessible name stays), and the banners wrap without overlap. Differences left for later
tickets, as planned: message box (21), boxed Lead replies and card style (22), picker cards (23), Crew panel status
text (24).

**Manual check** (scripted in puppeteer, results): Tab order is Engineering Team → New Session → Past Sessions →
Workshop Profile → Theme → Setup guide → Dismiss …, each with a solid 2 px accent outline. The theme button cycles
`Theme: light` → `dark` → `auto`, writing `et-mode` and `data-theme` (removed for auto). After a reload in dark,
`data-theme="dark"` is already set at the first `readystatechange` (no flash). Dismiss hides one strip (2 → 1).
Escape closes the Workshop Profile dialog and the Past Sessions menu; the breadcrumb's first part goes back to the
picker. `uv run pytest`: 104 passed. `npm run build` ok; `npm run lint` 0 errors (warnings are the existing
ref/effect ones in `Session.tsx` and `CrewPanel.tsx`).
