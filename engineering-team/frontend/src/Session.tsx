import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { HttpAgent } from "@ag-ui/client";
import { Plus, Upload, X } from "lucide-react";
import TopBar from "./TopBar";
import IconButton from "./IconButton";
import PastSessions, { type Summary } from "./PastSessions";
import { Banner, ToolBanner } from "./Banner";
import MessageBox from "./MessageBox";
import Welcome from "./Welcome";
import QuestionCard, { type Question } from "./QuestionCard";
import ChangeSetCard, { type Change, type ChangeSetItem, type GitFile, type Verification } from "./ChangeSetCard";
import { LeadReply, UserMessage } from "./Messages";
import { PendingChip } from "./AttachmentChip";
import { ACCEPT, MAX_PER_MESSAGE, attachmentUrl, kindOf, pastedName, refusal, upload, type Attachment, type Pending } from "./attachments";
import CrewPanel, { crewReducer, emptyCrew, fromSaved, type CrewState, type SavedCrew } from "./CrewPanel";

type Item =
  | { kind: "user" | "assistant"; id: string; text: string; at?: string; crew?: CrewState; stopped?: boolean; attachments?: Attachment[] }
  | { kind: "questions"; id: string; questions: Question[] }
  | ChangeSetItem;

type View = Summary & { messages: { role: string; content: string; at?: string; crew?: SavedCrew; stopped?: boolean; questions?: Question[]; attachments?: Attachment[] }[]; pending_approval: { id: string; changes: Change[]; verification?: Verification | null; qa_report?: string | null } | null;
  // A reply still running (e.g. the page was reloaded): its message, its text so far and its Assignments.
  replying: { content: string; attachments: Attachment[]; text: string; crew: SavedCrew | null } | null };

type ProjectRef = { id: string; title: string };

// What differs by kind of Session. A Workshop Session is the user and the Storekeeper: no Project,
// no Crew panel, no CAD or KiCad banners (the Storekeeper has no such tools) and no git status
// (.workshop/ is git-ignored). `title` and `placeholder` replace the Project's (or a Draft's).
type Kind = { answering: string; target: "Project" | "Workshop Profile"; crew: boolean; toolBanners: boolean; gitStatus: boolean;
  newSession: string; pastHeading?: string; title?: string; placeholder?: string };
const PROJECT_KIND: Kind = { answering: "Lead", target: "Project", crew: true, toolBanners: true, gitStatus: true,
  newSession: "New Session" };
const WORKSHOP_KIND: Kind = { answering: "Storekeeper", target: "Workshop Profile", crew: false, toolBanners: false,
  gitStatus: false, newSession: "New Workshop Session", pastHeading: "Workshop", title: "Workshop · Storekeeper",
  placeholder: "Message the Storekeeper" };
const kindOfSession = (workshop: boolean) => (workshop ? WORKSHOP_KIND : PROJECT_KIND);

// `project` is null for "Create new project": the Session (a Draft) starts without one and moves
// onto the new Project once its scaffold Change Set is approved. `resume` reopens the Session the
// page's address names (after a refresh), whichever Project it is on. `workshop` starts a new
// Workshop Session: the user and the Storekeeper, with no Project, no Crew panel and no git status.
export default function Session({ project: initial, resume, workshop: startWorkshop, onBack, onWorkshop }:
  { project: ProjectRef | null; resume?: string; workshop?: boolean; onBack: () => void; onWorkshop: () => void }) {
  const [project, setProject] = useState<ProjectRef | null>(initial);
  const [workshop, setWorkshop] = useState(!!startWorkshop); // a reopened Session learns it from the server
  const kind = kindOfSession(workshop);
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
  // Ticket 25: the message's Attachments (uploading or uploaded), why a file was refused, and the drop overlay.
  const [pending, setPending] = useState<Pending[]>([]);
  const [refused, setRefused] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);
  const dragDepth = useRef(0);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const uploading = pending.some((p) => !p.record);
  const sessionId = agentRef.current?.threadId;
  const latestReply = [...items].reverse().find((x) => x.kind === "assistant");
  const shown = picked ? items.find((x) => x.id === picked) : undefined;
  const open = items.find((x) => x.kind === "changes" && x.state === "open");
  const base = workshop ? "/api/workshop/sessions" : project ? `/api/projects/${encodeURIComponent(project.id)}/sessions` : null;
  const json = (r: Response) => (r.ok ? r.json() : Promise.reject(r.statusText));

  // A Draft ends when the user leaves it (back to the picker, or another Session): the server drops
  // it with its Attachments. A refresh doesn't leave it: the page's address reopens it.
  const draftRef = useRef<string | null>(null);
  const leaveDraft = () => {
    const id = draftRef.current;
    draftRef.current = null;
    if (id) fetch(`/api/sessions/${encodeURIComponent(id)}`, { method: "DELETE", keepalive: true }).catch(() => {});
  };
  // A reply still running when the Session was opened: check back until the server has saved it.
  const replyPoll = useRef<number | undefined>(undefined);
  const waitForReply = (id: string) => {
    window.clearTimeout(replyPoll.current);
    replyPoll.current = window.setTimeout(() => fetch(`/api/sessions/${id}`).then(json)
      .then((v: View) => { if (agentRef.current?.threadId === id) show(v); })
      .catch(() => waitForReply(id)), 2000);
  };
  useEffect(() => () => window.clearTimeout(replyPoll.current), []);

  useEffect(() => () => leaveDraft(), []);

  function show(v: View) {
    if (draftRef.current !== v.id) leaveDraft();
    if (v.project_id === null && !v.workshop) draftRef.current = v.id;
    setWorkshop(!!v.workshop);
    agentRef.current = new HttpAgent({ url: "/api/agent", threadId: v.id });
    showInAddress(v.id);
    if (v.project_id && v.project_id !== project?.id) // reopened from the address: name its Project
      fetch(`/api/projects/${encodeURIComponent(v.project_id)}`).then(json)
        .then((p: ProjectRef) => setProject({ id: p.id, title: p.title })).catch(() => {});
    setReadOnly(v.read_only);
    setCreated(v.created);
    const xs: Item[] = v.messages.flatMap((m, n): Item[] => [
      { kind: m.role === "user" ? "user" : "assistant", id: `h${n}`, text: m.content, at: m.at,
        crew: m.crew ? fromSaved(m.crew) : undefined, stopped: m.stopped, attachments: m.attachments },
      ...(m.questions?.length ? [{ kind: "questions" as const, id: `h${n}-q`, questions: m.questions }] : []),
    ]);
    if (v.replying) {
      xs.push({ kind: "user", id: "replying", text: v.replying.content, attachments: v.replying.attachments });
      if (v.replying.text) xs.push({ kind: "assistant", id: "replying-reply", text: v.replying.text });
    }
    if (v.pending_approval)
      xs.push({ kind: "changes", id: v.pending_approval.id, message: `Apply these file changes to the ${kindOfSession(!!v.workshop).target}?`, changes: v.pending_approval.changes, verification: v.pending_approval.verification, qa_report: v.pending_approval.qa_report, state: "open" });
    follow();
    setItems(xs);
    const last = [...xs].reverse().find((x) => x.kind === "assistant");
    const running = v.replying && { ...(v.replying.crew ? fromSaved(v.replying.crew) : emptyCrew), lead: "working" as const };
    setCrew(running || (last?.kind === "assistant" && last.crew) || emptyCrew);
    window.clearTimeout(replyPoll.current);
    setBusy(!!v.replying); // the send button is Stop until the reply is saved
    if (v.replying) waitForReply(v.id);
    else setStopping(false);
    setPicked(null);
    setPending([]);
    setRefused([]);
    const list = v.workshop ? "/api/workshop/sessions" : v.project_id ? `/api/projects/${encodeURIComponent(v.project_id)}/sessions` : null;
    if (list) fetch(list).then(json).then((d) => setPast(d.sessions)).catch(() => {});
  }
  const reopen = (id: string) => fetch(`/api/sessions/${id}`).then(json).then(show).catch((e) => setError(String(e)));
  const create = () => fetch(base ?? "/api/sessions", { method: "POST" }).then(json).then(show).catch((e) => setError(String(e)));

  useEffect(() => {
    // Reopen the Session the address names; else continue the Project's active Session if there
    // is one, else start a new one.
    if (resume) {
      fetch(`/api/sessions/${encodeURIComponent(resume)}`).then(json).then(show).catch(onBack); // e.g. a Draft the app dropped on restart
      return;
    }
    if (!base || workshop) { create(); return; }
    fetch(base).then(json)
      .then((d: { sessions: Summary[] }) => {
        const active = d.sessions.find((x) => x.active);
        return active ? reopen(active.id) : create();
      })
      .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initial?.id, resume]);

  // Past Sessions, once the Project is known (a reopened Session learns it from the server).
  useEffect(() => {
    if (base) fetch(base).then(json).then((d) => setPast(d.sessions)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [project?.id, workshop]);

  // The page follows the conversation down while the user is at the bottom; scrolled up to read,
  // it stays put until they send a message (or open a Session, which shows the latest message).
  const following = useRef(true);
  const follow = () => { following.current = true; };
  useEffect(() => {
    const onScroll = () => {
      const el = document.documentElement;
      following.current = el.scrollHeight - (window.scrollY + window.innerHeight) < 80;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  useLayoutEffect(() => {
    if (following.current) window.scrollTo(0, document.documentElement.scrollHeight);
  }, [items]);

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
                draftRef.current = null; // the draft became the new Project's Session
                setProject(p);
                fetch(`/api/projects/${encodeURIComponent(p.id)}/sessions`).then(json).then((d) => setPast(d.sessions)).catch(() => {});
              }
            }
            if (event.name === "change_set_applied")
              upsert({ ...card, state: "applied", uncommitted: !kind.gitStatus ? undefined : (event.value as { git_status: { files: GitFile[] } }).git_status.files });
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

  // Check and upload dropped or picked files; each shows as a chip, with a spinner until it is stored.
  function attach(files: File[]) {
    const sid = agentRef.current?.threadId;
    if (!sid || open || readOnly) return;
    const why: string[] = [];
    const ok: { file: File; key: string }[] = [];
    for (const file of files) {
      const r = refusal(file, pending.length + ok.length);
      if (r) why.push(r);
      else ok.push({ file, key: crypto.randomUUID() });
    }
    setRefused(why);
    if (!ok.length) return;
    setPending((ps) => [...ps, ...ok.map(({ file, key }) => ({ key, name: file.name, size: file.size, kind: kindOf(file.name)! }))]);
    for (const { file, key } of ok)
      upload(sid, file)
        .then((record) => setPending((ps) => ps.map((p) => (p.key === key
          ? { ...p, record, thumb: record.kind === "image" ? attachmentUrl(sid, record.id) : undefined } : p))))
        .catch((e: Error) => {
          setPending((ps) => ps.filter((p) => p.key !== key));
          setRefused((rs) => [...rs, e.message]);
        });
  }

  const hasFiles = (e: React.DragEvent) => [...e.dataTransfer.types].includes("Files");
  const dropHandlers = {
    onDragEnter: (e: React.DragEvent) => {
      if (!hasFiles(e) || open || readOnly) return;
      e.preventDefault();
      dragDepth.current += 1;
      setDragging(true);
    },
    onDragOver: (e: React.DragEvent) => { if (hasFiles(e) && !open && !readOnly) e.preventDefault(); },
    onDragLeave: (e: React.DragEvent) => {
      if (!hasFiles(e)) return;
      dragDepth.current = Math.max(0, dragDepth.current - 1);
      if (dragDepth.current === 0) setDragging(false);
    },
    onDrop: (e: React.DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      dragDepth.current = 0;
      setDragging(false);
      attach([...e.dataTransfer.files]);
    },
  };

  async function send(typed?: string) {
    const agent = agentRef.current;
    const text = (typed ?? input).trim();
    // A typed message (e.g. "Use suggested defaults") goes without the pending Attachments.
    const attachments = typed === undefined ? pending.flatMap((p) => (p.record ? [p.record] : [])) : [];
    if (!agent || !(text || attachments.length) || busy || open || readOnly) return;
    if (typed === undefined && uploading) return;
    const id = crypto.randomUUID();
    if (typed === undefined) { setInput(""); setPending([]); setRefused([]); }
    setError(null);
    setBusy(true);
    setCrew({ ...emptyCrew, lead: "working" });
    setPicked(null);
    replyId.current = null;
    follow();
    upsert({ kind: "user", id, text, attachments });
    agent.addMessage({ id, role: "user", content: text });
    try {
      await agent.runAgent(
        { forwardedProps: { attachments: attachments.map((a) => a.id) } },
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
                : [...xs, { kind: "assistant", id: event.messageId, text: event.delta, at: new Date().toISOString() }],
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
                  : [...xs, { kind: "assistant", id: rid, text: note, stopped: true, at: new Date().toISOString() }],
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
    <TopBar project={kind.title ?? project?.title ?? "New project"} onHome={onBack} onWorkshop={onWorkshop}
      date={created ? shortDate(created) : undefined} dateTitle={created ?? undefined}
      actions={(project || workshop) && (
        <>
          <IconButton label={kind.newSession} onClick={create} disabled={busy}><Plus size={18} aria-hidden="true" /></IconButton>
          <PastSessions sessions={past} current={sessionId} onPick={reopen} heading={kind.pastHeading} />
        </>
      )} />
    {kind.toolBanners && <ToolBanner tool="cad" />}
    {kind.toolBanners && <ToolBanner tool="kicad" />}
    <ToolBanner tool="files" />
    {readOnly && <Banner tone="info">Read-only: another Session is active on this Project.</Banner>}
    <main className="container session">
      <div className={`session-body${kind.crew ? "" : " no-crew"}`}>
      <div className="conversation" {...dropHandlers}>
      <div className="chat">
        {items.length === 0 && created && !readOnly && (
          <Welcome project={project?.title ?? null} workshop={workshop} onPick={(t) => {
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
            <ChangeSetCard key={it.id} card={it} target={kind.target} sessionId={sessionId} readOnly={readOnly} busy={busy}
              reason={reason} onReason={setReason} onDecide={(d) => decide(it, d)} />
          ) : it.kind === "user" ? (
            <UserMessage key={it.id} text={it.text} attachments={it.attachments}
              attachmentUrl={sessionId ? (aid) => attachmentUrl(sessionId, aid) : undefined} />
          ) : (
            <LeadReply key={it.id} text={it.text} at={it.at} stopped={it.stopped}
              by={kind.answering}
              extra={kind.crew && it.crew && it.id !== latestReply?.id && (
                <> · <a href="#" className={`specialists${picked === it.id ? " shown" : ""}`}
                  onClick={(e) => { e.preventDefault(); setPicked(it.id); }}>Specialists</a></>
              )} />
          ),
        )}
        {error && <p className="error">{error}</p>}
      </div>
      <div className="message-dock">
        {refused.length > 0 && !open && !readOnly && (
          <div className="attach-refused" role="alert">
            <ul>{refused.map((r, n) => <li key={n}>{r}</li>)}</ul>
            <button type="button" className="att-remove" aria-label="Dismiss" onClick={() => setRefused([])}><X size={14} aria-hidden="true" /></button>
          </div>
        )}
        <input ref={fileRef} type="file" multiple accept={ACCEPT} hidden
          onChange={(e) => { attach([...(e.target.files ?? [])]); e.target.value = ""; }} />
        <MessageBox value={input} onChange={setInput} onSend={() => send()} onStop={stop} inputRef={inputRef}
          onAttach={() => fileRef.current?.click()}
          onPaste={(files) => attach(files.map((f) => {
            const name = pastedName(f);
            return name === f.name ? f : new File([f], name, { type: f.type });
          }))}
          above={pending.length > 0 && (
            <div className="pending-attachments">
              {pending.map((p) => <PendingChip key={p.key} name={p.name} size={p.size} kind={p.kind} uploading={!p.record}
                thumb={p.thumb}
                onRemove={() => setPending((ps) => ps.filter((x) => x.key !== p.key))} />)}
            </div>
          )}
          count={pending.length ? `${pending.length} of ${MAX_PER_MESSAGE} Attachments` : undefined}
          canSend={(!!input.trim() || pending.length > 0) && !uploading && !busy && !open && !readOnly} busy={busy && !open} stopping={stopping}
          locked={open ? "Approve or reject the Change Set above to continue." : readOnly ? "Read-only: another Session is active on this Project." : null}
          placeholder={kind.placeholder ?? (project ? "Message the Lead" : "Describe the device you want to build")} />
      </div>
      {dragging && (
        <div className="drop-overlay" aria-hidden="true">
          <div className="drop-label">
            <Upload size={34} strokeWidth={1.8} />
            <strong>Drop to attach</strong>
            <span>Images, PDFs and text or code files · up to 20 MB each</span>
          </div>
        </div>
      )}
      </div>
      {kind.crew && <CrewPanel crew={shown?.kind === "assistant" && shown.crew ? shown.crew : crew} earlier={!!shown}
        onLatest={() => setPicked(null)} waiting={shown ? [] : waitingOn(items)} />}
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

// The open Session goes in the page's address, so a refresh reopens it. Opening one from the
// picker adds a history entry (the browser's Back returns to the picker); switching replaces it.
export const SESSION_HASH = /^#\/session\/([0-9a-f]+)$/;
function showInAddress(id: string) {
  const hash = `#/session/${id}`;
  if (location.hash === hash) return;
  if (SESSION_HASH.test(location.hash)) history.replaceState(null, "", hash);
  else history.pushState(null, "", hash);
}
