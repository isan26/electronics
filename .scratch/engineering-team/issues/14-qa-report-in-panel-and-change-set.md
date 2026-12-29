# 14: QA report moves to the panel and the Change Set card

**What to build:** QA's full report no longer gets appended to the Lead's reply, where it buried everything else. The reply keeps a one-line verdict such as "QA: pass (1 fix proposed)". The full report appears under QA in the Crew panel, as QA's Assignment, and in the Change Set card next to the verification results, so I review them together before approving. Reopening the Session still shows it.

See the spec: `.scratch/engineering-team/spec-crew-panel-questions.md`, stories 15–18.

**Blocked by:** 12 (Crew panel with live Assignments). Saving the report also uses ticket 13's per-reply storage when it is present.

**Status:** resolved

- [x] The Lead's saved and streamed reply contains only a one-line QA verdict, not the full report.
- [x] The full QA report is a QA Assignment in the panel and is included in the Change Set approval data. The Change Set card shows it beside verification.
- [x] The QA report is saved in the Session and shown after reload.
- [x] QA still sees what it saw before: the Change Set, the verification results and Memory updates. Fixes QA proposes still land in the Change Set.
- [x] Offline API tests cover the split: a short reply, the report in the approval data, and the report persisted.
- [x] The frontend builds and all tests pass. A manual browser checklist is recorded in this ticket's comments.

## Comments

**Done (agent).** QA's report is written to `.crew/staging/qa_report.md` (beside `verification.json`, never applied, cleared with the Change Set). The reply gets `qa_verdict(report)`; the approval interrupt metadata and `pending_approval` carry `qa_report`; the Change Set card shows it as a collapsible "QA report" (Markdown) under verification. QA's Assignment answer (already saved in the reply's `crew` entry since ticket 13) is the full report. Tests: `tests/test_qa_report.py` (73 pass); frontend builds.

Decisions:
- Verdict line is `QA: pass|fail (full report under QA in the Crew panel)`, parsed with a regex tolerant of case/bold; `QA: see report` if QA didn't start with a verdict. The fix count is omitted: QA's prose doesn't reliably expose it, and Change Set entries can't be attributed to QA.
- QA's input is unchanged (same `qa_task` with the Change Set and verification). Memory updates are still proposed after the reply, as before.
- The History markdown file keeps only the short reply; the full report lives in the Session JSON (QA Assignment) and in staging while pending.

Manual browser checklist:
1. Ask for a change that stages a file: the reply ends with one line `QA: pass/fail (…)`, not the report.
2. Crew panel: QA Assignment shows the full report as its answer.
3. Change Set card: "QA report" section under Verification, rendered as markdown.
4. Reload the page / restart the server: the card still shows the QA report; the panel for that reply still shows QA's answer.
5. Approve or reject: the next Change Set doesn't show a stale report.
