# 01: Walking skeleton and project picker

**What to build:** I run one command inside the Engineering Team folder. A local server starts on `127.0.0.1:8765` and my browser opens a picker that shows my **Projects** as cards. The first card is always "Create new project". Each Project card shows a title, a short description and the date of the last **Session**. When the cards don't fit on one page, simple Previous and Next buttons appear. This ticket also sets up the uv/crewai 1.15.x app, the Vite React TypeScript frontend, `.env` loading, and the in-process API test harness that later tickets reuse. See the spec at `.scratch/engineering-team/spec.md`.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] One console command starts FastAPI on localhost only, serves the built frontend, and opens the browser
- [ ] The Project Catalog lists every top-level folder except the Engineering Team, `docs/` and hidden folders; folders with spaces in their names work
- [ ] A card's title and description come from the root README index row, falling back to the first paragraph of the Project's own README
- [ ] A card's last Session date comes from the Project's History, shown as empty when there is none
- [ ] There are 12 cards per page, counting the "Create new project" card, which is always first; Previous and Next appear only when needed
- [ ] Config is read from `.env`, and the committed `.env.example` lists every variable
- [ ] API tests run offline against a temporary Projects root and cover exclusions, descriptions and pagination
