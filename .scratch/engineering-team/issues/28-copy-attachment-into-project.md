# 28: Copy an Attachment into the Project

**What to build:** The Crew can propose keeping an Attachment in the Project, for example copying a datasheet into `docs/datasheets/`, through a normal Change Set:
- **The tool.** The Lead and Specialists can call it to copy a named Attachment to a Project path.
- **Staging.** The copy is staged like any other file, binary included, and the path guard still applies.
- **On approve** the file is written. On reject it isn't.
- **In the Change Set card** the file's row is marked "from your Attachment".

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 28 and 54, and "Copying into the Project".

**Blocked by:** 25 (Attach files to a message), 22 (Chat messages and the shared card style).

**Status:** ready-for-agent

- [ ] The copy tool is available to the Lead and the Specialists. It refuses unknown Attachment names and paths that the path guard rejects.
- [ ] A binary Attachment (such as a PDF) is staged, shown in the Change Set without a text diff, and written byte-for-byte on approve.
- [ ] The Change Set records the Attachment origin, and the card shows "from your Attachment" on that row.
- [ ] Offline API tests cover staging, approve, reject and the path guard.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
