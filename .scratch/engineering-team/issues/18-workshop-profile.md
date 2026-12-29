# 18: Workshop Profile file, template, injection and read-only view

**What to build:** A **Workshop Profile** holds facts about my workshop that hold across every Project: printers and their bed sizes, nozzle, filament on hand, tools, boards and parts I keep in stock, and standing preferences.
- **Where it lives.** It is a markdown file inside the Engineering Team folder, ignored by git, so my equipment list stays out of the repository history.
- **Template.** A tracked example template, with headings such as Printers, Tools, Stock and Preferences, is copied to it on first start if it is missing.
- **Every Session.** Its contents are given to the Lead and every Specialist in every Session of every Project. If I edit it in my own editor, the next Session picks the edit up.
- **Changes need approval.** It changes only through a Change Set I approve, since there's no git history to undo a bad update. It is the only file inside the Engineering Team a Change Set may touch. The Crew still cannot read or write anything else there.
- **Read-only view.** The project picker has a "Workshop Profile" link that shows it rendered, read-only.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 48–54 and 59–62. The glossary defines Workshop Profile.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The Workshop Profile file is git-ignored. A tracked example template exists, and the app creates the profile from it at startup when it is missing, never overwriting an existing one.
- [ ] The profile's contents are injected into the Lead's and every Specialist's context, read fresh for each Session.
- [ ] A Change Set may include the Workshop Profile. Applying it follows the existing all-or-nothing apply, and the card shows its diff. The path guard still refuses every other path in the Engineering Team.
- [ ] A read-only API endpoint returns the profile's markdown. The picker links to a rendered, read-only view of it.
- [ ] The setup README mentions the Workshop Profile.
- [ ] Offline API tests cover:
  - creation from the template, and not overwriting an existing profile;
  - the contents in the prompts the stub LLM received;
  - a Change Set update applied only on approve and untouched on reject;
  - the path guard refusing other Engineering Team paths.
- [ ] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments
