# 22: Chat messages and the shared card style

**What to build:** The conversation looks coherent:
- **My messages** are subtle right-aligned bubbles.
- **Lead replies** are full-width, unboxed markdown with a small "Lead" label, icon and time. The QA verdict is a small badge under the reply.
- **One card frame** is shared by Question cards and Change Set cards: an icon and title header, a body, and a footer with buttons on the right.
- **The Change Set card** shows:
  - its state: waiting for you, applied or rejected;
  - verification and QA as badges;
  - files as A/M rows with +/− counts, whose diff opens on click;
  - previews linked from their row;
  - a reason field with Reject and Approve in the footer.

This is a visual change only. Approve, Reject, Questions and diffs behave as before.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 23–27.
Mockups: https://claude.ai/artifact/9nEPropceLVwkf8KjTmbX1 (the spec wins where they disagree).

**Blocked by:** 20 (App shell).

**Status:** ready-for-agent

- [ ] User bubbles and unboxed Lead replies render both while streaming and when a past Session is reopened.
- [ ] The QA verdict shows as a badge.
- [ ] Question and Change Set cards use one shared card-frame component.
- [ ] Change Set rows show A/M (and delete) with +/− counts. Clicking a row opens its diff, and previews are reachable from their row.
- [ ] The card state reads waiting, applied or rejected. The reason field, Reject and Approve sit in the footer.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
