import { useEffect, useRef, useState } from "react";
import { HttpAgent } from "@ag-ui/client";

type Item =
  | { kind: "user" | "assistant"; id: string; text: string }
  | { kind: "tool"; id: string; name: string; args: string; done: boolean };

export default function Session({ project, onBack }: { project: { id: string; title: string }; onBack: () => void }) {
  const agentRef = useRef<HttpAgent | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);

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

  async function send() {
    const agent = agentRef.current;
    const text = input.trim();
    if (!agent || !text || busy) return;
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
          it.kind === "tool" ? (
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
        <textarea value={input} onChange={(e) => setInput(e.target.value)} placeholder="Message the Lead" rows={3}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
        <button type="submit" disabled={busy || !input.trim()}>Send</button>
      </form>
    </main>
  );
}
