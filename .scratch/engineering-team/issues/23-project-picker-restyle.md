# 23: Project picker restyle

**What to build:** The picker matches the Session view:
- It sits under the same top bar, with a "Projects" heading and a short line of explanation.
- Project cards have equal height and show the title, description, folder name and last Session date.
- "New project" is a dashed outline card with a + icon.
- Pagination is simple Previous/Next with "Page N of M".

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 31–34.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** 20 (App shell).

**Status:** ready-for-agent

- [ ] Cards are equal height in the grid and use the catalog's existing data.
- [ ] The "New project" card is dashed with a + icon, and is keyboard reachable.
- [ ] Previous/Next pagination shows "Page N of M".
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
