# Spec: Professional UI polish and Attachments

**Status:** ready-for-agent

**Mockups:** https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (design canvas, five artboards: Session light, Session dark, Project picker, Message box states + pending Change Set, Empty Session while a file is dragged over). The mockups show the intended look. Where they and this spec disagree, the spec wins.

## Problem Statement

The Engineering Team UI works, but it looks like a prototype:
- Everything is set at Pico's large default size, and the header buttons are tall and sit against the top of the page.
- The message box is a fixed three-row textarea with a separate "Send" button floating beside it. It sits at the top of an empty page, and an empty Session shows nothing else.
- The theme control is a wide dropdown labelled "Theme". Icons are unicode arrows and ticks.
- The project picker's cards vary in height, and "Create new project" is a solid blue block.

The user also can't give the Crew more context than typed text. Datasheets, photos of a breadboard, hand sketches, screenshots and existing code all have to be described in words. CrewAI can attach files natively for Claude, but the app passes plain text only.

## Solution

**A simple, professional look.**
- The UI keeps Pico CSS with no new framework, but is tightened into an app shell:
  - a slightly smaller base size and consistent spacing;
  - one compact top bar on every page, with a breadcrumb and icon buttons;
  - slim, dismissible banners;
  - a small icon library.
- The message box becomes one rounded box pinned to the bottom of the chat. It grows with the text and has an attach button, a round send/stop button and a hint line.
- Lead replies become unboxed text blocks, and the Question and Change Set cards share one card style.
- An empty Session greets the user with example prompts.
- The picker gets equal-height cards and a dashed "New project" card.
- The theme control is one icon button.
- The Crew panel gets role icons and coloured status dots.

**Attachments.** The user can attach files to a message with the attach button, by dragging them onto the chat, or by pasting an image.
- **Which files:** text and code files go to the Crew as text. PDFs and images are attached natively, so Claude sees them.
- **Who gets them:** the Lead receives the message's Attachments, and names the ones each Specialist needs for its Assignment.
- **Where they're stored:** in the Project's Crew folder, outside git, as Session context. They join the Project only if a Change Set adds them.
- **In the chat:** sent messages show their Attachments as chips or thumbnails that open the file.

## User Stories

### App shell and look

1. As a user, I want one compact top bar on every page, so that the app feels like a single tool.
2. As a user, I want the top bar to show where I am as a breadcrumb ("Engineering Team › Domino Stand"), so that I always know which Project I'm in.
3. As a user, I want the breadcrumb's first part to take me back to the picker, so that I don't need a separate back button.
4. As a user, I want New Session, Past Sessions, Workshop Profile and theme as small icon buttons with tooltips and accessible labels, so that the header stays uncluttered.
5. As a user, I want the current Session's date shown next to the Project name, so that I know which Session I'm reading.
6. As a user, I want a slightly smaller, consistent type size and spacing, so that the UI looks less oversized.
7. As a user, I want proper icons instead of unicode arrows and ticks, so that the UI looks finished.
8. As a user, I want FreeCAD/KiCad warnings as slim strips with a short message, a setup link and a dismiss button, so that they inform without taking over the page.
9. As a user, I want a dismissed warning to stay dismissed until the tool's status changes or I reload, so that it doesn't nag me.
10. As a user, I want a theme button that cycles auto → light → dark, with a tooltip naming the current mode, so that switching is one click.
11. As a user, I want the light and dark look to be equally polished, so that either theme is comfortable.
12. As a keyboard user, I want every control reachable with Tab and with a visible focus ring, so that the UI is accessible.
13. As a user on a narrow window, I want the top bar and layout to adapt without overlapping, so that the app stays usable.

### Message box

14. As a user, I want the message box pinned to the bottom of the chat column, so that it's always where I expect it.
15. As a user, I want the text area to start at one line and grow with my text up to about ten lines, then scroll, so that long messages fit without a resize handle.
16. As a user, I want the attach and send buttons inside the box's bottom row, so that the box reads as one control.
17. As a user, I want a round icon send button that is disabled while there is neither text nor an Attachment, so that I can't send an empty message.
18. As a user, I want the send button to become a stop button while the Crew works, so that Stop is where my eyes already are.
19. As a user, I want a faint hint, "Enter to send · Shift+Enter for a new line", so that the shortcuts are discoverable.
20. As a user, I want the box to show a focus ring while I type, so that I can see it's active.
21. As a user, I want the box to show a lock and "Approve or reject the Change Set above to continue" while a Change Set is open, so that I understand why I can't type.
22. As a user, I want the placeholder to suit the context ("Describe the device you want to build" for a new Project, "Message the Lead" otherwise), so that I know what to write.

### Chat, cards and empty state

23. As a user, I want my messages as subtle right-aligned bubbles, so that I can tell them apart from the Crew's.
24. As a user, I want Lead replies as full-width, unboxed text with a small "Lead" label, icon and time, so that long markdown is easy to read.
25. As a user, I want the QA verdict shown as a small badge under the reply, so that it's visible but compact.
26. As a user, I want Question cards and Change Set cards in one consistent card style (icon and title header, body, footer with buttons on the right), so that the chat looks coherent.
27. As a user, I want the Change Set card to show:
    - its state: waiting for you, applied or rejected;
    - verification and QA as badges;
    - files as A/M rows with +/− counts, whose diff opens on click;
    - previews linked from their row;
    - a reason field with Reject and Approve in the footer.
    So that I can review it quickly.
28. As a user, I want a file the Crew copied from one of my Attachments marked "from your Attachment" in the Change Set, so that I know where it came from.
29. As a user, I want an empty Session to show a short welcome ("What do you want to build?" for a new Project, or a Project-specific greeting) with two or three example prompts, so that I know how to start.
30. As a user, I want clicking an example prompt to put it in the message box, not send it, so that I can edit it first.

### Project picker

31. As a user, I want the picker under the same top bar, with a "Projects" heading and a short line of explanation, so that it matches the Session view.
32. As a user, I want Project cards of equal height showing the title, description, folder name and last Session date, so that the grid looks tidy.
33. As a user, I want "New project" as a dashed outline card with a + icon, so that it stands out without shouting.
34. As a user, I want simple Previous/Next pagination with "Page N of M", so that many Projects stay manageable.

### Crew panel

35. As a user, I want each Crew member in the panel to have a small role icon, so that I can scan the panel quickly.
36. As a user, I want a coloured status dot (grey idle, pulsing blue working, amber waiting on a Question, green done, red error or stopped) instead of uppercase text, so that status is visible at a glance.
37. As a user, I want the current Assignment expanded and finished ones folded, so that the panel shows what matters now.
38. As a user who prefers reduced motion, I want the working dot not to pulse, so that the UI respects my setting.

### Attachments: adding them

39. As a user, I want to attach files with the 📎 button, so that I can pick them from my computer.
40. As a user, I want to drag files onto the chat and see a "Drop to attach" overlay, so that attaching feels direct.
41. As a user, I want to paste an image from the clipboard into the message box, so that screenshots are quick to share.
42. As a user, I want each pending Attachment shown as a chip above my text, with an icon or thumbnail, its name and size, and a remove button, so that I can check what I'm sending.
43. As a user, I want to send a message that has only Attachments and no text, so that "here's the datasheet" isn't required.
44. As a user, I want text and code files (.md, .txt, .csv, .ino, .c, .h, .cpp, .py, .json, .yaml, KiCad and netlist text), PDFs and images (PNG, JPEG, WebP, GIF) accepted, so that I can share the context I actually have.
45. As a user, I want other file types refused with a clear message naming the file, so that I know why it wasn't attached.
46. As a user, I want files over 20 MB, or more than 10 files in one message, refused with a clear message, so that the limits are obvious.
47. As a user, I want to see upload progress or a spinner on a chip while it uploads, and send disabled until uploads finish, so that I don't send half a message.

### Attachments: what the Crew does with them

48. As a user, I want the Lead to receive every Attachment of my message, so that it has the full context.
49. As a user, I want PDFs and images given to Claude natively, so that it can read datasheet tables and see my photos and sketches.
50. As a user, I want text and code Attachments included as text, so that the Crew can quote and edit them.
51. As a user, I want the Lead to name which Attachments a Specialist needs for its Assignment, with only those attached, so that each Specialist gets the relevant context.
52. As a user, I want the Crew panel to show which Attachments an Assignment received, so that I can see what each Specialist was given.
53. As a user, I want Attachments from earlier messages in the Session to stay available by name, so that I can say "use the datasheet I sent earlier".
54. As a user, I want the Crew to be able to propose copying an Attachment into the Project, for example a datasheet into docs/datasheets/, through a normal Change Set, so that nothing enters the Project without my approval.
55. As a user, I want Attachments stored with the Session in the Project's Crew folder and ignored by git, so that big files stay out of the repository unless I choose to keep them.

### Attachments: in the conversation

56. As a user, I want my sent messages to show their Attachments as chips, with small thumbnails for images, so that the conversation records what I shared.
57. As a user, I want clicking an Attachment to open it: images full size, PDFs in a new tab, text rendered, so that I can check it again.
58. As a user reopening a Session, or reading a past read-only one, I want its Attachments still shown and openable, so that History stays complete.
59. As a user starting a new Project, I want Attachments in that first Session kept with it and moved into the new Project when I approve the scaffold, so that the sketch I started with isn't lost.
60. As a user, I want Attachments of a rejected or abandoned new-Project draft dropped with the draft, so that nothing is left behind.

## Implementation Decisions

### Look and frontend

- **Styling.** Pico CSS stays the base. A small set of CSS custom properties defines the light and dark palettes (ground, surface, border, text, muted, accent, and ok/warn/error), plus a type scale with a base of about 15 px and the Inter font.
  - The font is installed as a frontend dependency, not loaded from a CDN, so the app works offline.
  - The mockup palette is the reference.
- **Icons.** `lucide-react` replaces the unicode icons.
- **Components.** The frontend gets these shared components:
  - an app top bar with breadcrumb and icon buttons;
  - a dismissible banner;
  - the message box: auto-growing textarea, Attachment chips, attach button, send/stop button, hint, locked state, drag-and-drop overlay and paste handling;
  - a card frame shared by the Question and Change Set cards;
  - an Attachment chip used in both the message box and sent messages;
  - the theme toggle, which keeps the existing stored mode and no-flash behaviour.
- **Unchanged behaviour.** Discard-on-send, locking while a Change Set is open, Stop, Questions and the Crew panel behaviour all stay as they are. This is a visual change.
- **Empty Session.** The example prompts are static strings that fill the message box. They differ for a new-Project Session and an existing Project.
- **Picker cards** use the catalog's existing title, description, folder and last-Session data.

### Attachments: API and storage

- **Glossary.** Attachment is defined in the glossary.
- **Upload.** An upload endpoint per Session accepts a multipart file and returns its Attachment record: id, name, media type, size and kind (text, pdf or image). It validates the type by extension and content sniffing, and enforces 20 MB per file. The 10-per-message limit is enforced when the message is sent.
  - The file is stored under the Project's `.crew/attachments/<session id>/`. A new-Project draft Session stores it in the draft's temporary area, which moves into the Project's folder when the scaffold is adopted and is deleted with the draft.
- **Serving.** A read endpoint serves an Attachment by id with a safe content type: inline for images and PDFs, as text otherwise. It is restricted to the Session's Attachments.
- **Git.** Attachments are git-ignored by a repository-wide rule for `.crew/attachments/`.
- **Sending.** A message refers to its Attachments by id, through AG-UI's forwarded properties on the run input, so the message content stays a plain string. The server checks that every id belongs to the Session.
  - The user message is saved in the Session with its Attachment records, and History notes the Attachment names.

### Attachments: passing them to the Crew

- **Native files.** The `crewai[file-processing]` extra is added. PDFs and images are passed natively through CrewAI's `input_files` on the Lead's kickoff, and on a Specialist's kickoff for the Attachments its Assignment names.
- **Text files.** Text and code Attachments are put into the prompt as fenced text, with a size cap and a truncation note.
- **The Lead's context.** The Lead's prompt lists every Attachment available in the Session, by name and kind. The current message's Attachments are attached. Earlier ones are attached again only when the Lead names them for an Assignment.
- **The delegate tool** gains an optional list of Attachment names. Unknown names are reported back to the Lead.
- **Assignment events** carry the names of the Attachments the Assignment received, and the Crew panel shows them.
- **Copying into the Project.** A tool for the Lead and Specialists proposes copying an Attachment into the Project at a given path. The copy is staged in the Change Set like any other file, binary included, and the Change Set records that it came from an Attachment. The path guard still applies.
- **Fallback.** If the file-processing extra is unavailable at runtime, PDFs fall back to text extracted with pypdf, and images are listed by name with a note that the Crew can't see them. The UI shows that as a banner.

## Testing Decisions

- **Seam.** Tests use the existing Web API seam: the FastAPI TestClient with the stub LLM and fake CAD/KiCad/firmware. They assert on HTTP responses, AG-UI events, saved Session contents and files on disk. They do not test internals.
- **Attachment tests:**
  - upload accepts allowed types and refuses others, files that are too large and too many per message;
  - storage location, git-ignore and the serving endpoint, including Session isolation;
  - a message with Attachment ids is saved with its records, and unknown or foreign ids are refused;
  - the Lead's prompt lists Attachments and includes text Attachments, checked through what the stub LLM received;
  - PDFs and images are passed as files to the Lead's kickoff (assert on what the stub LLM or a fake receives);
  - a delegated Assignment gets only the named Attachments;
  - the copy-into-Project tool stages a binary file that applies on approve;
  - a draft Session's Attachments move on scaffold adoption, are kept across a rejected scaffold and are dropped when the draft ends;
  - the no-extra fallback.
- **Prior art:** the existing tests for Session chat, Change Sets, new Projects, Assignments, Questions and the Workshop Profile.
- **Frontend.** The build must pass. Each UI ticket's subagent takes before/after screenshots with headless Chrome of:
  - the picker;
  - an empty Session;
  - a Session with a reply, Question card and Change Set;
  - the message box with Attachments.
  Each is taken in light and dark mode, against a server started with the stub LLM so no API key is needed. The screenshots are reviewed against the mockups before the ticket is closed.
  - A small reusable "demo server" script starts the app with the stub LLM and scripted replies for these screenshots.

## Out of Scope

- Changing behaviour of Change Sets, Questions, Stop, the Crew panel or the Workshop Profile beyond their look.
- Editing Attachments, or Attachments from URLs. The Research Specialist already fetches URLs.
- Audio, video, spreadsheets (.xlsx), CAD binaries (.step, .stl, .FCStd) and archives as Attachments.
- Previewing text Attachments with syntax highlighting.
- A new CSS framework or component library beyond Pico and lucide-react.
- Mobile-specific layouts beyond the existing narrow-window behaviour.

## Further Notes

- Glossary term added: Attachment.
- The mockup canvas is the visual reference for every UI ticket. Its scenes use the domino-stand case: a scaffold applied, then Mechanical waiting on the bed-size Question.
