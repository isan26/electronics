import { useEffect, useRef, useState } from "react";
import { HttpAgent } from "@ag-ui/client";

type Item =
  | { kind: "user" | "assistant"; id: string; text: string }
  | { kind: "tool"; id: string; name: string; args: string; done: boolean }
  | { kind: "changes"; id: string; message: string; changes: Change[]; state: "open" | "applied" | "rejected"; uncommitted?: GitFile[] };

type Change = { path: string; action: "add" | "change" | "delete"; diff: string | null };
type GitFile = { status: string; path: string };

export default function Session({ project, onBack }: { project: { id: string; title: string }; onBack: () => void }) {
  const agentRef = useRef<HttpAgent | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const open = items.find((x) => x.kind === "changes" && x.state === "open");

  useEffect(() => {
    fetch(`/api/projects/${encodeURIComponent(project.id)}/sessions`, { method: "POST" })
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then((s) => {
        agentRef.current = new HttpAgent({ url: "/api/agent", threadId: s.id });
      })
      .catch((e) => setError(String(e)));
  }, [project.id]);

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

  async function send() {
    const agent = agentRef.current;
    const text = input.trim();
    if (!agent || !text || busy || open) return;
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
              const md = (i.metadata ?? {}) as { changes?: Change[] };
              upsert({ kind: "changes", id: i.id, message: i.message ?? "", changes: md.changes ?? [], state: "open" });
            }
          },
          onTextMessageContentEvent: ({ event }) =>
            setItems((xs) =>
              xs.some((x) => x.id === event.messageId)
                ? xs.map((x) => (x.id === event.messageId && x.kind === "assistant" ? { ...x, text: x.text + event.delta } : x))
                : [...xs, { kind: "assistant", id: event.messageId, text: event.delta }],
            ),
          onToolCallEndEvent: ({ event, toolCallName, toolCallArgs }) =>
            upsert({ kind: "tool", id: event.toolCallId, name: toolCallName, args: JSON.stringify(toolCallArgs), done: false }),
          onToolCallResultEvent: ({ event }) =>
            setItems((xs) => xs.map((x) => (x.kind === "tool" && x.id === event.toolCallId ? { ...x, done: true } : x))),
          onRunErrorEvent: ({ event }) => setError(event.message),
        },
      );
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="session">
      <header>
        <button onClick={onBack}>← Projects</button>
        <h1>{project.title}</h1>
      </header>
      <div className="chat">
        {items.map((it) =>
          it.kind === "changes" ? (
            <div key={it.id} className="changeset">
              <h3>Change Set — {it.state === "open" ? it.message : it.state}</h3>
              {it.changes.map((c) => (
                <details key={c.path} open={it.state === "open"}>
                  <summary>{c.action} {c.path}</summary>
                  {c.diff !== null ? <pre className="diff">{c.diff.split("\n").map((l, n) => (
                    <span key={n} className={l.startsWith("+") ? "add" : l.startsWith("-") ? "del" : ""}>{l}{"\n"}</span>
                  ))}</pre> : <p>(binary file, no text diff)</p>}
                </details>
              ))}
              {it.state === "open" && (
                <div className="decide">
                  <button disabled={busy} onClick={() => decide(it, "approved")}>Approve</button>
                  <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Reason for rejecting (optional)" />
                  <button disabled={busy} onClick={() => decide(it, "rejected")}>Reject</button>
                </div>
              )}
              {it.uncommitted && (
                <div className="uncommitted">
                  Uncommitted in git{it.uncommitted.length ? ":" : ": none"}
                  <ul>{it.uncommitted.map((f) => <li key={f.path}><code>{f.status}</code> {f.path}</li>)}</ul>
                </div>
              )}
            </div>
          ) : it.kind === "tool" ? (
            <div key={it.id} className="tool">
              {it.done ? "✓" : "…"} {it.name} {it.args}
            </div>
          ) : (
            <div key={it.id} className={`msg ${it.kind}`}>
              {it.text}
            </div>
          ),
        )}
        {busy && <div className="tool">Lead is working…</div>}
        {error && <p className="error">{error}</p>}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
      >
        <textarea value={input} onChange={(e) => setInput(e.target.value)} placeholder={open ? "Approve or reject the Change Set first" : "Message the Lead"} rows={3} disabled={!!open}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
        <button type="submit" disabled={busy || !!open || !input.trim()}>Send</button>
      </form>
    </main>
  );
}
