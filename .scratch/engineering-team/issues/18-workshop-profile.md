# 18: Workshop Profile file, template, injection and read-only view

**What to build:** A **Workshop Profile** holds facts about my workshop that hold across every Project: printers and their bed sizes, nozzle, filament on hand, tools, boards and parts I keep in stock, and standing preferences.
- **Where it lives.** It is a markdown file inside the Engineering Team folder, ignored by git, so my equipment list stays out of the repository history.
- **Template.** A tracked example template, with headings such as Printers, Tools, Stock and Preferences, is copied to it on first start if it is missing.
- **Every Session.** Its contents are given to the Lead and every Specialist in every Session of every Project. If I edit it in my own editor, the next Session picks the edit up.
- **Changes need approval.** It changes only through a Change Set I approve, since there's no git history to undo a bad update. It is the only file inside the Engineering Team a Change Set may touch. The Crew still cannot read or write anything else there.
- **Read-only view.** The project picker has a "Workshop Profile" link that shows it rendered, read-only.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 48–54 and 59–62. The glossary defines Workshop Profile.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] The Workshop Profile file is git-ignored. A tracked example template exists, and the app creates the profile from it at startup when it is missing, never overwriting an existing one.
- [x] The profile's contents are injected into the Lead's and every Specialist's context, read fresh for each Session.
- [x] A Change Set may include the Workshop Profile. Applying it follows the existing all-or-nothing apply, and the card shows its diff. The path guard still refuses every other path in the Engineering Team.
- [x] A read-only API endpoint returns the profile's markdown. The picker links to a rendered, read-only view of it.
- [x] The setup README mentions the Workshop Profile.
- [x] Offline API tests cover:
  - creation from the template, and not overwriting an existing profile;
  - the contents in the prompts the stub LLM received;
  - a Change Set update applied only on approve and untouched on reject;
  - the path guard refusing other Engineering Team paths.
- [x] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments

Implemented (92 tests pass; frontend builds).

Decisions:
- File `engineering-team/workshop.md`, ignored in the root `.gitignore`; tracked template `engineering-team/workshop.example.md` (Printers, Tools, Stock › Boards/Parts, Filament, Preferences). `create_app` copies it if missing, never overwrites.
- Change Set path form: `@engineering-team/workshop.md` (`WORKSHOP_PATH` in workspace.py) — explicit, can't collide with a Project path. `ChangeSet._target` maps it to `<app_dir>/workshop.md`; diff/apply/backup go through the same all-or-nothing code. Deleting it is refused.
- Read tools refuse that path (content is already in context); every other Engineering Team path stays refused by the guard (`../engineering-team/workshop.md` included).
- Injected into the shared context (Lead backstory and every Specialist, also New Project Sessions), read fresh at the start of each run, with a note telling the Crew how to propose a change. Automatic fact routing is ticket 19.
- `GET /api/workshop` → `{markdown}`; picker nav has a "Workshop Profile" link to a rendered read-only view.

Manual browser checklist:
- [ ] Fresh start without `workshop.md`: it is created from the template; `git status` doesn't show it.
- [ ] Picker → "Workshop Profile" shows rendered markdown; "← Projects" returns.
- [ ] Edit `workshop.md` in an editor, reopen the view / start a turn: new content is used.
- [ ] Ask the Lead to record a new printer: Change Set card shows `@engineering-team/workshop.md` diff; reject leaves file unchanged, approve updates it.
