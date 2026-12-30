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

**Status:** resolved

- [x] The frontend builds (`npm run build`) and the existing backend tests pass.
- [x] A manual check list is recorded in this ticket's comments.

## Comments

### 2026-12-29: built (frontend), browser tests in `engineering-team/frontend/e2e/workshop.spec.ts`

**Tests.** Five Playwright tests, at the browser seam with the scripted stub Crew:
- the wrench dialog's table (headers, a quoted comma in notes, the preferences below) and its case-insensitive search over name, value and notes, including "No Items match";
- "Talk to the Storekeeper" opens a Workshop Session (Storekeeper title, no Crew panel). A Change Set on `@engineering-team/inventory.csv` survives a reload, and approving it writes the CSV and shows "Applied to the Workshop Profile" with no git status. The dialog's table then shows the new Item;
- the home page's Workshop Session card, the "Workshop" group, resuming and deleting a past Workshop Session (going back keeps it, unlike a Draft);
- the Storekeeper's Question card ends its reply, and the answer resumes it;
- no FreeCAD/KiCad banners in a Workshop Session.
`scripts/e2e_server.py` now seeds the app dir with a one-preference `workshop.md` and a four-Item `inventory.csv`, and scripts the Storekeeper (see its docstring). The full suite passes: 13 e2e tests, 179 backend tests and `npm run build`.

**Decisions**
- `Session.tsx` takes a `workshop` prop for a new Workshop Session. A reopened one learns it from the view's `workshop` flag. A Workshop Session is never treated as a Draft, even though `project_id` is null, so leaving it doesn't delete it. Its list and create endpoints are `/api/workshop/sessions`. Its top bar reads "Workshop · Storekeeper" and has New Workshop Session and Past Sessions (the menu has a "Workshop" heading). It has no Crew panel (the grid gets one column) and no FreeCAD/KiCad banners, since the Storekeeper has no such tools. The file-processing banner stays because Attachments matter here. Replies are labelled "Storekeeper", with no "Specialists" link. The Change Set card says "Applied to the Workshop Profile" and shows no git status, as ticket 32 says to ignore it. The reloaded interrupt message names the Workshop Profile. The placeholder is "Message the Storekeeper", and the empty Session's greeting and example prompts are for cataloguing.
- `App.tsx`: the opened Session can be `{ workshop: n }`, where a counter keys each new one so a second "Talk to the Storekeeper" starts a fresh Session. Starting one closes the wrench dialog in the same render. Otherwise the dialog would remount over the Session as the page switches from the picker. The picker's "Workshop" group is fetched from `GET /api/workshop/sessions` and reloaded on return. Delete asks `confirm()` first, then calls `DELETE /api/sessions/{id}`.
- `ProjectPicker.tsx`: a "Talk to the Storekeeper" card sits next to New project on page 1. It has its own class (`workshop-session`) so `.new-project` selectors still match one card. The "Workshop" group is a labelled region below the grid, shown only when there are Workshop Sessions.
- `WorkshopDialog.tsx`: Inventory heading with an Item count and the Storekeeper button, then a search field, then a table that scrolls inside the dialog with a sticky header, then the preferences markdown. Notes keep their line breaks (`pre-line`). The empty Inventory shows only the hint and the button, with no search field or table. The read-only note now names both `inventory.csv` and `workshop.md`.
- Not covered by e2e: Stop and Attachments in a Workshop Session (the page code is shared with Project Sessions, and the backend tests cover them), and the empty-Inventory hint (the e2e Inventory is seeded).

**Manual checks**
1. Fresh checkout (header-only `inventory.csv`): the wrench dialog shows the empty-Inventory hint and the "Talk to the Storekeeper" button, with no table.
2. Wrench dialog with Items: search for `100nF`, `drawer 3` and a name in mixed case. Rows filter, and clearing the field brings all back. A long table scrolls inside the dialog and its header stays.
3. "Talk to the Storekeeper" from the dialog over a Project Session: the dialog closes and a Workshop Session opens, titled "Workshop · Storekeeper", with no Crew panel and no CAD/KiCad banners.
4. Attach a photo (drop, paste and the paperclip), send. The Storekeeper gets it, and the chip shows in the message.
5. Have it propose an Inventory change. The diff shows the CSV rows. Reload: the Change Set is still there. Approve: "Applied to the Workshop Profile", no git status, and `inventory.csv` is updated. Reject in another round: nothing changes.
6. Stop during a Storekeeper reply: the reply ends with the stopped note.
7. A Storekeeper Question: the card says "Asked by Storekeeper", and answering by number resumes.
8. Home page: the "Talk to the Storekeeper" card next to New project. The "Workshop" group lists past Workshop Sessions, newest first. Resume one, then delete one (confirm prompt) and see it disappear.
9. In a Workshop Session: New Workshop Session (+) starts a fresh one, and Past Sessions shows the "Workshop" heading and switches between them.
10. Back from a Workshop Session keeps it (it's in the Workshop group), while back from a Draft still drops the Draft.
11. Dark theme: the dialog table, the Workshop card and the group look right.

