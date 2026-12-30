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

**Status:** ready-for-agent

- [ ] The box is pinned to the bottom of the chat column and the messages scroll above it.
- [ ] Auto-grow works from 1 line to about 10 lines, then the text area scrolls.
- [ ] Send is disabled when empty. It turns into Stop while a run is active, and Stop still works.
- [ ] The locked state shows while a Change Set is open, as before.
- [ ] The placeholders suit the context.
- [ ] The empty-Session welcome and its static example prompts differ for a new-Project Session and an existing Project. Clicking a prompt fills the box and does not send.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
