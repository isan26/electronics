# 21: Message box pinned to the bottom, and the empty-Session welcome

**What to build:** The message box becomes one rounded control at the bottom of the chat column:
- **Growing text area.** It starts at one line, grows with the text up to about ten lines, then scrolls. There is no resize handle.
- **Bottom row.** Inside the box: an attach button (a placeholder until ticket 25), a round icon send button and a faint hint, "Enter to send · Shift+Enter for a new line".
- **Send and Stop.** Send is disabled while the box is empty. It becomes a Stop button while the Crew works.
- **States.** The box shows a focus ring while active. While a Change Set is open it shows a lock and "Approve or reject the Change Set above to continue".
- **Placeholder.** "Describe the device you want to build" in a new-Project Session, "Message the Lead" otherwise.

An empty Session greets me with a short welcome ("What do you want to build?" for a new Project, a Project-specific greeting otherwise) and two or three example prompts. Clicking one puts it in the box without sending it.

Behaviour stays the same: discard-on-send, locking, Stop and Questions.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 14–22 and 29–30.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** 20 (App shell).

**Status:** resolved

- [x] The box is pinned to the bottom of the chat column and the messages scroll above it.
- [x] Auto-grow works from 1 line to about 10 lines, then the text area scrolls.
- [x] Send is disabled when empty. It turns into Stop while a run is active, and Stop still works.
- [x] The locked state shows while a Change Set is open, as before.
- [x] The placeholders suit the context.
- [x] The empty-Session welcome and its static example prompts differ for a new-Project Session and an existing Project. Clicking a prompt fills the box and does not send.
- [x] The frontend builds, lint passes and all tests pass.
- [x] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.

## Comments

**Decisions**

- **Components.** `MessageBox.tsx` (the box: auto-growing textarea, attach placeholder, hint, round send/stop button,
  locked state) and `Welcome.tsx` (empty-Session greeting with the static example prompts). `Session.tsx` keeps all the
  behaviour (discard-on-send, `send()`/`stop()`, locking) and only passes state in. CSS is one section at the end of
  `index.css`, "Ticket 21"; the old `.session form`/`.session textarea` rules are removed.
- **Pinned.** `#root` is a full-height flex column, the Session's main and the conversation column stretch, and the box
  sits in a `position: sticky; bottom: 0` dock with the ground colour behind it. The page still scrolls as before (the
  Crew panel stays sticky at the top), so the messages scroll under the box and the box is at the bottom of the
  window even in an empty Session.
- **Auto-grow** is a layout effect, not `field-sizing` (no Firefox support): height = min(scrollHeight, 10 lines +
  padding), `overflow-y` switches to `auto` past ten lines; `resize: none`. Enter sends unless Shift is held or an IME
  is composing.
- **Send/Stop.** Send is `disabled` when the text is empty or whitespace (and while busy, locked or read-only, as
  before). While a run is active it is the Stop button (dark round, square icon); while stopping it is disabled with
  Pico's busy spinner.
- **Locked.** While a Change Set is open the box is replaced by a dashed strip with a lock: "Approve or reject the Change
  Set above to continue." A read-only Session shows the same strip with "Read-only: another Session is active on this
  Project." (the textarea used to be just disabled there).
- **Attach button** is rendered, disabled, with `aria-label="Attach files"`; `MessageBox` takes `onAttach` (enables it),
  `above` (a slot inside the box above the text, for pending Attachment chips) and `canSend` (computed by the Session),
  so ticket 25 plugs in without reshaping the box.
- **Welcome.** Shown when the loaded Session has no items and is not read-only. New Project: "What do you want to
  build?" with the mockup's three prompts. Existing Project: "What's next for <title>?" with three Project-work prompts
  (review what's missing, check the wiring against the parts list, update the README). Clicking one sets the text,
  focuses the box and puts the cursor at the end; nothing is sent. The subtitle does not mention Attachments yet
  (ticket 25 can add the mockup's "Attach sketches, photos or datasheets…").
- Not taken from the mockup: the busy placeholder "Mechanical is working…" and the hint "Stop discards what this reply
  staged" (not in the spec; the hint stays the same while busy).

**Checks** (headless Chrome against the demo server on port 8771, script written before the implementation and
failing first: `/tmp/claude-1000/s/210282551050/scratchpad/t21tool/check21.mjs`), 31 checks, all pass: box within
40 px of the window bottom when scrolled to the top and to the bottom, and in an empty Session; placeholders per
context; hint and attach button present; send disabled empty and for whitespace, enabled with text; 1 line (27 px)
→ 5 lines (117 px, no scrollbar) → capped at 10 lines (229 px) with `overflow-y: auto`; `resize: none`; focus ring
(3 px accent-soft shadow) while typing; locked strip and no editable textarea in Fume Extractor; Enter clears the box
and shows the message, Send becomes an enabled Stop while the run is active, and Stop posts
`/api/sessions/<id>/stop`; new-Project and Project-specific welcome with three different prompts each; clicking a
prompt fills and focuses the box and makes no `/api/agent` request. `uv run pytest`: 104 passed (includes
`test_stop.py`). `npm run build` ok; `npm run lint` 0 errors, 7 warnings, all existing ones in `Session.tsx` and
`CrewPanel.tsx`.

**Screenshots** in `/tmp/claude-1000/s/210282551050/scratchpad/shots/t21/`, each `-light` and `-dark`: `before-*` and
`after-*` (full page) for `domino` (reply + Question), `fume` (pending Change Set), `empty` (new-Project Session),
`bench` (empty Session of an existing Project), `domino-narrow` (420 px); `after-view-*` for the same scenes scrolled to
the bottom of a 900 px window (full-page captures draw the sticky box at its 900 px position, partway down the page);
`after-typing-*` (three lines, focus ring), `after-busy-*` (Stop), `after-prompt-picked-*`.

Review against the mockups (Message box states, Empty Session artboards): the box matches the mockup's rounded 16 px
surface box with the strong border and shadow, text on top, paperclip, hint and a round 36 px send in the bottom row;
grey disabled send, accent when there is text, dark round Stop with a square, accent border plus soft 3 px ring on
focus, dashed muted strip with a lock when locked. The empty Session matches the mockup's centred accent-soft icon
tile, 22 px bold heading, muted line and pill prompts above the box, in both themes. Before: a three-row resizable
textarea with a separate "Send" button directly under the last message, and nothing in an empty Session. At 420 px the
hint hides and the box spans the column. Differences left to other tickets: boxed Lead replies and cards (22), the
Crew panel text statuses (24), chips and the drop overlay (25).

**After merging `ui-polish-attachments`** (tickets 23 and 24): the only conflict was the two appended CSS sections in
`index.css`, both kept. Build ok, lint 0 errors (same 7 existing warnings), `uv run pytest` 105 passed, the 31 checks
pass again (the picker cards are now `.project-card` buttons, so the scripts select those). `merged-view-*` and
`merged-picker-*` screenshots in the same folder show the box and welcome with the new picker and Crew panel.
