# 26: PDFs and images seen natively

**What to build:** Claude actually sees my datasheets, photos and sketches:
- **Native files.** PDFs and images in a message go to the Lead natively through CrewAI's `input_files`, using the `crewai[file-processing]` extra.
- **Paste.** I can paste an image from the clipboard into the message box to attach it.
- **Thumbnails and opening.** Image Attachments show as small thumbnails in pending and sent chips. Clicking opens images full size and PDFs in a new tab.
- **Fallback.** If the file-processing extra is unavailable at runtime:
  - PDFs fall back to text extracted with pypdf;
  - images are listed by name with a note that the Crew can't see them;
  - the UI shows a slim banner saying so.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 41, 49 and 57, and "Attachments: passing them to the Crew" (Native files, Fallback).

**Blocked by:** 25 (Attach files to a message).

**Status:** ready-for-agent

- [ ] `crewai[file-processing]` and pypdf are dependencies.
- [ ] The current message's PDFs and images are passed as files on the Lead's kickoff. A test asserts on what the stub LLM or a fake receives.
- [ ] Earlier PDFs and images are not attached again to the Lead automatically. They stay listed by name.
- [ ] Pasting an image into the box creates an Attachment.
- [ ] Image thumbnails show in chips. Images open full size and PDFs in a new tab.
- [ ] The no-extra fallback is tested: pypdf text for PDFs and a name-plus-note for images. The UI shows the fallback banner.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
