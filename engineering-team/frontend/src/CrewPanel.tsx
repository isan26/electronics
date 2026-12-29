import Markdown from "./Markdown";

// The Crew panel: the Lead, the six Specialists and QA, with the current reply's Assignments.
// Driven live by the CUSTOM assignment_* events of the agent stream.

export type ToolCall = { id: string; name: string; args: Record<string, unknown>; done: boolean };
export type Assignment = { id: string; role: string; task: string; status: "working" | "done" | "stopped" | "error";
  answer: string; calls: ToolCall[] };
export type CrewState = { lead: "idle" | "working" | "done"; leadCalls: ToolCall[]; assignments: Assignment[] };

export const emptyCrew: CrewState = { lead: "idle", leadCalls: [], assignments: [] };
const MEMBERS = ["Lead", "Electronics", "Firmware", "Research", "Mechanical", "PCB", "QA"];

type Ev = { name: string; value: any }; // eslint-disable-line @typescript-eslint/no-explicit-any

/** Apply one CUSTOM event to the panel state; other events leave it unchanged. */
export function crewReducer(s: CrewState, { name, value: v }: Ev): CrewState {
  const onCall = (aid: string | null, f: (calls: ToolCall[]) => ToolCall[]): CrewState =>
    aid == null ? { ...s, leadCalls: f(s.leadCalls) }
      : { ...s, assignments: s.assignments.map((a) => (a.id === aid ? { ...a, calls: f(a.calls) } : a)) };
  switch (name) {
    case "assignment_started":
      return { ...s, assignments: [...s.assignments, { id: v.id, role: v.role, task: v.task, status: "working", answer: "", calls: [] }] };
    case "assignment_finished":
      return { ...s, assignments: s.assignments.map((a) => (a.id === v.id ? { ...a, status: v.status, answer: v.answer } : a)) };
    case "assignment_tool_call":
      if (v.name === "delegate_to_specialist") return s; // shown as the Assignment itself
      return onCall(v.assignment_id, (cs) => [...cs, { id: v.tool_call_id, name: v.name, args: v.args ?? {}, done: false }]);
    case "assignment_tool_result":
      return onCall(v.assignment_id, (cs) => cs.map((c) => (c.id === v.tool_call_id ? { ...c, done: true } : c)));
    default:
      return s;
  }
}

function status(role: string, s: CrewState): "idle" | "working" | "done" {
  if (role === "Lead") return s.lead;
  const mine = s.assignments.filter((a) => a.role === role);
  if (mine.some((a) => a.status === "working")) return "working";
  return mine.length ? "done" : "idle";
}

function Calls({ calls }: { calls: ToolCall[] }) {
  if (!calls.length) return null;
  return (
    <ul className="calls">
      {calls.map((c) => (
        <li key={c.id} className={c.done ? "done" : "pending"} title={c.done ? "finished" : "pending"}>
          <span className="mark" aria-busy={!c.done}>{c.done ? "✓" : ""}</span>
          <code>{c.name}</code> <span className="args">{brief(c.args)}</span>
        </li>
      ))}
    </ul>
  );
}

function brief(args: Record<string, unknown>): string {
  const s = Object.entries(args).map(([k, v]) => `${k}=${typeof v === "string" ? v : JSON.stringify(v)}`).join(" ");
  return s.length > 120 ? s.slice(0, 117) + "…" : s;
}

export default function CrewPanel({ crew }: { crew: CrewState }) {
  return (
    <aside className="crew-panel" aria-label="Crew">
      <h2>Crew</h2>
      {MEMBERS.map((role) => {
        const st = status(role, crew);
        const mine = crew.assignments.filter((a) => a.role === role);
        return (
          <section key={role} className={`member ${st}`}>
            <header>
              <strong>{role}</strong>
              <span className={`status ${st}`} aria-busy={st === "working"}>{st}</span>
            </header>
            {role === "Lead" && <Calls calls={crew.leadCalls} />}
            {mine.map((a, n) => (
              <div key={a.id} className={`assignment ${a.status}`}>
                <details>
                  <summary>{mine.length > 1 ? `Assignment ${n + 1}: ` : ""}{a.task.split("\n")[0].slice(0, 140) || "(no task)"}</summary>
                  <div className="task"><Markdown text={a.task} /></div>
                </details>
                <Calls calls={a.calls} />
                {a.status !== "working" && (
                  <details className="answer">
                    <summary>{a.status === "done" ? "Answer to the Lead" : `Answer (${a.status})`}</summary>
                    {a.answer ? <Markdown text={a.answer} /> : <p><em>(no answer)</em></p>}
                  </details>
                )}
              </div>
            ))}
          </section>
        );
      })}
    </aside>
  );
}
