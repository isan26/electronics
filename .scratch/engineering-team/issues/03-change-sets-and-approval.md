# 03: Change Sets and approval

**What to build:** When the Crew wants to change files, it can only call `propose_change`, which adds an entry to a **Change Set** in the Project's staging area; nothing in the Project changes. At the end of the run, the Flow pauses with `@human_feedback` and sends an AG-UI interrupt. The chat shows a Change Set card with text diffs and Approve / Reject buttons, and a reason field for rejecting. Approving copies the whole Change Set into the Project and clears staging. Rejecting changes nothing, clears staging, and passes my reason to the next turn. After applying, the UI shows which Project files are uncommitted in git. The app never commits. This follows ADR 0001.

**Blocked by:** 02 (Chatting with the Lead about a Project)

**Status:** resolved

- [x] `propose_change` stages new, changed and deleted files without touching the Project
- [x] A run that produces changes ends with an approval interrupt; a run without changes doesn't pause
- [x] The Change Set card shows a diff per text file
- [x] Approve applies every file or none, then clears staging
- [x] Reject leaves the Project unchanged, clears staging, and passes the reason into the next turn
- [x] After applying, a read-only git status lists the uncommitted files, and no commit is ever made
- [x] API tests cover approve, reject with a reason, and an empty Change Set

## Comments

Implemented in `engineering_team/changeset.py` (staging in `.crew/staging/`, unified diffs, all-or-nothing apply with rollback, read-only `git status`), a `propose_change` tool for the Lead, and approval in `app.py`: a turn that leaves a non-empty Change Set ends with an AG-UI interrupt (`metadata.changes`); the client resumes with `payload {decision, reason}`. Unknown/answered interrupt ids get 409; a new message while a Change Set is open discards it. Rejection reasons go into the next turn's prompt. `GET /api/sessions/{id}/git-status` added. Default chosen: the pause is driven by the app at the end of the conversational turn rather than a `@human_feedback` method, since `stream_turn` conversational flows don't compose cleanly with `HumanFeedbackPending`; the AG-UI contract is the same, so it can be swapped later. Tests: `tests/test_change_sets.py`.
