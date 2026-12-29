# 14: QA report moves to the panel and the Change Set card

**What to build:** QA's full report no longer gets appended to the Lead's reply, where it buried everything else. The reply keeps a one-line verdict such as "QA: pass (1 fix proposed)". The full report appears under QA in the Crew panel, as QA's Assignment, and in the Change Set card next to the verification results, so I review them together before approving. Reopening the Session still shows it.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 15–18.

**Blocked by:** 12 (Crew panel with live Assignments). Saving the report also uses ticket 13's per-reply storage when it is present.

**Status:** ready-for-agent

- [ ] The Lead's saved and streamed reply contains only a one-line QA verdict, not the full report.
- [ ] The full QA report is a QA Assignment in the panel and is included in the Change Set approval data. The Change Set card shows it beside verification.
- [ ] The QA report is saved in the Session and shown after reload.
- [ ] QA still sees what it saw before: the Change Set, the verification results and Memory updates. Fixes QA proposes still land in the Change Set.
- [ ] Offline API tests cover the split: a short reply, the report in the approval data, and the report persisted.
- [ ] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments
