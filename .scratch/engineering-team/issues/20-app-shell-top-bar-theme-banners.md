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

**Status:** ready-for-agent

- [ ] Pico stays the base. Palette tokens (ground, surface, border, text, muted, accent, ok/warn/error) and a type scale are defined for light and dark.
- [ ] Inter and lucide-react are installed as frontend dependencies, with no CDN, so the app works offline.
- [ ] The picker and the Session view share the top bar component. The breadcrumb's first part navigates to the picker and the old back button is gone.
- [ ] Icon buttons have tooltips and accessible labels. Every control is reachable with Tab and shows a visible focus ring.
- [ ] The theme button cycles auto → light → dark, persists the mode and does not flash on reload.
- [ ] The banner component is dismissible. A dismissed warning reappears only when the tool's status changes or the page reloads.
- [ ] On a narrow window the top bar wraps or condenses without overlapping.
- [ ] The demo server script exists and is documented in the README. It runs with no API key.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
