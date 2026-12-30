# 33: Workshop UI: Inventory table and Storekeeper entry points

**What to build (frontend):**
- **Wrench dialog.**
  - A read-only Inventory table (name, value, notes) with a case-insensitive search over all three columns.
  - The preferences markdown below the table.
  - A hint to talk to the Storekeeper when the Inventory is empty.
  - The existing read-only note.
  - A "Talk to the Storekeeper" button that creates a Workshop Session and opens it.
- **Home page.** A Workshop Session entry next to New Project, and a "Workshop" group listing past Workshop Sessions that can be resumed and deleted.
- **Session page.** A Workshop Session shows a Storekeeper title and has no Crew panel or Project git status. Message box, Attachments, Question card, Change Set card and Stop work as they do for Project Sessions.

See the spec: `.scratch/engineering-team/spec-storekeeper-inventory.md`, stories 21, 22, 24, 25, 44, 50–54, and the Implementation Decisions under "Frontend".

**Blocked by:** 30 (The Inventory CSV file), 32 (Workshop Sessions with the Storekeeper).

**Status:** ready-for-agent

- [ ] The frontend builds (`npm run build`) and the existing backend tests pass.
- [ ] A manual check list is recorded in this ticket's comments.

## Comments
