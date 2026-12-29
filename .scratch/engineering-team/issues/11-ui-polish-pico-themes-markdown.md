# 11: UI polish with Pico CSS, themes and rendered markdown

**What to build:** The web UI looks like a finished tool rather than a bare prototype, and I can choose how it looks. It is restyled with [Pico CSS](https://picocss.com/), replacing most of the hand-written CSS, so the project picker, Session chat, Change Set card, banners and buttons all share one design. I can switch between light, dark and "follow my system" (auto) modes from a small theme menu in the header. My choice is remembered between visits.

Crew replies, and any other markdown shown in the UI, are rendered as formatted markdown instead of raw text: headings, bold, bullet and numbered lists, tables, inline code and fenced code blocks. Today the replies show literal `**`, `|` and `-` characters, which is hard to read. Streaming replies must render cleanly as they arrive and must not flicker or break half-way through a table or code block.

**Blocked by:** None (can start immediately). Builds on the frontend from tickets 01–09.

**Status:** resolved

- [x] Pico CSS is the base stylesheet, installed as a frontend dependency rather than loaded from a CDN, so the app works offline. Custom CSS is kept to what Pico doesn't cover: the diff colours, the STL viewer and the agent activity strip.
- [x] The project picker is a responsive card grid in Pico's style. The "Create new project" card stays first and stands out, and pagination stays simple.
- [x] The Session view, the Change Set card (diffs, previews, QA verdict, Approve and Reject with a reason) and the FreeCAD/KiCad banners all use Pico components and stay readable in both light and dark mode.
- [x] The theme menu offers only auto (follow system), light and dark, on the default Pico colour. The choice is stored in the browser and applied before the first paint, so the page doesn't flash the wrong theme on load.
- [x] Crew replies render as markdown, including GitHub-style tables and fenced code blocks, both while streaming and when a past Session is reopened.
- [x] Rendered markdown is safe: raw HTML in a reply is not executed, and links open in a new tab.
- [x] Diffs keep their monospace, coloured line-by-line display and are not run through the markdown renderer.
- [x] The frontend builds and all existing tests still pass. A frontend test, or a short manual checklist in this ticket's comments, covers theme switching and markdown rendering.

## Comments

Implemented with `@picocss/pico`, `react-markdown` and `remark-gfm` (npm, no CDN). A small Vite plugin in `frontend/vite.config.ts` serves (dev) and emits (build) Pico's colour themes as `/pico/<colour>.css`; `index.html` links one and an inline script reads `localStorage` (`et-colour`, `et-mode`) to set the link and `data-theme` before first paint. `ThemeMenu.tsx` (Pico dropdown in the picker nav and Session header) swaps them at runtime. `Markdown.tsx` renders assistant messages from both streamed deltas and reopened Sessions (`skipHtml`, links `target="_blank" rel="noopener noreferrer"`); user messages and diffs stay plain text. Custom CSS (`index.css`) is now only layout, diff colours (light/dark), STL/KiCad previews and the activity strip, using Pico variables.

Checked: `npm run build`, `npm run lint` (only the 3 pre-existing warnings), `uv run pytest` (62 passed); server-side render of tables, links, `<script>`/`<img onerror>` stripped, partial table and unclosed code fence render without errors. Not viewed in a real browser.

Manual checklist:
- [ ] Theme menu: pick dark, light, auto; reload — no flash, choice kept. Project card titles, descriptions and "Last session" readable in both modes.
- [ ] Picker: "+ Create new project" card first and highlighted; cards wrap on a narrow window; pagination works.
- [ ] Ask the Lead for a reply with a table, list and code block; it renders while streaming and after reopening the Session from Past Sessions.
- [ ] A reply containing `<b>x</b>` shows no HTML; links open in a new tab.
- [ ] Change Set card: diffs monospace and coloured in both modes; Approve/Reject and banners readable.

Follow-up after review: themes now mean light/dark only. Removed the colour-theme choice, the `/pico/<colour>.css` Vite plugin and `et-colour`; Pico's default stylesheet is imported in `main.tsx`, `et-mode` and the no-flash script remain. Project cards had white text because `role="button"` on the `<article>` pulled in Pico's button rule (`--pico-color: var(--pico-primary-inverse)`, button background); dropped the role (cards stay focusable with Enter), so cards use the normal card background and text colours.
