# 28: Copy an Attachment into the Project

**What to build:** The Crew can propose keeping an Attachment in the Project, for example copying a datasheet into `docs/datasheets/`, through a normal Change Set:
- **The tool.** The Lead and Specialists can call it to copy a named Attachment to a Project path.
- **Staging.** The copy is staged like any other file, binary included, and the path guard still applies.
- **On approve** the file is written. On reject it isn't.
- **In the Change Set card** the file's row is marked "from your Attachment".

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 28 and 54, and "Copying into the Project".

**Blocked by:** 25 (Attach files to a message), 22 (Chat messages and the shared card style).

**Status:** resolved

- [x] The copy tool is available to the Lead and the Specialists. It refuses unknown Attachment names and paths that the path guard rejects.
- [x] A binary Attachment (such as a PDF) is staged, shown in the Change Set without a text diff, and written byte-for-byte on approve.
- [x] The Change Set records the Attachment origin, and the card shows "from your Attachment" on that row.
- [x] Offline API tests cover staging, approve, reject and the path guard.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

- **Tool.** `copy_attachment {attachment, path}` (`session.py::CopyAttachment`) is given to the Lead and every Specialist, QA included, because they all hold `propose_change`. It resolves the name against every Attachment of the Session (earlier messages and the current one; the newest wins when two share a name). An unknown name is refused with a message that lists the Attachments the Session has. The path goes through the before-tool-call path guard (`../`, `.git`) and `ChangeSet._target` (`.crew/…`, an existing `AGENTS.md`, folders). It also refuses the Workshop Profile.
- **Staging.** `ChangeSet.propose_copy` copies the bytes into staging with `shutil.copyfile`, and approve writes them byte for byte through the existing `apply()`. The origin is kept in a sidecar, `.crew/staging/origins.json` (`{rel: {name, kind}}`), so the `changeset.json` manifest keeps its shape. A later `propose_change` or delete of the same path drops the origin. `summary()` adds `from_attachment: <name>` to the row. A copied PDF or image never gets a text diff, even when its bytes happen to be ASCII; the demo's PDF did get one at first, and a test now covers it. A copied text Attachment keeps its diff.
- **Card.** `ChangeSetCard` shows "from your Attachment" in place of the +/− counts (or "binary"), in muted 12 px sans-serif as in the mockup's "Message box states + pending Change Set" artboard. The full name is in its tooltip. When the row is expanded it says "A copy of your Attachment <name>." CSS is one line in the ticket 22 Change Set rules.
- **Tests** (`tests/test_attachments.py`, ticket 28 section): staging plus approve writes the PDF byte for byte; reject writes nothing and clears staging; unknown names and guarded paths are refused; a Specialist can copy an Attachment from an earlier message (an image over an existing file, so the action is "change"); new content proposed over a copy drops the origin; an ASCII-only PDF still has no diff. Demo test: the Tile Counter Session now has a pending Change Set with a copied datasheet. 128 passed. Frontend build and lint pass (the 3 existing react(refs) warnings in Session.tsx remain).
- **Demo.** The Tile Counter scene gets a second message: "Keep the datasheet in the Project". The Lead copies `A3144-datasheet.pdf` to `docs/datasheets/A3144.pdf` and links it from the README. QA passes and the Change Set is left pending.
- **Screenshots** are in `/tmp/claude-1000/s/210282551050/scratchpad/shots/t28/`: `before-*` and `after-*` of `tile` (wide), `tile-open` (PDF row expanded) and `tile-narrow` (420 px), each in light and dark. "Before" is the old frontend against the new demo data: the row reads "binary". "After" reads "from your Attachment", right-aligned like the counts, and stays inside the row at 420 px. This matches the mockup row `docs/datasheets/ATtiny85.pdf … from your Attachment`. Script: `/tmp/claude-1000/s/210282551050/scratchpad/t28tool/shoot28.mjs`.
