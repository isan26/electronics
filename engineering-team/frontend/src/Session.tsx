import { useEffect, useRef, useState } from "react";
import { HttpAgent } from "@ag-ui/client";
import StlViewer from "./StlViewer";
import Markdown from "./Markdown";
import ThemeMenu from "./ThemeMenu";

type Item =
  | { kind: "user" | "assistant"; id: string; text: string }
  | { kind: "tool"; id: string; name: string; args: string; done: boolean; agent?: string }
  | { kind: "changes"; id: string; message: string; changes: Change[]; state: "open" | "applied" | "rejected"; uncommitted?: GitFile[]; verification?: Verification | null };

type Change = { path: string; action: "add" | "change" | "delete"; diff: string | null;
  check?: { ok: boolean; problems: string[] }; preview?: "stl" | "kicad" };
type GitFile = { status: string; path: string };
type Summary = { id: string; created: string; title: string | null; active: boolean; read_only: boolean };
type Verification = { ok: boolean; checks: { name: string; status: "pass" | "fail" | "not_checked"; messages: string[] }[] };
type View = Summary & { messages: { role: string; content: string }[]; pending_approval: { id: string; changes: Change[]; verification?: Verification | null } | null };

type ProjectRef = { id: string; title: string };

// `project` is null for "Create new project": the Session starts without one and moves onto
// the new Project once its scaffold Change Set is approved.
export default function Session({ project: initial, onBack }: { project: ProjectRef | null; onBack: () => void }) {
  const [project, setProject] = useState<ProjectRef | null>(initial);
  const agentRef = useRef<HttpAgent | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [steps, setSteps] = useState<string[]>([]); // active agents, innermost last
  const stepsRef = useRef<string[]>([]);
  const setActive = (xs: string[]) => { stepsRef.current = xs; setSteps(xs); };
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [past, setPast] = useState<Summary[]>([]);
  const [readOnly, setReadOnly] = useState(false);
  const [cad, setCad] = useState<{ available: boolean; message: string } | null>(null);
  const [kicad, setKicad] = useState<{ available: boolean; message: string } | null>(null);
  const sessionId = agentRef.current?.threadId;
  const open = items.find((x) => x.kind === "changes" && x.state === "open");
  const base = project ? `/api/projects/${encodeURIComponent(project.id)}/sessions` : null;
  const json = (r: Response) => (r.ok ? r.json() : Promise.reject(r.statusText));

  function show(v: View) {
    agentRef.current = new HttpAgent({ url: "/api/agent", threadId: v.id });
    setReadOnly(v.read_only);
    const xs: Item[] = v.messages.map((m, n) => ({ kind: m.role === "user" ? "user" : "assistant", id: `h${n}`, text: m.content }));
    if (v.pending_approval)
      xs.push({ kind: "changes", id: v.pending_approval.id, message: "Apply these file changes to the Project?", changes: v.pending_approval.changes, verification: v.pending_approval.verification, state: "open" });
    setItems(xs);
    if (base) fetch(base).then(json).then((d) => setPast(d.sessions)).catch(() => {});
  }
  const reopen = (id: string) => fetch(`/api/sessions/${id}`).then(json).then(show).catch((e) => setError(String(e)));
  const create = () => fetch(base ?? "/api/sessions", { method: "POST" }).then(json).then(show).catch((e) => setError(String(e)));

  useEffect(() => {
    fetch("/api/cad/status").then(json).then(setCad).catch(() => {});
    fetch("/api/kicad/status").then(json).then(setKicad).catch(() => {});
  }, []);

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
      setActive([]);
    }
  }

  async function send() {
    const agent = agentRef.current;
    const text = input.trim();
    if (!agent || !text || busy || open || readOnly) return;
    const id = crypto.randomUUID();
    setInput("");
    setError(null);
    setBusy(true);
    upsert({ kind: "user", id, text });
    agent.addMessage({ id, role: "user", content: text });
    try {
      await agent.runAgent(
        {},
        {
          onRunFinishedEvent: (p) => {
            if (p.outcome !== "interrupt") return;
            for (const i of p.interrupts) {
              const md = (i.metadata ?? {}) as { changes?: Change[]; verification?: Verification | null };
              upsert({ kind: "changes", id: i.id, message: i.message ?? "", changes: md.changes ?? [], verification: md.verification, state: "open" });
            }
          },
          onTextMessageContentEvent: ({ event }) =>
            setItems((xs) =>
              xs.some((x) => x.id === event.messageId)
                ? xs.map((x) => (x.id === event.messageId && x.kind === "assistant" ? { ...x, text: x.text + event.delta } : x))
                : [...xs, { kind: "assistant", id: event.messageId, text: event.delta }],
            ),
          onStepStartedEvent: ({ event }) => setActive([...stepsRef.current, event.stepName]),
          onStepFinishedEvent: ({ event }) => {
            const xs = [...stepsRef.current];
            const i = xs.lastIndexOf(event.stepName);
            if (i >= 0) xs.splice(i, 1);
            setActive(xs);
          },
          onToolCallEndEvent: ({ event, toolCallName, toolCallArgs }) =>
            upsert({ kind: "tool", id: event.toolCallId, name: toolCallName, args: JSON.stringify(toolCallArgs), done: false,
                     agent: stepsRef.current[stepsRef.current.length - 1] }),
          onToolCallResultEvent: ({ event }) =>
            setItems((xs) => xs.map((x) => (x.kind === "tool" && x.id === event.toolCallId ? { ...x, done: true } : x))),
          onRunErrorEvent: ({ event }) => setError(event.message),
        },
      );
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
      setActive([]);
    }
  }

  return (
    <main className="container session">
      <header>
        <button className="secondary outline" onClick={onBack}>← Projects</button>
        <h1>{project?.title ?? "New project"}</h1>
        {project && <button className="secondary" onClick={create} disabled={busy}>New Session</button>}
        {project && <select value="" onChange={(e) => e.target.value && reopen(e.target.value)}>
          <option value="">Past Sessions…</option>
          {past.map((x) => (
            <option key={x.id} value={x.id}>{x.created.slice(0, 10)} {x.title ?? "(empty)"}{x.active ? " (active)" : ""}</option>
          ))}
        </select>}
        <ThemeMenu />
      </header>
      {cad && !cad.available && <p className="banner">{cad.message}</p>}
      {kicad && !kicad.available && <p className="banner">{kicad.message}</p>}
      {readOnly && <p className="error">Read-only: another Session is active on this Project.</p>}
      <div className="chat">
        {items.map((it) =>
          it.kind === "changes" ? (
            <article key={it.id} className="changeset">
              <header><strong>Change Set — {it.state === "open" ? it.message : it.state}</strong></header>
              {it.verification && it.verification.checks.length > 0 && (
                <div className={it.verification.ok ? "verdict ok" : "verdict fail"}>
                  <strong>Verification: {it.verification.ok ? "pass" : "FAIL"}</strong>
                  <ul>{it.verification.checks.map((c) => (
                    <li key={c.name} className={`check ${c.status === "pass" ? "ok" : c.status === "fail" ? "fail" : "skip"}`}>
                      {c.status === "pass" ? "✓" : c.status === "fail" ? "✗" : "–"} {c.name}
                      {c.messages.length > 0 && <ul>{c.messages.map((m, n) => <li key={n}>{m}</li>)}</ul>}
                    </li>))}</ul>
                </div>
              )}
              {it.changes.map((c) => (
                <details key={c.path} open={it.state === "open"}>
                  <summary>{c.action} {c.path}
                    {c.check && <span className={c.check.ok ? "check ok" : "check fail"}>
                      {c.check.ok ? " ✓ Parametric Model" : ` ✗ failing: ${c.check.problems.join("; ")}`}</span>}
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
          ) : it.kind === "tool" ? (
            <div key={it.id} className="tool">
              {it.done ? "✓" : "…"} {it.agent && <b>{it.agent}:</b>} {it.name} {it.args}
            </div>
          ) : (
            <div key={it.id} className={`msg ${it.kind}`}>
              {it.kind === "assistant" ? <Markdown text={it.text} /> : it.text}
            </div>
          ),
        )}
        {busy && <div className="tool active-agent" aria-busy="true">{steps[steps.length - 1] ?? "Lead"} is working…</div>}
        {error && <p className="error">{error}</p>}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
      >
        <textarea value={input} onChange={(e) => setInput(e.target.value)} placeholder={open ? "Approve or reject the Change Set first" : project ? "Message the Lead" : "Describe the device you want to build"} rows={3} disabled={!!open || readOnly}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
        <button type="submit" disabled={busy || !!open || readOnly || !input.trim()}>Send</button>
      </form>
    </main>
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
