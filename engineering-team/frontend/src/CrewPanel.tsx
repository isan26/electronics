import { useState } from "react";
import { Box, Check, ChevronDown, ChevronRight, CircuitBoard, Code, Cpu, Search, ShieldCheck, Users, type LucideIcon } from "lucide-react";
import Markdown from "./Markdown";
import { KindIcon } from "./AttachmentChip";
import { kindOf } from "./attachments";

// The Crew panel: the Lead, the six Specialists and QA, with the current reply's Assignments.
// Driven live by the CUSTOM assignment_* events of the agent stream.

export type ToolCall = { id: string; name: string; args: Record<string, unknown>; done: boolean };
// `attachments`: the names of the Session's Attachments the Assignment received (ticket 27).
export type Assignment = { id: string; role: string; task: string; status: "working" | "done" | "stopped" | "error";
  answer: string; calls: ToolCall[]; attachments: string[] };
export type CrewState = { lead: "idle" | "working" | "done"; leadCalls: ToolCall[]; assignments: Assignment[] };

/** A Lead reply's Assignments as saved in the Session record ({lead_calls, assignments}). */
export type SavedCrew = { lead_calls: ToolCall[]; assignments: Assignment[] };
export const fromSaved = (c: SavedCrew): CrewState => ({ lead: "done", leadCalls: c.lead_calls,
  assignments: c.assignments.map((a) => ({ ...a, attachments: a.attachments ?? [] })) }); // none in older Sessions

export const emptyCrew: CrewState = { lead: "idle", leadCalls: [], assignments: [] };
const MEMBERS = ["Lead", "Electronics", "Firmware", "Research", "Mechanical", "PCB", "QA"];
const ICONS: Record<string, LucideIcon> = { Lead: Users, Electronics: Cpu, Firmware: Code, Research: Search,
  Mechanical: Box, PCB: CircuitBoard, QA: ShieldCheck };

type Ev = { name: string; value: any }; // eslint-disable-line @typescript-eslint/no-explicit-any

/** Apply one CUSTOM event to the panel state; other events leave it unchanged. */
export function crewReducer(s: CrewState, { name, value: v }: Ev): CrewState {
  const onCall = (aid: string | null, f: (calls: ToolCall[]) => ToolCall[]): CrewState =>
    aid == null ? { ...s, leadCalls: f(s.leadCalls) }
      : { ...s, assignments: s.assignments.map((a) => (a.id === aid ? { ...a, calls: f(a.calls) } : a)) };
  switch (name) {
    case "assignment_started":
      return { ...s, assignments: [...s.assignments, { id: v.id, role: v.role, task: v.task, status: "working", answer: "", calls: [],
        attachments: v.attachments ?? [] }] };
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

// What a status dot shows; "waiting" is a Crew member whose Question is still open.
type DotState = "idle" | "working" | "waiting" | "done" | "error" | "stopped";
const LABELS: Record<DotState, string> = { idle: "idle", working: "working", waiting: "waiting on a Question",
  done: "done", error: "error", stopped: "stopped" };

function status(role: string, s: CrewState, waiting: string[]): DotState {
  if (role === "Lead") return s.lead === "working" ? "working" : waiting.includes(role) ? "waiting" : s.lead;
  const mine = s.assignments.filter((a) => a.role === role);
  if (mine.some((a) => a.status === "working")) return "working";
  if (waiting.includes(role)) return "waiting";
  const last = mine.at(-1);
  return !last ? "idle" : last.status === "error" || last.status === "stopped" ? last.status : "done";
}

// The Assignment that raised the role's open Question (the one that called raise_question, else its last).
function assignmentStatus(a: Assignment, mine: Assignment[], waiting: string[]): DotState {
  if (a.status === "working" || !waiting.includes(a.role)) return a.status;
  const asker = mine.findLast((m) => m.calls.some((c) => c.name === "raise_question")) ?? mine.at(-1);
  return asker?.id === a.id ? "waiting" : a.status;
}

function Dot({ state }: { state: DotState }) {
  return <span className="dot" data-state={state} role="img" aria-label={LABELS[state]} title={LABELS[state]} />;
}

function Calls({ calls }: { calls: ToolCall[] }) {
  if (!calls.length) return null;
  return (
    <ul className="calls">
      {calls.map((c) => (
        <li key={c.id} className={c.done ? "done" : "pending"} title={c.done ? "finished" : "pending"}>
          <span className="mark" aria-busy={!c.done}>{c.done ? <Check size={12} aria-hidden="true" /> : ""}</span>
          <code>{c.name}</code> <span className="args">{brief(c.args)}</span>
        </li>
      ))}
    </ul>
  );
}

// The Attachments an Assignment received, as small name chips.
function Received({ names }: { names: string[] }) {
  if (!names?.length) return null;
  return (
    <div className="received">
      <span className="received-label">Attachments</span>
      <ul aria-label="Attachments received">
        {names.map((n) => (
          <li key={n} className="att-chip mini" title={n}><KindIcon kind={kindOf(n) ?? "text"} /><span className="att-name">{n}</span></li>
        ))}
      </ul>
    </div>
  );
}

function brief(args: Record<string, unknown>): string {
  const s = Object.entries(args).map(([k, v]) => `${k}=${typeof v === "string" ? v : JSON.stringify(v)}`).join(" ");
  return s.length > 120 ? s.slice(0, 117) + "…" : s;
}

// `earlier` is set when the panel shows an earlier reply's Assignments; `onLatest` returns to the latest.
// `waiting` lists the roles whose Questions are still open (by `asked_by`).
// Below the narrow breakpoint the panel is a strip above the conversation that folds open with its toggle.
export default function CrewPanel({ crew, earlier, onLatest, waiting = [] }:
  { crew: CrewState; earlier?: boolean; onLatest?: () => void; waiting?: string[] }) {
  const [folded, setFolded] = useState(true);
  const working = MEMBERS.filter((r) => status(r, crew, waiting) === "working");
  return (
    <aside className={`crew-panel${folded ? " folded" : ""}`} aria-label="Crew">
      <h2>
        <button type="button" className="fold" aria-expanded={!folded} onClick={() => setFolded(!folded)}>
          {folded ? <ChevronRight size={16} aria-label="Show the Crew" /> : <ChevronDown size={16} aria-label="Hide the Crew" />}
        </button>
        Crew{earlier && " — earlier reply"}
        <small className="strip-note">{working.length ? ` ${working.join(", ")} working` : ` ${crew.assignments.length} Assignments`}</small>
      </h2>
      {earlier && <p className="earlier"><a href="#" onClick={(e) => { e.preventDefault(); onLatest?.(); }}>Back to the latest reply</a></p>}
      {MEMBERS.map((role) => {
        const st = status(role, crew, waiting);
        const mine = crew.assignments.filter((a) => a.role === role);
        const Icon = ICONS[role];
        return (
          <section key={role} className="member" data-state={st}>
            <header>
              <Icon className="role-icon" size={16} aria-hidden="true" />
              <strong>{role}</strong>
              {st !== "idle" && <span className="state" aria-hidden="true">{LABELS[st]}</span>}
              <Dot state={st} />
            </header>
            {role === "Lead" && <Calls calls={crew.leadCalls} />}
            {mine.map((a, n) => {
              const ast = assignmentStatus(a, mine, waiting);
              const headline = a.task.split("\n")[0].slice(0, 140);
              return ( // the current Assignment is open, finished ones folded
                <details key={a.id} className="assignment" data-state={ast} open={ast === "working" || ast === "waiting"}>
                  <summary><Dot state={ast} />
                    <span>{mine.length > 1 ? `Assignment ${n + 1}: ` : ""}{headline || "(no task)"}</span></summary>
                  {a.task.trim() !== headline && <div className="task"><Markdown text={a.task} /></div>}
                  <Received names={a.attachments} />
                  <Calls calls={a.calls} />
                  {a.status !== "working" && (
                    <details className="answer">
                      <summary>{a.status === "done" ? "Answer to the Lead" : `Answer (${a.status})`}</summary>
                      {a.answer ? <Markdown text={a.answer} /> : <p><em>(no answer)</em></p>}
                    </details>
                  )}
                </details>
              );
            })}
          </section>
        );
      })}
    </aside>
  );
}
