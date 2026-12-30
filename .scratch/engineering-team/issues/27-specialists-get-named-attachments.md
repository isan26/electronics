# 27: Specialists get the Attachments their Assignment names

**What to build:** Each Specialist gets only the context it needs:
- **Naming files.** When the Lead delegates, it can name which Session Attachments the Assignment needs. Only those are attached to the Specialist's kickoff: PDFs and images natively, text inline. Earlier Attachments in the Session can be named too ("the datasheet I sent earlier").
- **Unknown names.** These are reported back to the Lead.
- **In the Crew panel.** Each Assignment shows which Attachments it received.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 48 and 51–53, and "Attachments: passing them to the Crew" (delegate tool, Assignment events).

**Blocked by:** 26 (PDFs and images seen natively).

**Status:** resolved

- [x] The delegate tool takes an optional list of Attachment names. Unknown names are reported back to the Lead, not silently dropped.
- [x] A delegated Assignment's kickoff gets only the named Attachments. A test asserts that an un-named one is absent.
- [x] Assignment events and saved Assignments carry the received Attachment names, and the Crew panel lists them, including in reopened Sessions.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Implemented (t27-specialist-attachments).**
- `delegate_to_specialist` takes an optional `attachments: list[str]`. `run_specialist` resolves the names against every Attachment of the Session (`attachments.pick`/`find`, the same lookup `copy_attachment` now uses: newest wins, exact name first, then case-insensitive). PDFs and images go to the Specialist's kickoff as `input_files`, guarded by `native_files_available()`. Text ones, and PDF text in the Fallback, are fenced into the task by `assignment_block`, which shares its fencing and caps with `prompt_block`.
- Unknown names don't stop the Assignment. The Specialist runs with the names that matched, and the tool result tells the Lead `[Not passed to <role>: no Attachment named '…' in this Session (Attachments: …)]`.
- The Lead's Attachment listing now says it can name any Attachment of the Session, earlier ones included, in the delegate tool's `attachments`.
- `assignment_started` carries `attachments`, the names received. `AssignmentTracker` resolves them with the same lookup, and the names are saved with the Assignment. In the Crew panel, each Assignment card lists them as small kind chips between the task and the tool calls. Older saved Sessions load with `[]`.
- Tests: `tests/test_specialist_attachments.py` (6 tests, Web API seam). They cover: only the named Attachments are attached, and an un-named PDF, image and text file are absent; an Assignment that names none gets none; an earlier Attachment can be named; unknown names are reported to the Lead; events and reopened Sessions carry the names; the Fallback passes PDF text. Added a demo test, `test_demo_has_an_assignment_that_received_named_attachments`.
- Demo: the Tile Counter's first reply now delegates to Firmware, naming `A3144-datasheet.pdf` and `tile-counter.ino`.

**Screenshots** (headless Chrome against the demo server on port 8779, light and dark, 1400 px and 420 px wide): `/tmp/claude-1000/s/210282551050/scratchpad/shots/t27/`. `before-*` was taken with the old frontend and `after-*` with the new one. `*-tile-crew*` is the Tile Counter Session with its first reply's Crew panel open, and `*-panel-*` crops to the panel. The standard scenes (picker, domino, fume, empty, domino-narrow) are byte-identical before and after. Only the Tile Counter Crew panel changed.

**Review against the mockups:** the canvas has no frame for an Assignment's Attachments. The card follows the mockup's Mechanical card: task, then tool calls, then "Answer to the Lead ›". The names sit between the task and the calls as compact chips that reuse ticket 25's kind tiles (the red PDF tile, the file icon). They read well in both modes and wrap in the narrow strip. The names are not links: the panel shows what the Specialist was given, and the files stay openable from the message's chips. In the 420 px full-page shots, the sticky message box overlaps the chat. That is a full-page-capture artifact and appears in the before shots too.
