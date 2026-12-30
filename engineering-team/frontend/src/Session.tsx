import { useEffect, useRef, useState } from "react";
import { HttpAgent } from "@ag-ui/client";
import StlViewer from "./StlViewer";
import Markdown from "./Markdown";
import { Check, Minus, Plus, X } from "lucide-react";
import TopBar from "./TopBar";
import IconButton from "./IconButton";
import PastSessions, { type Summary } from "./PastSessions";
import { Banner, ToolBanner } from "./Banner";
import MessageBox from "./MessageBox";
import Welcome from "./Welcome";
import CrewPanel, { crewReducer, emptyCrew, fromSaved, type CrewState, type SavedCrew } from "./CrewPanel";

type Item =
  | { kind: "user" | "assistant"; id: string; text: string; crew?: CrewState; stopped?: boolean }
  | { kind: "questions"; id: string; questions: Question[] }
  | { kind: "changes"; id: string; message: string; changes: Change[]; state: "open" | "applied" | "rejected"; uncommitted?: GitFile[]; verification?: Verification | null; qa_report?: string | null };

type Change = { path: string; action: "add" | "change" | "delete"; diff: string | null;
  check?: { ok: boolean; problems: string[] }; preview?: "stl" | "kicad" };
// A Question the Lead or a Specialist raised instead of guessing; default is null when there is none.
type Question = { number: number; text: string; asked_by: string; default: string | null };
type GitFile = { status: string; path: string };
type Verification = { ok: boolean; checks: { name: string; status: "pass" | "fail" | "not_checked"; messages: string[] }[] };
type View = Summary & { messages: { role: string; content: string; crew?: SavedCrew; stopped?: boolean; questions?: Question[] }[]; pending_approval: { id: string; changes: Change[]; verification?: Verification | null; qa_report?: string | null } | null };

type ProjectRef = { id: string; title: string };

// `project` is null for "Create new project": the Session starts without one and moves onto
// the new Project once its scaffold Change Set is approved.
export default function Session({ project: initial, onBack, onWorkshop }:
  { project: ProjectRef | null; onBack: () => void; onWorkshop: () => void }) {
  const [project, setProject] = useState<ProjectRef | null>(initial);
  const agentRef = useRef<HttpAgent | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [crew, setCrew] = useState<CrewState>(emptyCrew); // the latest reply's Crew panel (live, or saved)
  const [picked, setPicked] = useState<string | null>(null); // an earlier reply shown in the panel instead
  const replyId = useRef<string | null>(null); // the reply being streamed
  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [stopping, setStopping] = useState(false);
  const [reason, setReason] = useState("");
  const [past, setPast] = useState<Summary[]>([]);
  const [readOnly, setReadOnly] = useState(false);
  const [created, setCreated] = useState<string | null>(null); // the shown Session's start, for the top bar
  const sessionId = agentRef.current?.threadId;
  const latestReply = [...items].reverse().find((x) => x.kind === "assistant");
  const shown = picked ? items.find((x) => x.id === picked) : undefined;
  const open = items.find((x) => x.kind === "changes" && x.state === "open");
  const base = project ? `/api/projects/${encodeURIComponent(project.id)}/sessions` : null;
  const json = (r: Response) => (r.ok ? r.json() : Promise.reject(r.statusText));

  function show(v: View) {
    agentRef.current = new HttpAgent({ url: "/api/agent", threadId: v.id });
    setReadOnly(v.read_only);
    setCreated(v.created);
    const xs: Item[] = v.messages.flatMap((m, n): Item[] => [
      { kind: m.role === "user" ? "user" : "assistant", id: `h${n}`, text: m.content,
        crew: m.crew ? fromSaved(m.crew) : undefined, stopped: m.stopped },
      ...(m.questions?.length ? [{ kind: "questions" as const, id: `h${n}-q`, questions: m.questions }] : []),
    ]);
    if (v.pending_approval)
      xs.push({ kind: "changes", id: v.pending_approval.id, message: "Apply these file changes to the Project?", changes: v.pending_approval.changes, verification: v.pending_approval.verification, qa_report: v.pending_approval.qa_report, state: "open" });
    setItems(xs);
    const last = [...xs].reverse().find((x) => x.kind === "assistant");
    setCrew((last?.kind === "assistant" && last.crew) || emptyCrew);
    setPicked(null);
    if (base) fetch(base).then(json).then((d) => setPast(d.sessions)).catch(() => {});
  }
  const reopen = (id: string) => fetch(`/api/sessions/${id}`).then(json).then(show).catch((e) => setError(String(e)));
  const create = () => fetch(base ?? "/api/sessions", { method: "POST" }).then(json).then(show).catch((e) => setError(String(e)));

  useEffect(() => {
    // Continue the Project's active Session if there is one, else start a new one.
    if (!base) { create(); return; }
    fetch(base).then(json)
      .then((d: { sessions: Summary[] }) => {
        const active = d.sessions.find((x) => x.active);
        return active ? reopen(active.id) : create();
      })
      .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initial?.id]);

  const upsert = (it: Item) =>
    setItems((xs) => (xs.some((x) => x.id === it.id) ? xs.map((x) => (x.id === it.id ? it : x)) : [...xs, it]));

  async function decide(card: Item & { kind: "changes" }, decision: "approved" | "rejected") {
    const agent = agentRef.current;
    if (!agent || busy) return;
    setBusy(true);
    setError(null);
    try {
      await agent.runAgent(
        { resume: [{ interruptId: card.id, status: "resolved", payload: { decision, reason: reason.trim() } }] },
        {
          onCustomEvent: ({ event }) => {
            if (event.name === "change_set_applied") {
              const p = (event.value as { project?: ProjectRef }).project;
              if (p) {
                setProject(p);
                fetch(`/api/projects/${encodeURIComponent(p.id)}/sessions`).then(json).then((d) => setPast(d.sessions)).catch(() => {});
              }
            }
            if (event.name === "change_set_applied")
              upsert({ ...card, state: "applied", uncommitted: (event.value as { git_status: { files: GitFile[] } }).git_status.files });
            if (event.name === "change_set_rejected") upsert({ ...card, state: "rejected" });
          },
          onRunErrorEvent: ({ event }) => {
            upsert({ ...card, state: "rejected" });
            setError(event.message);
          },
        },
      );
      setReason("");
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  // Stop the running reply: the server starts no further tool or model calls and ends the stream.
  async function stop() {
    const id = agentRef.current?.threadId;
    if (!id || !busy || stopping) return;
    setStopping(true);
    try {
      const r = await fetch(`/api/sessions/${id}/stop`, { method: "POST" });
      if (!r.ok) setError(`Stop failed: ${r.statusText}`);
    } catch (e) {
      setError(String(e));
    }
  }

  // "Use suggested defaults": a normal user message saying each Question takes its default.
  const acceptDefaults = (qs: Question[]) =>
    send(["Use the suggested defaults for the open Questions:",
      ...qs.map((q) => `${q.number}. ${q.text} — ${q.default}`)].join("\n"));

  async function send(typed?: string) {
    const agent = agentRef.current;
    const text = (typed ?? input).trim();
    if (!agent || !text || busy || open || readOnly) return;
    const id = crypto.randomUUID();
    if (typed === undefined) setInput("");
    setError(null);
    setBusy(true);
    setCrew({ ...emptyCrew, lead: "working" });
    setPicked(null);
    replyId.current = null;
    upsert({ kind: "user", id, text });
    agent.addMessage({ id, role: "user", content: text });
    try {
      await agent.runAgent(
        {},
        {
          onRunFinishedEvent: (p) => {
            if (p.outcome !== "interrupt") return;
            for (const i of p.interrupts) {
              const md = (i.metadata ?? {}) as { changes?: Change[]; verification?: Verification | null; qa_report?: string | null };
              upsert({ kind: "changes", id: i.id, message: i.message ?? "", changes: md.changes ?? [], verification: md.verification, qa_report: md.qa_report, state: "open" });
            }
          },
          onTextMessageContentEvent: ({ event }) => {
            replyId.current = event.messageId;
            setItems((xs) =>
              xs.some((x) => x.id === event.messageId)
                ? xs.map((x) => (x.id === event.messageId && x.kind === "assistant" ? { ...x, text: x.text + event.delta } : x))
                : [...xs, { kind: "assistant", id: event.messageId, text: event.delta }],
            );
          },
          onCustomEvent: ({ event }) => {
            setCrew((c) => crewReducer(c, event));
            if (event.name === "questions") {
              const qs = (event.value as { questions: Question[] }).questions;
              upsert({ kind: "questions", id: `${replyId.current ?? crypto.randomUUID()}-q`, questions: qs });
            }
            if (event.name === "reply_stopped") {
              const note = `[${(event.value as { message: string }).message}]`;
              const rid = replyId.current ?? `stopped-${crypto.randomUUID()}`;
              replyId.current = rid;
              setItems((xs) =>
                xs.some((x) => x.id === rid)
                  ? xs.map((x) => (x.id === rid && x.kind === "assistant" ? { ...x, text: `${x.text}\n\n${note}`, stopped: true } : x))
                  : [...xs, { kind: "assistant", id: rid, text: note, stopped: true }],
              );
            }
          },
          onRunErrorEvent: ({ event }) => setError(event.message),
        },
      );
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
      setStopping(false);
      setCrew((c) => {
        const done: CrewState = { ...c, lead: "done",
          assignments: c.assignments.map((a) => (a.status === "working" ? { ...a, status: "error" } : a)) };
        const rid = replyId.current; // keep it on the reply so its "Specialists" link works later
        if (rid) setItems((xs) => xs.map((x) => (x.id === rid && x.kind === "assistant" ? { ...x, crew: done } : x)));
        return done;
      });
    }
  }

  return (
    <>
    <TopBar project={project?.title ?? "New project"} onHome={onBack} onWorkshop={onWorkshop}
      date={created ? shortDate(created) : undefined} dateTitle={created ?? undefined}
      actions={project && (
        <>
          <IconButton label="New Session" onClick={create} disabled={busy}><Plus size={18} aria-hidden="true" /></IconButton>
          <PastSessions sessions={past} current={sessionId} onPick={reopen} />
        </>
      )} />
    <ToolBanner tool="cad" />
    <ToolBanner tool="kicad" />
    {readOnly && <Banner tone="info">Read-only: another Session is active on this Project.</Banner>}
    <main className="container session">
      <div className="session-body">
      <div className="conversation">
      <div className="chat">
        {items.length === 0 && created && !readOnly && (
          <Welcome project={project?.title ?? null} onPick={(t) => {
            setInput(t);
            requestAnimationFrame(() => { const el = inputRef.current; el?.focus(); el?.setSelectionRange(t.length, t.length); });
          }} />
        )}
        {items.map((it, n) =>
          it.kind === "questions" ? (
            <QuestionCard key={it.id} questions={it.questions}
              answered={items.slice(n + 1).some((x) => x.kind === "user")}
              changeSetOpen={!!open} disabled={busy || !!open || readOnly} onDefaults={() => acceptDefaults(it.questions)} />
          ) : it.kind === "changes" ? (
            <article key={it.id} className="changeset">
              <header><strong>Change Set — {it.state === "open" ? it.message : it.state}</strong></header>
              {it.verification && it.verification.checks.length > 0 && (
                <div className={it.verification.ok ? "verdict ok" : "verdict fail"}>
                  <strong>Verification: {it.verification.ok ? "pass" : "FAIL"}</strong>
                  <ul>{it.verification.checks.map((c) => (
                    <li key={c.name} className={`check ${c.status === "pass" ? "ok" : c.status === "fail" ? "fail" : "skip"}`}>
                      <CheckMark status={c.status === "pass" ? "ok" : c.status === "fail" ? "fail" : "skip"} /> {c.name}
                      {c.messages.length > 0 && <ul>{c.messages.map((m, n) => <li key={n}>{m}</li>)}</ul>}
                    </li>))}</ul>
                </div>
              )}
              {it.qa_report && (
                <details className="qa-report" open={it.state === "open"}>
                  <summary><strong>QA report</strong></summary>
                  <Markdown text={it.qa_report} />
                </details>
              )}
              {it.changes.map((c) => (
                <details key={c.path} open={it.state === "open"}>
                  <summary>{c.action} {c.path}
                    {c.check && <span className={c.check.ok ? "check ok" : "check fail"}>
                      {" "}<CheckMark status={c.check.ok ? "ok" : "fail"} />{c.check.ok ? " Parametric Model" : ` failing: ${c.check.problems.join("; ")}`}</span>}
                  </summary>
                  {c.preview === "stl" && it.state === "open" && sessionId &&
                    <StlViewer url={`/api/sessions/${sessionId}/staged/${c.path.split("/").map(encodeURIComponent).join("/")}`} />}
                  {c.preview === "kicad" && it.state === "open" && sessionId &&
                    <KicadPreview url={`/api/sessions/${sessionId}/preview/${c.path.split("/").map(encodeURIComponent).join("/")}`} />}
                  {c.diff !== null ? <pre className="diff">{c.diff.split("\n").map((l, n) => (
                    <span key={n} className={l.startsWith("+") ? "add" : l.startsWith("-") ? "del" : ""}>{l}{"\n"}</span>
                  ))}</pre> : <p>(binary file, no text diff)</p>}
                </details>
              ))}
              {it.state === "open" && !readOnly && (
                <div className="decide">
                  <button disabled={busy} onClick={() => decide(it, "approved")}>Approve</button>
                  <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Reason for rejecting (optional)" />
                  <button className="secondary" disabled={busy} onClick={() => decide(it, "rejected")}>Reject</button>
                </div>
              )}
              {it.uncommitted && (
                <div className="uncommitted">
                  Uncommitted in git{it.uncommitted.length ? ":" : ": none"}
                  <ul>{it.uncommitted.map((f) => <li key={f.path}><code>{f.status}</code> {f.path}</li>)}</ul>
                </div>
              )}
            </article>
          ) : (
            <div key={it.id} className={`msg ${it.kind}${it.stopped ? " stopped" : ""}`}>
              {it.kind === "assistant" ? <Markdown text={it.text} /> : it.text}
              {it.kind === "assistant" && it.crew && it.id !== latestReply?.id && (
                <a href="#" className={`specialists${picked === it.id ? " shown" : ""}`}
                  onClick={(e) => { e.preventDefault(); setPicked(it.id); }}>Specialists</a>
              )}
            </div>
          ),
        )}
        {error && <p className="error">{error}</p>}
      </div>
      <div className="message-dock">
        <MessageBox value={input} onChange={setInput} onSend={() => send()} onStop={stop} inputRef={inputRef}
          canSend={!!input.trim() && !busy && !open && !readOnly} busy={busy && !open} stopping={stopping}
          locked={open ? "Approve or reject the Change Set above to continue." : readOnly ? "Read-only: another Session is active on this Project." : null}
          placeholder={project ? "Message the Lead" : "Describe the device you want to build"} />
      </div>
      </div>
      <CrewPanel crew={shown?.kind === "assistant" && shown.crew ? shown.crew : crew} earlier={!!shown}
        onLatest={() => setPicked(null)} waiting={shown ? [] : waitingOn(items)} />
      </div>
    </main>
    </>
  );
}

// Who asked the Questions still open: those with no user message after them.
function waitingOn(items: Item[]): string[] {
  return items.flatMap((it, n) => it.kind === "questions" && !items.slice(n + 1).some((x) => x.kind === "user")
    ? it.questions.map((q) => q.asked_by) : []);
}

// "29 Dec" for a Session started this year, "29 Dec 2025" otherwise.
function shortDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso.slice(0, 10);
  const year = d.getFullYear() === new Date().getFullYear() ? undefined : "numeric";
  return d.toLocaleDateString(undefined, { day: "numeric", month: "short", year });
}

// The Questions of one reply, numbered, with who asked and the suggested default.
// Answered once the user has sent a message after it (by typing, or with the button).
// While a Change Set is open the chat box is locked (sending would discard it), so the card
// says to decide on the Change Set first; the Questions stay open after the decision.
function QuestionCard({ questions, answered, changeSetOpen, disabled, onDefaults }:
  { questions: Question[]; answered: boolean; changeSetOpen: boolean; disabled: boolean; onDefaults: () => void }) {
  const allDefaults = questions.every((q) => q.default);
  return (
    <article className={`questions${answered ? " answered" : ""}`}>
      <header><strong>{questions.length === 1 ? "Question" : "Questions"}{answered ? " — answered" : " — waiting for your answer"}</strong></header>
      <ol>{questions.map((q) => (
        <li key={q.number} value={q.number}>
          {q.text} <small className="asked-by">asked by {q.asked_by}</small>
          <div className="default">{q.default ? <>Suggested default: <strong>{q.default}</strong></> : <em>No suggested default</em>}</div>
        </li>))}</ol>
      {!answered && (
        <footer>
          {changeSetOpen
            ? <small className="decide-first"><strong>First approve or reject the Change Set below</strong>, then answer here in the chat box, by number. These Questions stay open until you answer.</small>
            : <small>Answer in the chat box, by number.</small>}
          <button disabled={disabled || !allDefaults} onClick={onDefaults}
            title={allDefaults ? undefined : "Every Question needs a default for this"}>Use suggested defaults</button>
        </footer>
      )}
    </article>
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
function CheckMark({ status }: { status: "ok" | "fail" | "skip" }) {
  const Icon = status === "ok" ? Check : status === "fail" ? X : Minus;
  return <Icon size={14} className="check-mark" aria-label={status === "ok" ? "pass" : status === "fail" ? "fail" : "not checked"} />;
}
