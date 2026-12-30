import { useEffect, useState } from "react";
import { Box, Check, ChevronDown, ChevronRight, Image, Layers, Minus, X } from "lucide-react";
import CardFrame, { Badge } from "./CardFrame";
import Markdown from "./Markdown";
import StlViewer from "./StlViewer";
import { reportVerdict } from "./qa";

// `added`/`removed` are the diff's line counts (null for a binary file, which has no text diff).
// `from_attachment` names the user's Attachment when the file is a copy of one.
export type Change = { path: string; action: "add" | "change" | "delete"; diff: string | null;
  added?: number | null; removed?: number | null; from_attachment?: string;
  check?: { ok: boolean; problems: string[] }; preview?: "stl" | "kicad" };
export type GitFile = { status: string; path: string };
export type Verification = { ok: boolean; checks: { name: string; status: "pass" | "fail" | "not_checked"; messages: string[] }[] };
export type ChangeSetItem = { kind: "changes"; id: string; message: string; changes: Change[];
  state: "open" | "applied" | "rejected"; uncommitted?: GitFile[]; verification?: Verification | null; qa_report?: string | null };

const LETTER = { add: "A", change: "M", delete: "D" } as const;
const ACTION = { add: "added", change: "changed", delete: "deleted" } as const;

// A Change Set in the Session: its state, QA and verification badges, one row per file (click to
// open its diff; a preview is opened from its row) and, while it waits, the reason field with
// Reject and Approve in the footer.
export default function ChangeSetCard({ card, sessionId, readOnly, busy, reason, onReason, onDecide, target = "Project" }: {
  card: ChangeSetItem; sessionId?: string; readOnly: boolean; busy: boolean;
  target?: "Project" | "Workshop Profile"; // what approving writes to
  reason: string; onReason: (r: string) => void; onDecide: (d: "approved" | "rejected") => void;
}) {
  const [openRows, setOpenRows] = useState<Set<string>>(new Set());
  // The QA report is unfolded while the Change Set waits for a decision, folded after it (unless toggled).
  const [reportToggled, setReport] = useState<boolean | null>(null);
  const report = reportToggled ?? card.state === "open";
  const toggle = (path: string, open?: boolean) => setOpenRows((s) => {
    const next = new Set(s);
    if (open ?? !next.has(path)) next.add(path); else next.delete(path);
    return next;
  });
  const n = card.changes.length;
  const checks = card.verification?.checks ?? [];
  const verdict = card.qa_report != null ? reportVerdict(card.qa_report) : null;
  const staged = (kind: "staged" | "preview", path: string) =>
    `/api/sessions/${sessionId}/${kind}/${path.split("/").map(encodeURIComponent).join("/")}`;
  const canPreview = card.state === "open" && !!sessionId;
  const state = card.state === "open" ? <Badge tone="warn">Waiting for you</Badge>
    : card.state === "applied" ? <span className="cs-state ok"><Check size={14} aria-hidden="true" />Applied to the {target}</span>
    : <span className="cs-state rejected"><X size={14} aria-hidden="true" />Rejected, nothing applied</span>;

  return (
    <CardFrame label="Change Set" className={`changeset ${card.state}`} icon={<Layers size={17} />}
      title="Change Set" meta={`· ${n} ${n === 1 ? "file" : "files"}`} status={state}
      footer={card.state === "open" && !readOnly && (
        <>
          <input className="cs-reason" value={reason} onChange={(e) => onReason(e.target.value)}
            placeholder="Reason, if you reject (optional)" aria-label="Reason for rejecting (optional)" />
          <button type="button" className="secondary outline cs-reject" disabled={busy} onClick={() => onDecide("rejected")}>Reject</button>
          <button type="button" disabled={busy} onClick={() => onDecide("approved")}>Approve</button>
        </>
      )}>
      {(verdict || checks.length > 0) && (
        <div className="cs-badges">
          {verdict && <QaBadge verdict={verdict} />}
          {checks.map((c) => (
            <Badge key={c.name} tone={c.status === "pass" ? "ok" : c.status === "fail" ? "error" : "neutral"}
              icon={<CheckMark status={c.status === "pass" ? "ok" : c.status === "fail" ? "fail" : "skip"} />}
              title={c.messages.join("\n") || undefined}>
              {c.name}{c.status === "not_checked" && " · not checked"}
            </Badge>
          ))}
          {card.qa_report != null && (
            <button type="button" className="link-button cs-report-toggle" aria-expanded={report} onClick={() => setReport(!report)}>
              QA report {report ? <ChevronDown size={14} aria-hidden="true" /> : <ChevronRight size={14} aria-hidden="true" />}
            </button>
          )}
        </div>
      )}
      {checks.some((c) => c.status === "fail" && c.messages.length) && (
        <ul className="cs-problems">{checks.filter((c) => c.status === "fail").flatMap((c) =>
          c.messages.map((m, i) => <li key={`${c.name}-${i}`}><strong>{c.name}:</strong> {m}</li>))}</ul>
      )}
      {report && card.qa_report != null && <div className="cs-report"><Markdown text={card.qa_report} /></div>}
      <ul className="cs-files">
        {card.changes.map((c) => {
          const open = openRows.has(c.path);
          const preview = canPreview && c.preview;
          return (
            <li key={c.path} className={`cs-file${open ? " open" : ""}`}>
              <div className="cs-row">
                <button type="button" className="cs-toggle" aria-expanded={open} onClick={() => toggle(c.path)}>
                  <span className={`cs-letter ${c.action}`} title={ACTION[c.action]} aria-hidden="true">{LETTER[c.action]}</span>
                  <span className="visually-hidden">{ACTION[c.action]} </span>
                  <span className="cs-path">{c.path}</span>
                  {c.check && <CheckMark status={c.check.ok ? "ok" : "fail"} label={c.check.ok ? "Parametric Model" : "Parametric Model failing"} />}
                  {c.from_attachment
                    ? <span className="cs-counts cs-origin" title={`A copy of your Attachment ${c.from_attachment}`}>from your Attachment</span>
                    : <span className="cs-counts">{c.added == null ? <span className="cs-binary">binary</span> : <>
                      {c.added > 0 && <span className="add">+{c.added}</span>}
                      {c.removed! > 0 && <span className="del">−{c.removed}</span>}</>}
                    </span>}
                  {open ? <ChevronDown size={15} className="cs-chevron" aria-hidden="true" /> : <ChevronRight size={15} className="cs-chevron" aria-hidden="true" />}
                </button>
                {preview && (
                  <button type="button" className="link-button cs-preview-link" onClick={() => toggle(c.path, true)}
                    aria-label={`Preview ${c.path}`}>
                    {c.preview === "stl" ? <Box size={14} aria-hidden="true" /> : <Image size={14} aria-hidden="true" />}Preview
                  </button>
                )}
              </div>
              {open && (
                <div className="cs-detail">
                  {c.check && !c.check.ok && <p className="cs-check-fail">Parametric Model failing: {c.check.problems.join("; ")}</p>}
                  {preview && c.preview === "stl" && <StlViewer url={staged("staged", c.path)} />}
                  {preview && c.preview === "kicad" && <KicadPreview url={staged("preview", c.path)} />}
                  {c.from_attachment && <p className="cs-nodiff">A copy of your Attachment {c.from_attachment}.</p>}
                  {c.diff !== null ? <Diff text={c.diff} /> : <p className="cs-nodiff">Binary file, no text diff.</p>}
                </div>
              )}
            </li>
          );
        })}
      </ul>
      {card.uncommitted && (
        <div className="cs-uncommitted">
          Uncommitted in git{card.uncommitted.length ? ":" : ": none"}
          {card.uncommitted.length > 0 &&
            <ul>{card.uncommitted.map((f) => <li key={f.path}><code>{f.status}</code> {f.path}</li>)}</ul>}
        </div>
      )}
    </CardFrame>
  );
}

// The QA verdict as a badge: under a Lead reply and on the Change Set card.
export function QaBadge({ verdict, note }: { verdict: "pass" | "fail" | "unclear"; note?: string }) {
  const tone = verdict === "pass" ? "ok" : verdict === "fail" ? "error" : "neutral";
  const word = verdict === "unclear" ? "QA: see report" : `QA ${verdict}`;
  return <Badge tone={tone} icon={<CheckMark status={verdict === "pass" ? "ok" : verdict === "fail" ? "fail" : "skip"} />}>
    {word}{note && ` · ${note}`}</Badge>;
}

// A unified diff without its ---/+++ file headers (the row already names the file).
function Diff({ text }: { text: string }) {
  const lines = text.replace(/\n$/, "").split("\n");
  const first = lines.findIndex((l) => l.startsWith("@@"));
  return (
    <pre className="diff">{lines.slice(first < 0 ? 0 : first).map((l, n) => (
      <span key={n} className={l.startsWith("@@") ? "hunk" : l.startsWith("+") ? "add" : l.startsWith("-") ? "del" : ""}>{l || " "}</span>
    ))}</pre>
  );
}

// A schematic or PCB image rendered by kicad-cli; says why when it can't be shown.
function KicadPreview({ url }: { url: string }) {
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    setError(null);
    fetch(url, { method: "GET" }).then(async (r) => {
      if (!r.ok) setError((await r.json().catch(() => ({}))).detail ?? "Preview unavailable.");
    }).catch(() => setError("Preview unavailable."));
  }, [url]);
  return error ? <p className="preview-missing">{error}</p> : <img className="kicad-preview" src={url} alt="KiCad preview" />;
}

// A pass/fail/not-checked mark for verification checks and Parametric Model checks.
function CheckMark({ status, label }: { status: "ok" | "fail" | "skip"; label?: string }) {
  const Icon = status === "ok" ? Check : status === "fail" ? X : Minus;
  const name = status === "ok" ? "pass" : status === "fail" ? "fail" : "not checked";
  return <Icon size={13} className={`check-mark ${status}`} aria-label={label ? `${label}: ${name}` : name} />;
}
