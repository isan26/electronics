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

**Status:** resolved

- [x] `crewai[file-processing]` and pypdf are dependencies.
- [x] The current message's PDFs and images are passed as files on the Lead's kickoff. A test asserts on what the stub LLM or a fake receives.
- [x] Earlier PDFs and images are not attached again to the Lead automatically. They stay listed by name.
- [x] Pasting an image into the box creates an Attachment.
- [x] Image thumbnails show in chips. Images open full size and PDFs in a new tab.
- [x] The no-extra fallback is tested: pypdf text for PDFs and a name-plus-note for images. The UI shows the fallback banner.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Decisions**

- **Dependencies.** `crewai[tools,anthropic,file-processing]` in `pyproject.toml` (adds `crewai-files`,
  pillow, python-magic, av, tinytag, aiocache, aiofiles; `uv.lock` updated); pypdf was already a direct
  dependency.
- **Native files** (`attachments.py`): `native_files_available()` tries `import crewai_files` at run
  time (each turn and on the status endpoint). `input_files(store, records)` turns the current
  message's PDFs and images into `PDFFile`/`ImageFile` built from `FileBytes` (no cwd/path checks),
  keyed by Attachment name (a repeated name gets " (2)"). `run_lead` passes them as
  `lead.kickoff(prompt, input_files=...)`; crewai puts them on the user message and the Anthropic
  provider turns them into `document`/`image` blocks. Text Attachments stay fenced in the prompt.
- **Earlier PDFs and images** are not attached again: the prompt lists them "from an earlier message"
  with "not attached again: listed by name only". Re-attaching for an Assignment is ticket 27.
- **Fallback.** Without `crewai_files`, no `input_files` are passed at all (crewai would otherwise
  hand the raw `files` key to the provider). `prompt_block(..., native=False)` includes every PDF as
  text extracted with pypdf (same fence, per-file cap and total budget as text files, a note that
  tables and drawings may be lost, and a note for a PDF with no text), and lists images with
  "the Crew can't see them, because file processing isn't available". `GET /api/attachments/status`
  returns `{available, message}` like the CAD/KiCad status; the UI shows it as a third `ToolBanner`
  ("The Crew can't see PDFs or images.") linking to the README's new `#native-files` note.
- **Paste.** `MessageBox` takes `onPaste(files)`: a paste with files is taken as Attachments (through
  the same `attach()` checks); text pastes as usual. Clipboard images (always "image.png") are renamed
  `pasted-YYYY-MM-DD-HHMMSS.png` (`pastedName` in `attachments.ts`).
- **Thumbnails and opening.** A pending image chip shows a 24 px thumbnail (from the served
  Attachment, once uploaded; the spinner shows before). A sent image's thumbnail opens a full-size
  viewer dialog (scaled down only to fit the window; name, "Open in new tab", close; Escape or a click
  outside closes); Ctrl/Cmd/middle-click still opens a new tab. PDFs keep opening in a new tab.
- **Welcome.** "Attach sketches, photos or datasheets and the Crew will use them." on both empty
  Sessions (new Project: "Describe the device. …", as in the mockup).
- **Demo server.** `--no-file-processing` starts it as if the extra were missing (banner shows); the
  Tile Counter reply no longer says the Crew can't see the files. CSS: "Ticket 26" section at the end
  of `index.css`.

**Tests.** `tests/test_native_files.py` (4, Web API seam, stub LLM): the current message's PDF and
image reach the Lead's kickoff as files (asserted on the `files` the stub received: names, content
types, bytes) while the `.ino` goes in the prompt; earlier ones are not attached again but stay listed;
the fallback (`sys.modules["crewai_files"] = None`): no files, pypdf text of a real one-page PDF in the
prompt and the image note; the status endpoint both ways. The vision stub is `StubLLM` with
`provider="anthropic"` and `supports_multimodal() -> True`. The ticket-25 prompt test lost its
"can't see" assertion (now the fallback's). `uv run pytest`: 125 passed. `npm run build` ok;
`npm run lint` 0 errors, 7 warnings (the existing ones).

**Screenshots** in `/tmp/claude-1000/s/210282551050/scratchpad/shots/t26/`, `-light` and `-dark` each:
`before-*`/`after-*` for `tile` (sent chips), `box` (pending chips), `empty` (new-Project welcome);
`after-image-viewer` and `after-fallback` (banner, demo server with `--no-file-processing`).
Review against the mockups ("Message box states", "Empty Session"): the welcome text now matches the
mockup's line exactly; pending chips keep the mockup's 32 px grey chip with the red PDF tile, and
image chips show a thumbnail in the 24 px tile where the mockup has an image icon (the ticket asks for
thumbnails); the fallback banner uses the existing slim warn strip. The mockups have no full-size
viewer; it uses the dialog backdrop with a pill caption in the surface colour, readable in both modes.

**Manual check** (headless Chrome, demo servers on 8776 and 8777 with `--no-file-processing`; script
`/tmp/claude-1000/s/210282551050/scratchpad/t26tool/check26.mjs`), 10 checks, all pass: PDF opens in a
new tab; clicking the image thumbnail shows it at full size (160 px natural vs 54 px thumb) and Escape
closes it; the pending image chip's thumbnail loads; pasting a clipboard image adds a
`pasted-….png` chip, leaves the text empty and the hint reads "4 of 10 files"; the welcome line; no
banner with the extra; the banner without it. Ticket 25's `check25.mjs` (18 checks) still passes.
