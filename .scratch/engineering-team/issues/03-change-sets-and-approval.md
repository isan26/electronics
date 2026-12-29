# 03: Change Sets and approval

**What to build:** When the Crew wants to change files, it can only call `propose_change`, which adds an entry to a **Change Set** in the Project's staging area; nothing in the Project changes. At the end of the run, the Flow pauses with `@human_feedback` and sends an AG-UI interrupt. The chat shows a Change Set card with text diffs and Approve / Reject buttons, and a reason field for rejecting. Approving copies the whole Change Set into the Project and clears staging. Rejecting changes nothing, clears staging, and passes my reason to the next turn. After applying, the UI shows which Project files are uncommitted in git. The app never commits. This follows ADR 0001.

**Blocked by:** 02 (Chatting with the Lead about a Project)

**Status:** ready-for-agent

- [ ] `propose_change` stages new, changed and deleted files without touching the Project
- [ ] A run that produces changes ends with an approval interrupt; a run without changes doesn't pause
- [ ] The Change Set card shows a diff per text file
- [ ] Approve applies every file or none, then clears staging
- [ ] Reject leaves the Project unchanged, clears staging, and passes the reason into the next turn
- [ ] After applying, a read-only git status lists the uncommitted files, and no commit is ever made
- [ ] API tests cover approve, reject with a reason, and an empty Change Set
