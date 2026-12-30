# 25: Attach files to a message (text reaches the Lead)

**What to build:** I can attach files to a message and the Lead gets them:
- **Adding files.** With the 📎 button, or by dragging files onto the chat, which shows a "Drop to attach" overlay.
- **Pending chips.** Each file shows as a chip above my text with an icon, its name and size, and a remove button. A spinner shows while it uploads, and Send stays disabled until every upload finishes.
- **Files only.** I can send a message that has Attachments and no text.
- **Accepted types.** Text and code (.md, .txt, .csv, .ino, .c, .h, .cpp, .py, .json, .yaml, KiCad and netlist text), PDFs and images (PNG, JPEG, WebP, GIF).
- **Refusals.** Other types, files over 20 MB and more than 10 files in one message are refused with a clear message naming the file.
- **Storage.** Attachments are stored with the Session under the Project's `.crew/attachments/<session id>/` and are git-ignored.
- **What the Lead sees.**
  - The Lead's prompt lists every Attachment in the Session by name and kind, so earlier ones can be referred to by name.
  - Text and code Attachments are included as fenced text, with a size cap and a truncation note.
  - Until ticket 26, PDFs and images are only listed by name, with a note that the Crew can't see them yet.
- **In the conversation.**
  - My sent messages show their Attachments as chips that open the file.
  - Reopened and read-only past Sessions still show them.
  - History notes the Attachment names.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 39, 40, 42–47, 50, 53, 55, 56, 57 (text files) and 58, and "Attachments: API and storage" in Implementation Decisions.

**Blocked by:** 21 (Message box).

**Status:** resolved

- [x] A per-Session upload endpoint takes a multipart file and returns an Attachment record (id, name, media type, size, kind text|pdf|image). It validates by extension and content sniffing, and refuses files over 20 MB.
- [x] A read endpoint serves an Attachment by id with a safe content type (inline for images and PDFs, text otherwise), limited to that Session's Attachments.
- [x] A repository-wide git-ignore rule covers `.crew/attachments/`.
- [x] The run input refers to Attachment ids through AG-UI forwarded properties, and the message content stays a plain string.
- [x] The server refuses unknown ids, ids from another Session and more than 10 per message.
- [x] The saved user message carries its Attachment records, and History notes their names.
- [x] The Lead's prompt lists every Session Attachment, with text ones fenced and capped. This is checked through what the stub LLM received.
- [x] UI: the attach button, drag-and-drop overlay, pending chips with spinner and remove, the send rule (text or at least one Attachment, uploads done), client-side refusal messages and chips on sent messages. Clicking a text chip shows the text rendered.
- [x] Offline API tests cover upload accept/refuse, the size and count limits, storage location and git-ignore, serving and Session isolation, saved records and the Lead prompt.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Decisions**

- **Server module** `src/engineering_team/attachments.py`: `AttachmentStore(dir)` (`add`, `get`, `path`,
  `resolve(ids)`, `text`), `classify(name, data)`, `read_limited`, `sent_attachments(messages)` and
  `prompt_block(store, earlier, current)`. A record is `{id, name, media_type, size, kind}` (kind
  `text|pdf|image`, id 32 hex). On disk: `.crew/attachments/<session id>/<id>.json` (record) and
  `<id>/<name>` (file). An upload belongs to the Session; it becomes part of the conversation when a
  message refers to it, so "every Attachment in the Session" = those carried by saved user messages
  plus the current message's (a removed chip never reaches the Lead).
- **Validation.** Extension allow-list, then content sniffing: magic bytes for PDF/PNG/JPEG/GIF/WebP,
  and text must be UTF-8 with no NUL byte. Refused → 415, over 20 MB → 413 (read in 1 MB chunks and
  stopped at the limit); each message names the file. Uploads to a read-only Session → 409.
- **Serving** `GET /api/sessions/{id}/attachments/{aid}`: images and PDFs inline with their checked
  type; text as `text/plain; charset=utf-8` with `Content-Security-Policy: default-src 'none'; sandbox`
  (not on PDFs: a sandbox blocks Chrome's PDF viewer); `nosniff` on all. Only that Session's store is
  looked in, so other Sessions' ids are 404.
- **Sending.** `forwardedProps.attachments` (list of ids) on the AG-UI run input; checked before the
  Session lock: not a list of strings, more than 10, or an id not in this Session's store → 422 and
  nothing is saved. Empty text is allowed with ≥ 1 Attachment; the Flow then gets the placeholder
  "(The user sent Attachments without a message.)" while the saved content stays `""`.
- **Saved and History.** `SessionRecord.append(..., attachments=)` stores the records on the user
  message (also for stopped and errored replies) and writes `Attachments: a, b` to History; a
  files-only first message is titled by the names. `DraftRecord.append` and `_adopt`'s replay carry
  them too.
- **Lead prompt** (`session.py`, `run_lead`, right after `prompt = self.state.current_user_message`):
  a "## Attachments in this Session" block lists every Attachment (name, kind, size, this/earlier
  message); text ones are fenced (fence longer than any backtick run in the text, language from the
  extension), each capped at 30 000 characters and 100 000 in all, with a truncation note; PDFs and
  images get "the Crew can't see their contents yet". `history_line` appends `[Attachments: …]` to
  earlier user messages. The current message's records reach the Flow through a shared
  `turn_attachments` list (like `notes`), set by `_turn` before `stream_turn`.
- **Git and guard.** Root `.gitignore`: `**/.crew/attachments/` (a pattern with a slash in the middle
  would only match at the repository root). `ChangeSet._target` refuses `.crew/attachments/…`.
  `python-multipart` is now a declared dependency (FastAPI's `UploadFile` needs it).
- **New-Project draft.** Uploads go to a temp folder (`engineering-team-attach-*`) per draft
  Session; moving it on adoption and deleting it with the draft is ticket 29. Until then, after
  adoption the records survive but the read endpoint looks in the new Project's folder.
- **Frontend.** `attachments.ts` (record type, client checks mirroring the server, `upload`, URL),
  `AttachmentChip.tsx` (`PendingChip`, `SentChip`, `SentAttachments`, and the text viewer dialog:
  Markdown for `.md`, otherwise `<pre>`); `Messages.tsx`'s `UserMessage` takes `attachments` and
  `attachmentUrl` and draws the chips above the bubble (no bubble for a files-only message).
  `Session.tsx` holds the pending list, refusals and drag state; the hidden file input is behind the
  paperclip; the drop overlay covers the chat column (not while a Change Set is open or read-only);
  Send needs text or ≥ 1 Attachment and no upload in progress; the hint becomes "N of 10 files".
  A typed send (Use suggested defaults) does not take the pending Attachments. CSS is the
  "Ticket 25" section at the end of `index.css`.
- **Not done here:** pasting images (story 41, not in this ticket); the welcome's "Attach sketches,
  photos or datasheets…" line is left for ticket 26, since until then the Crew can't see them.
- **Demo server:** a Tile Counter scene, a message with `tray-sketch.png`, `A3144-datasheet.pdf`
  and `tile-counter.ino` plus the Lead's reply (`test_demo_server.py` covers it).

**Tests.** `tests/test_attachments.py` (12, at the Web API seam with the stub LLM): upload and storage
location; accepted kinds; refused types and fakes; 20 MB limit; serving types, Session isolation and
path tricks; the repository-wide git-ignore (`git check-ignore --no-index`); saved records and History;
files-only message; unknown/foreign/malformed ids and the 10 limit; the Lead prompt (listing, fenced
text, cap and truncation, PDF note, earlier Attachments in History lines) checked through what the stub
received; restart and read-only Session; the Change Set guard. `uv run pytest`: 121 passed.
`npm run build` ok; `npm run lint` 0 errors, 7 warnings (all existing).

**Screenshots** in `/tmp/claude-1000/s/210282551050/scratchpad/shots/t25/`, each `-light` and `-dark`:
`before-*` and `after-*` for `picker`, `domino`, `fume`, `empty`, `domino-narrow`; and `after-tile`
(sent chips with image thumbnail), `after-text-viewer`, `after-uploading` (spinners, Send disabled),
`after-box` (three chips, two lines, focus ring, "3 of 10 files"), `after-refused`, `after-sent`,
`after-drop` (overlay on an empty new-Project Session), `after-tile-narrow-light` (420 px).

Review against the mockups ("Message box states", "Empty Session while a file is dragged over",
Session view's user message): pending chips match the mockup's 32 px grey chips with a red "PDF" tile
or grey icon tile, name, muted size and ×, above the text inside the box, with the hint showing
"3 of 10 files"; sent Attachments sit above the user bubble, right-aligned, as 56 px surface cards
(PDF tile, bold name, size) and a 56 px image thumbnail, as in the Session view. The drop overlay is
the mockup's dashed accent border on accent-soft with the upload icon, "Drop to attach" and the
"Images, PDFs and text or code files · up to 20 MB each" line. Differences: the overlay is opaque
(the mockup's 92 % let the welcome text show through and collide with the label); the label sticks
at about a third of the window height because the page scrolls; pending image chips show an icon,
not a thumbnail, as in the mockup. At 420 px the sent chips wrap and the bubble stays readable.

**Manual check** (headless Chrome against the demo server on port 8775; script
`/tmp/claude-1000/s/210282551050/scratchpad/t25tool/check25.mjs`), 18 checks, all pass: sent image
thumbnail loads, PDF opens in a new tab, text chip opens the dialog with the file's text; Send disabled
when empty and while uploads are in flight (uploads delayed 1.5 s, three spinners); enabled with
Attachments and no text; "3 of 10 files"; `setup.exe` refused naming the file; remove takes a chip
away; sent message shows its chips and the box clears; a files-only message has chips and no empty
bubble; reopening the Session still shows them; dragging files shows the overlay and dropping attaches
the file; no overlay while a Change Set is open.

**Code review fixes**

- **Hint.** With Attachments pending the hint shows the count and the keyboard hint: "3 of 10 Attachments ·
  Enter to send · Shift+Enter for a new line" (story 19); `MessageBox`'s `hint` prop became `count`.
- **Whitespace.** The server accepts a whitespace-only message again, as before this branch; only empty text
  with no Attachments gets 422. (The frontend still trims, as it did.)
- **Wording.** One wording for the per-message limit on both sides ("a message can have at most 10
  Attachments"); "the limit for one Attachment" for 20 MB; the attach button is "Add Attachments".
- **Refactor (no behaviour change).** `AttachmentRefused` carries its HTTP status (`TooBig` 413,
  `NotAccepted` 415, else 422) instead of the app matching its message. One `EXTENSIONS` table (kind,
  media type) and `is_text`; a typed `Attachment` record. `AttachmentStore` now also holds the Session's
  messages and `current` (the message being answered), with `earlier()`, `sent()`, `find()`, `pick()` and
  `unknown_note()`, so the Lead's prompt, `copy_attachment`, `run_specialist` and the `AssignmentTracker`
  resolve names one way; it replaces the `attachments`/`turn_attachments` pair passed around.
  `attachment_names`, `message_label` and `store.new_message` replace repeated joins and message dicts
  (`_adopt` replays with `rec.append(**m)`). A test checks that `frontend/src/attachments.ts` accepts the same
  extensions and limits as the server.

