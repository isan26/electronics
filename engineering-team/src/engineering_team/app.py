"""FastAPI application: Web API plus the built frontend."""
from __future__ import annotations

from pathlib import Path

import asyncio
import json
import queue
import threading
import uuid
from collections.abc import Iterator
from contextlib import asynccontextmanager
from typing import Any

from ag_ui.core import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .attachments import (ATTACHMENTS, AttachmentRefused, AttachmentStore, is_text, native_files_available,
                          read_limited)
from .catalog import ProjectCatalog
from ag_ui.core import events as E

from .agui_bridge import AguiTranslator
from .assignments import AssignmentTracker
from .cad import CadAdapter, FreeCADAdapter
from .kicad import KiCadAdapter, KiCadCli
from .verify import Firmware, Verifier, load_verification
from .changeset import ChangeSet, git_status
from .config import Settings, load_settings
from .session import STOPPED_NOTE, LlmFactory, Session, default_llm_factory, load_qa_report, make_session_flow, propose_memory
from .store import SessionRecord
from .inventory import ensure_inventory, read_inventory
from .workspace import ensure_workshop_profile, read_workshop_profile
from .questions import ReplyQuestions, close_questions
from .scaffold import DraftRecord, ScaffoldWorkspace, sweep_draft_attachments
from .workspace import ProjectWorkspace
from .workshop import WorkshopRecord, WorkshopWorkspace


ATTACHMENTS_ONLY = "(The user sent Attachments without a message.)"  # the Lead's text for such a message
DRAIN_WAIT = 120.0  # seconds a new message waits for a stopped reply's in-flight call


def _sse(events: Iterator[Any], accept: str | None) -> StreamingResponse:
    """Stream the events. They are produced on their own thread, to the end, even when the client
    goes away (e.g. the page is reloaded mid-reply): the reply still finishes and is saved."""
    encoder = EventEncoder(accept=accept)
    q: queue.Queue = queue.Queue()
    end = object()

    def produce() -> None:
        try:
            for event in events:
                q.put(event)
        finally:
            q.put(end)

    async def body():
        threading.Thread(target=produce, daemon=True).start()
        while (event := await asyncio.to_thread(q.get)) is not end:
            yield encoder.encode(event)

    return StreamingResponse(body(), media_type=encoder.get_content_type())


class _Run:
    """One reply's lifetime: the thread running its Flow, and whether the user stopped it."""

    def __init__(self) -> None:
        self.pump: threading.Thread | None = None
        self.stopped = False


def _pump(stream: Any, q: queue.Queue) -> None:
    """Drive the Flow's frame stream on its own thread, so Stop can end the AG-UI stream
    while a call that is already running (e.g. FreeCAD) finishes in the background."""
    try:
        for frame in stream:
            q.put(("frame", frame))
        q.put(("done", stream.result))
    except BaseException as exc:  # noqa: BLE001 - handed to the reply
        q.put(("error", exc))


def _turn(s: Session, text: str, thread_id: str, run_id: str, llm_factory: LlmFactory,
          run: _Run | None = None, attachments: list[dict] | None = None) -> Iterator[Any]:
    run = run or _Run()
    attachments = attachments or []
    s.attachments.current[:] = attachments  # the Lead's prompt includes them (see make_session_flow)
    tr = AguiTranslator(thread_id, run_id, answer_agent=s.answering)
    track = AssignmentTracker(tr, stopped=s.cancel.is_set, attachments=s.attachments, answering=s.answering)
    s.progress = lambda: {"text": tr.streamed_text, "crew": track.saved()}  # shown on reopen, mid-reply

    def save_user_message() -> None:  # History is written without approval (and saves the record)
        s.record.append("user", text, attachments=attachments)

    yield from tr.start()
    kind: str | None = None
    value: Any = None
    try:
        q: queue.Queue = queue.Queue()
        run.pump = threading.Thread(target=_pump, args=(s.flow.stream_turn(text or ATTACHMENTS_ONLY, session_id=thread_id), q),
                                    daemon=True)
        run.pump.start()
        while not s.cancel.is_set():
            try:
                kind, value = q.get(timeout=0.05)
            except queue.Empty:
                continue
            if kind != "frame":
                break
            yield from track.frame(value)
    except Exception as exc:
        kind, value = "error", exc
    run.stopped = s.cancel.is_set()
    s.running = False  # from here on, Stop is a no-op
    if run.stopped:  # the Flow may still be finishing an in-flight call; see _end_reply
        yield from track.close("stopped")
        if not s.interrupt_id:  # discard this reply's staging now (and again once the Flow has ended)
            ChangeSet(s.ws).clear()
        partial = tr.streamed_text.strip()
        save_user_message()
        s.record.append("assistant", (partial + "\n\n" if partial else "") + f"[{STOPPED_NOTE}]",
                        crew=track.saved(), stopped=True)
        yield E.CustomEvent(name="reply_stopped", value={"message": STOPPED_NOTE})
        yield from tr.stopped()
        return
    if kind == "error":
        exc = value
        yield from track.close("error")
        ChangeSet(s.ws).clear()
        s.record.save()
        save_user_message()
        yield from tr.error(f"{type(exc).__name__}: {exc}")
        return
    reply = value
    yield from track.close("error")  # none should be left open by now
    reply = reply if isinstance(reply, str) else str(reply)
    questions = s.questions.items()
    # Open Questions the Lead raised again stay open; the others are closed by this message.
    still_open, answered = close_questions(s.record.open_questions, questions, text)
    s.record.open_questions[:] = still_open
    s.record.answered_questions.extend(answered)
    save_user_message()
    s.record.append("assistant", reply, crew=track.saved(), questions=questions)
    try:
        if s.project_id is not None:
            propose_memory(s.ws, llm_factory, text, reply, answered=answered)
    except Exception:
        pass  # a failed summary never loses the turn
    cs = ChangeSet(s.ws)
    changes = cs.summary()
    if questions:  # the Question card follows the reply text
        if not tr.streamed_text:
            yield from tr.message(reply)
            tr.streamed_text = reply
        yield E.CustomEvent(name="questions", value={"questions": questions})
    if not changes:
        yield from tr.finish(reply)
        return
    if not tr.streamed_text:
        yield from tr.message(reply)
    s.interrupt_id = f"cs-{uuid.uuid4().hex[:12]}"
    yield from tr.interrupt(
        s.interrupt_id,
        f"Apply {len(changes)} file change(s) to the {s.change_set_target}?",
        metadata={"changes": changes, "verification": load_verification(cs.dir),
                  "qa_report": load_qa_report(cs.dir), "choices": ["approved", "rejected"]},
    )


def _end_reply(s: Session, run: _Run) -> None:
    """Release the Session once the reply's Flow has ended. A stopped reply's staging is
    discarded: a reply only starts with no open Change Set, so all of it is this reply's."""
    s.running = False
    if run.pump is not None and run.pump.is_alive():  # stopped, or the client went away, mid-call
        s.cancel.set()  # nothing new starts; the in-flight call finishes
        run.stopped = True
        s.draining = True
        run.pump.join()
    if run.stopped and not s.interrupt_id:
        ChangeSet(s.ws).clear()
    s.record.save()
    s.draining = False
    s.replying = s.progress = None
    s.release()


def _replying(s: Session) -> dict | None:
    """The reply still running, as reopening the Session shows it: the user's message, the
    reply's text so far and its Assignments. None once the reply is saved."""
    replying, progress = s.replying, s.progress
    if replying is None:
        return None
    if progress is None:
        return replying | {"text": "", "crew": None}
    try:  # a copy, as the reply's thread may be adding to it
        return replying | json.loads(json.dumps(progress()))
    except RuntimeError:
        return replying | {"text": "", "crew": None}


def _decide(s: Session, entry: dict, thread_id: str, run_id: str, on_applied: Any = None) -> list[Any]:
    tr = AguiTranslator(thread_id, run_id)
    out = tr.start()
    payload = entry.get("payload") or {}
    cs = ChangeSet(s.ws)
    if entry.get("status") == "resolved" and payload.get("decision") == "approved":
        try:
            files = cs.apply()
        except Exception as exc:
            cs.clear()
            return out + tr.error(f"Nothing was applied: {type(exc).__name__}: {exc}")
        value = {"files": files, "git_status": git_status(s.ws.root)}
        if on_applied:
            value |= on_applied(s) or {}
        out.append(E.CustomEvent(name="change_set_applied", value=value))
        return out + tr.finish()
    reason = str(payload.get("reason") or "").strip()
    cs.clear()
    s.notes.append("Note: the user rejected your previous Change Set; nothing was applied."
                   + (f" Their reason: {reason}" if reason else ""))
    out.append(E.CustomEvent(name="change_set_rejected", value={"reason": reason}))
    return out + tr.finish()


def create_app(settings: Settings | None = None, llm_factory: LlmFactory | None = None,
               cad: CadAdapter | None = None, kicad: CadAdapter | None = None,
               kicad_cli: KiCadCli | None = None, firmware: Firmware | None = None) -> FastAPI:
    settings = settings or load_settings()
    cad = cad if cad is not None else FreeCADAdapter()
    kicad = kicad if kicad is not None else KiCadAdapter()
    kicad_cli = kicad_cli or KiCadCli()
    verifier = Verifier(kicad_cli, firmware or Firmware())
    llm_factory = llm_factory or default_llm_factory
    sessions: dict[str, Session] = {}

    def _open(rec: SessionRecord | DraftRecord, ws: ProjectWorkspace, attachments_dir: Path, title: str,
              **flow_options: Any) -> Session:
        cancel, questions = threading.Event(), ReplyQuestions()
        store = AttachmentStore(attachments_dir, rec.messages)
        flow = make_session_flow(ws, title, llm_factory, rec.notes, rec.messages, attachments=store, cad=cad,
                                 kicad=kicad, cancel=cancel, questions=questions,
                                 open_questions=rec.open_questions, **flow_options)
        sessions[rec.id] = Session(rec, flow, ws, store, cancel, questions)
        return sessions[rec.id]

    def _build(rec: SessionRecord) -> Session:
        p = catalog.get(rec.project_id)
        ws = ProjectWorkspace(settings.projects_root / rec.project_id, settings.app_dir)
        return _open(rec, ws, ws.root / ATTACHMENTS / rec.id, p.title if p else rec.project_id, verifier=verifier)

    def _build_workshop(rec: WorkshopRecord) -> Session:
        ws = WorkshopWorkspace(settings.app_dir, rec.id)
        return _open(rec, ws, ws.attachments_dir, "", workshop=True)

    def _session(session_id: str) -> Session:
        """An open Session, or one restored from disk (e.g. after a restart)."""
        s = sessions.get(session_id)
        if s is None and (rec := WorkshopRecord.load(settings.app_dir, session_id)) is not None:
            s = _build_workshop(rec)
        if s is None:
            for p in catalog.list_projects():
                rec = SessionRecord.load(settings.projects_root / p.id, session_id)
                if rec is not None:
                    s = _build(rec)
                    break
        if s is None:
            raise HTTPException(404, "Session not found")
        return s

    def _view(s: Session) -> dict:
        out = s.record.summary() | {"messages": s.record.messages, "pending_approval": None,
                                    "open_questions": s.record.open_questions, "replying": _replying(s)}
        if s.interrupt_id and s.record.active:
            cs = ChangeSet(s.ws)
            out["pending_approval"] = {"id": s.interrupt_id, "changes": cs.summary(),
                                       "verification": load_verification(cs.dir),
                                       "qa_report": load_qa_report(cs.dir)}
        return out
    catalog = ProjectCatalog(settings.projects_root, settings.app_dir)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        sweep_draft_attachments()  # left behind by a draft of an app that was killed
        yield
        # Drafts still without a Project when the app stops end with it.
        for s in list(sessions.values()):
            if s.is_draft:
                s.end_draft()

    app = FastAPI(title="Engineering Team", lifespan=lifespan)
    ensure_workshop_profile(settings.app_dir)  # from the templates, on first start only
    ensure_inventory(settings.app_dir)

    @app.get("/api/workshop")
    def workshop():
        """The Workshop Profile and its Inventory, read-only (they change only through an approved Change Set).
        `inventory_error` says why an inventory.csv that does not parse shows no Items (None when it parses)."""
        items, error = read_inventory(settings.app_dir)
        return {"markdown": read_workshop_profile(settings.app_dir), "inventory": items, "inventory_error": error}

    @app.get("/api/projects")
    def list_projects(page: int = 1):
        return catalog.page(page)

    @app.get("/api/projects/{project_id}")
    def get_project(project_id: str):
        p = catalog.get(project_id)
        if p is None:
            raise HTTPException(404, "Project not found")
        return p.to_dict()

    @app.post("/api/projects/{project_id}/sessions", status_code=201)
    def create_session(project_id: str):
        p = catalog.get(project_id)
        if p is None:
            raise HTTPException(404, "Project not found")
        root = settings.projects_root / project_id
        # The new Session becomes the Project's active one; earlier ones turn read-only.
        rec = SessionRecord.create(root, project_id, uuid.uuid4().hex)
        ChangeSet(ProjectWorkspace(root, settings.app_dir)).clear()  # starts with an empty Change Set
        return _view(_build(rec))

    @app.post("/api/sessions", status_code=201)
    def create_new_project_session():
        """A Session with no Project yet: its first Change Set is the scaffold."""
        ws = ScaffoldWorkspace(settings.projects_root, settings.app_dir)
        # Until the Project exists, its Attachments live in the draft's temporary area (moved into the
        # Project by _adopt, dropped when the draft ends: see Session.end_draft).
        return _view(_open(DraftRecord(uuid.uuid4().hex), ws, ws.attachments_dir, "", new_project=True))

    @app.post("/api/workshop/sessions", status_code=201)
    def create_workshop_session():
        """A Workshop Session: the user and the Storekeeper, with no Project."""
        return _view(_build_workshop(WorkshopRecord.create(settings.app_dir, uuid.uuid4().hex)))

    @app.get("/api/workshop/sessions")
    def list_workshop_sessions():
        return {"sessions": [r.summary() for r in WorkshopRecord.list(settings.app_dir)]}

    def _adopt(s: Session) -> dict | None:
        """After the scaffold is applied, the Session continues on the new Project."""
        ws = s.ws
        if not isinstance(ws, ScaffoldWorkspace) or not ws.folder or catalog.get(ws.folder) is None:
            return None
        root = settings.projects_root / ws.folder
        ws.adopt_attachments(root / ATTACHMENTS / s.id)  # where _build's store looks for them
        ws.discard()
        rec = SessionRecord.create(root, ws.folder, s.id)
        rec.data["notes"] = list(s.record.notes)
        rec.open_questions[:] = s.record.open_questions  # still waiting for the user's answer
        rec.answered_questions[:] = s.record.answered_questions
        for m in s.record.messages:
            rec.append(**m)
        _build(rec)
        return {"project": catalog.get(ws.folder).to_dict()}

    @app.get("/api/projects/{project_id}/sessions")
    def list_sessions(project_id: str):
        if catalog.get(project_id) is None:
            raise HTTPException(404, "Project not found")
        return {"sessions": [r.summary() for r in SessionRecord.list(settings.projects_root / project_id)]}

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str):
        return _view(_session(session_id))

    @app.delete("/api/sessions/{session_id}", status_code=204)
    def leave_draft(session_id: str):
        """The user left a new-Project draft (for the picker, a new Session or another one): it ends,
        with its staged scaffold and Attachments. A Workshop Session is deleted, with its Attachments
        and any pending Change Set (409 while a reply is running). A Session with a Project is kept (409)."""
        s = _session(session_id)
        if s.is_workshop:
            if not s.lock.acquire(blocking=False):
                raise HTTPException(409, "A message is running in this Session: stop it first.")
            try:
                sessions.pop(session_id, None)
                s.ws.discard()
                s.record.delete()
            finally:
                s.lock.release()
            return Response(status_code=204)
        if not s.is_draft:
            raise HTTPException(409, "Only a draft Session without a Project can be dropped.")
        del sessions[session_id]
        s.end_draft()
        return Response(status_code=204)

    @app.get("/api/cad/status")
    def cad_status():
        return cad.status()

    @app.get("/api/attachments/status")
    def attachments_status():
        """Whether PDFs and images reach the Crew natively (crewai's file-processing extra)."""
        if native_files_available():
            return {"available": True, "message": "PDFs and images are passed to Claude natively."}
        return {"available": False, "message": "crewai's file-processing extra (crewai-files) isn't installed: "
                "PDFs are passed as extracted text and images by name only. Run `uv sync` to install it."}

    @app.get("/api/kicad/status")
    def kicad_status():
        return kicad.status()

    def _staged(session_id: str, path: str) -> tuple[ChangeSet, Path]:
        cs = ChangeSet(_session(session_id).ws)
        if path not in cs.entries():
            raise HTTPException(404, "Not in the Change Set")
        f = (cs.files_dir / path).resolve()
        if cs.files_dir.resolve() not in f.parents or not f.is_file():
            raise HTTPException(404, "Not in the Change Set")
        return cs, f

    @app.get("/api/sessions/{session_id}/staged/{path:path}")
    def staged_file(session_id: str, path: str):
        """A file of the open Change Set (e.g. an STL for the viewer)."""
        return FileResponse(_staged(session_id, path)[1])

    @app.get("/api/sessions/{session_id}/preview/{path:path}")
    def kicad_preview(session_id: str, path: str):
        """An SVG image of a staged schematic or PCB, rendered with kicad-cli."""
        cs, f = _staged(session_id, path)
        if not kicad_cli.binary():
            raise HTTPException(404, "Preview unavailable: kicad-cli not found (install KiCad 9 or set KICAD_CLI).")
        svg = kicad_cli.export_svg(f, cs.dir / "previews" / Path(path).parent)  # outside staged files
        if svg is None:
            raise HTTPException(404, "Preview unavailable: kicad-cli could not export this file.")
        return FileResponse(svg, media_type="image/svg+xml")

    @app.post("/api/sessions/{session_id}/attachments", status_code=201)
    async def upload_attachment(session_id: str, file: UploadFile):
        """Store one file as an Attachment of the Session and return its record. It is sent with a
        message by id (in the run input's forwardedProps.attachments)."""
        s = _session(session_id)
        if not s.record.active:
            raise HTTPException(409, "This Session is read-only: another Session is active on the Project.")
        name = file.filename or "attachment"
        try:
            data = await asyncio.to_thread(read_limited, file.file, name)
            return s.attachments.add(name, data)
        except AttachmentRefused as exc:
            raise HTTPException(exc.status, str(exc)) from None

    @app.get("/api/sessions/{session_id}/attachments/{attachment_id}")
    def read_attachment(session_id: str, attachment_id: str):
        """An Attachment of this Session: images and PDFs inline, everything else as plain text."""
        store = _session(session_id).attachments
        rec = store.get(attachment_id)
        if rec is None or not store.path(rec).is_file():
            raise HTTPException(404, "Attachment not found")
        headers = {"X-Content-Type-Options": "nosniff"}
        if not is_text(rec):  # PNG/JPEG/WebP/GIF or PDF, checked when it was stored
            media = rec["media_type"]
        else:  # never rendered as HTML, even if opened directly (a sandbox would block the PDF viewer)
            media = "text/plain; charset=utf-8"
            headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
        return FileResponse(store.path(rec), media_type=media, content_disposition_type="inline",
                            filename=rec["name"], headers=headers)

    @app.get("/api/sessions/{session_id}/git-status")
    def session_git_status(session_id: str):
        return git_status(_session(session_id).ws.root)

    @app.post("/api/agent")
    async def agent(request: Request):
        """AG-UI endpoint: threadId is the Session id."""
        run = RunAgentInput.model_validate(await request.json())
        s = _session(run.thread_id)
        if not s.record.active:
            raise HTTPException(409, "This Session is read-only: another Session is active on the Project.")
        if run.resume:
            entry = run.resume[0].model_dump()
            if not s.interrupt_id or entry.get("interrupt_id") != s.interrupt_id:
                raise HTTPException(409, "No such open approval.")
            if not s.lock.acquire(blocking=False):
                raise HTTPException(409, "A message is already running in this Session.")
            try:
                s.interrupt_id = None
                events = _decide(s, entry, run.thread_id, run.run_id, _adopt)
                s.record.save()
            finally:
                s.release()
            return _sse(iter(events), request.headers.get("accept"))
        text = next((m.content for m in reversed(run.messages) if m.role == "user"), None)
        props = run.forwarded_props if isinstance(run.forwarded_props, dict) else {}
        try:  # the message's Attachments, by id (the content stays a plain string)
            attachments = s.attachments.resolve(props.get("attachments"))
        except AttachmentRefused as exc:
            raise HTTPException(exc.status, str(exc)) from None
        if not isinstance(text, str) or not (text or attachments):
            raise HTTPException(422, "No user message.")
        if not s.lock.acquire(blocking=False):
            # A stopped reply may still be finishing its in-flight call: wait for it, briefly.
            if not (s.draining and await asyncio.to_thread(s.lock.acquire, True, DRAIN_WAIT)):
                raise HTTPException(409, "A message is already running in this Session.")
        s.cancel.clear()
        s.running = True
        s.replying = {"content": text, "attachments": attachments}  # shown on reopen until it is saved
        if s.interrupt_id:  # moving on without deciding rejects the open Change Set
            s.interrupt_id = None
            ChangeSet(s.ws).clear()
            s.notes.append("Note: the user did not approve your previous Change Set; it was discarded.")

        def turn():
            reply = _Run()
            try:
                yield from _turn(s, text, run.thread_id, run.run_id, llm_factory, reply, attachments)
            finally:
                if reply.pump is not None and reply.pump.is_alive():
                    threading.Thread(target=_end_reply, args=(s, reply), daemon=True).start()
                else:
                    _end_reply(s, reply)

        return _sse(turn(), request.headers.get("accept"))

    @app.post("/api/sessions/{session_id}/stop")
    def stop(session_id: str):
        """Stop the running reply: no new tool, model or Specialist call starts. A no-op when
        nothing is running (an open Change Set from an earlier reply is left alone)."""
        s = _session(session_id)
        if not s.running:
            return {"stopping": False}
        s.cancel.set()
        return {"stopping": True}

    dist = settings.app_dir / "frontend" / "dist"
    if (dist / "index.html").is_file():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            f = (dist / path).resolve()
            if path and f.is_file() and dist.resolve() in f.parents:
                return FileResponse(f)
            # index.html names the hashed bundle: the browser must revalidate it on every load, or a
            # rebuilt frontend stays hidden behind a cached page.
            return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})

    return app
