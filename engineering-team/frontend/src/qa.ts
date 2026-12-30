// QA's verdict, as the server writes it (session.py: qa_verdict and its _VERDICT_RE).

export type QaVerdict = "pass" | "fail" | "unclear";

// The line the server appends to a Lead reply after QA ran: "QA: pass (full report under QA in the Crew panel)".
const REPLY_LINE = /\n*QA: (pass|fail|see report) \(full report under QA in the Crew panel\)\s*$/;

/** A Lead reply split into its text and the QA verdict line at its end, if it has one. */
export function splitVerdict(text: string): { body: string; verdict: QaVerdict | null } {
  const m = REPLY_LINE.exec(text);
  if (!m) return { body: text, verdict: null };
  return { body: text.slice(0, m.index), verdict: m[1] === "see report" ? "unclear" : (m[1] as QaVerdict) };
}

/** The verdict in QA's full report ("QA: pass" / "QA - **fail**"), as the server reads it. */
export function reportVerdict(report: string): QaVerdict {
  const m = /\bQA\s*[:-]\s*\**\s*(pass|fail)/i.exec(report);
  return m ? (m[1].toLowerCase() as QaVerdict) : "unclear";
}
