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

**Status:** ready-for-agent

- [ ] A per-Session upload endpoint takes a multipart file and returns an Attachment record (id, name, media type, size, kind text|pdf|image). It validates by extension and content sniffing, and refuses files over 20 MB.
- [ ] A read endpoint serves an Attachment by id with a safe content type (inline for images and PDFs, text otherwise), limited to that Session's Attachments.
- [ ] A repository-wide git-ignore rule covers `.crew/attachments/`.
- [ ] The run input refers to Attachment ids through AG-UI forwarded properties, and the message content stays a plain string.
- [ ] The server refuses unknown ids, ids from another Session and more than 10 per message.
- [ ] The saved user message carries its Attachment records, and History notes their names.
- [ ] The Lead's prompt lists every Session Attachment, with text ones fenced and capped. This is checked through what the stub LLM received.
- [ ] UI: the attach button, drag-and-drop overlay, pending chips with spinner and remove, the send rule (text or at least one Attachment, uploads done), client-side refusal messages and chips on sent messages. Clicking a text chip shows the text rendered.
- [ ] Offline API tests cover upload accept/refuse, the size and count limits, storage location and git-ignore, serving and Session isolation, saved records and the Lead prompt.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
