"""FastAPI application: Web API plus the built frontend."""
from __future__ import annotations

from pathlib import Path

import asyncio
import uuid
from collections.abc import Iterator
from typing import Any

from ag_ui.core import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .catalog import ProjectCatalog
from ag_ui.core import events as E

from .agui_bridge import AguiTranslator
from .assignments import AssignmentTracker
from .cad import CadAdapter, FreeCADAdapter
from .kicad import KiCadAdapter, KiCadCli
from .verify import Firmware, Verifier, load_verification
from .changeset import ChangeSet, git_status
from .config import Settings, load_settings
from .session import LlmFactory, Session, default_llm_factory, load_qa_report, make_session_flow, propose_memory
from .store import SessionRecord
from .scaffold import DraftRecord, ScaffoldWorkspace
from .workspace import ProjectWorkspace


def _sse(events: Iterator[Any], accept: str | None) -> StreamingResponse:
    encoder = EventEncoder(accept=accept)

    async def body():
        it = iter(events)
        sentinel = object()
        while (event := await asyncio.to_thread(next, it, sentinel)) is not sentinel:
            yield encoder.encode(event)

    return StreamingResponse(body(), media_type=encoder.get_content_type())


def _turn(s: Session, text: str, thread_id: str, run_id: str, llm_factory: LlmFactory) -> Iterator[Any]:
    tr = AguiTranslator(thread_id, run_id, answer_agent="Lead")
    track = AssignmentTracker(tr)
    yield from tr.start()
    try:
        stream = s.flow.stream_turn(text, session_id=thread_id)
        for frame in stream:
            yield from track.frame(frame)
        reply = stream.result
        yield from track.close("error")  # none should be left open by now
    except Exception as exc:
        yield from track.close("error")
        ChangeSet(s.ws).clear()
        s.record.save()
        s.record.append("user", text)
        yield from tr.error(f"{type(exc).__name__}: {exc}")
        return
    reply = reply if isinstance(reply, str) else str(reply)
    s.record.append("user", text)  # History is written without approval
    s.record.append("assistant", reply, crew=track.saved())
    try:
        if s.project_id is not None:
            propose_memory(s.ws, llm_factory, text, reply)
    except Exception:
        pass  # a failed summary never loses the turn
    cs = ChangeSet(s.ws)
    changes = cs.summary()
    if not changes:
        yield from tr.finish(reply)
        return
    if not tr.streamed_text:
        yield from tr.message(reply)
    s.interrupt_id = f"cs-{uuid.uuid4().hex[:12]}"
    yield from tr.interrupt(
        s.interrupt_id,
        f"Apply {len(changes)} file change(s) to the Project?",
        metadata={"changes": changes, "verification": load_verification(cs.dir),
                  "qa_report": load_qa_report(cs.dir), "choices": ["approved", "rejected"]},
    )


def _decide(s: Session, entry: dict, thread_id: str, run_id: str,
            on_applied: Any = None) -> list[Any]:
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

    def _build(rec: SessionRecord) -> Session:
        p = catalog.get(rec.project_id)
        ws = ProjectWorkspace(settings.projects_root / rec.project_id, settings.app_dir)
        flow = make_session_flow(ws, p.title if p else rec.project_id, llm_factory, rec.notes, rec.messages, cad=cad, kicad=kicad, verifier=verifier)
        return Session(rec, flow, ws)

    def _session(session_id: str) -> Session:
        """An open Session, or one restored from disk (e.g. after a restart)."""
        s = sessions.get(session_id)
        if s is None:
            for p in catalog.list_projects():
                rec = SessionRecord.load(settings.projects_root / p.id, session_id)
                if rec is not None:
                    s = sessions[session_id] = _build(rec)
                    break
        if s is None:
            raise HTTPException(404, "Session not found")
        return s

    def _view(s: Session) -> dict:
        out = s.record.summary() | {"messages": s.record.messages, "pending_approval": None}
        if s.interrupt_id and s.record.active:
            cs = ChangeSet(s.ws)
            out["pending_approval"] = {"id": s.interrupt_id, "changes": cs.summary(),
                                       "verification": load_verification(cs.dir),
                                       "qa_report": load_qa_report(cs.dir)}
        return out
    catalog = ProjectCatalog(settings.projects_root, settings.app_dir)
    app = FastAPI(title="Engineering Team")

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
        s = sessions[rec.id] = _build(rec)
        return _view(s)

    @app.post("/api/sessions", status_code=201)
    def create_new_project_session():
        """A Session with no Project yet: its first Change Set is the scaffold."""
        ws = ScaffoldWorkspace(settings.projects_root, settings.app_dir)
        rec = DraftRecord(uuid.uuid4().hex)
        flow = make_session_flow(ws, "", llm_factory, rec.notes, rec.messages, new_project=True, cad=cad, kicad=kicad)
        s = sessions[rec.id] = Session(rec, flow, ws)
        return _view(s)

    def _adopt(s: Session) -> dict | None:
        """After the scaffold is applied, the Session continues on the new Project."""
        ws = s.ws
        if not isinstance(ws, ScaffoldWorkspace) or not ws.folder or catalog.get(ws.folder) is None:
            return None
        ws.discard()
        root = settings.projects_root / ws.folder
        rec = SessionRecord.create(root, ws.folder, s.id)
        rec.data["notes"] = list(s.record.notes)
        for m in s.record.messages:
            rec.append(m["role"], m["content"], crew=m.get("crew"))
        sessions[s.id] = _build(rec)
        return {"project": catalog.get(ws.folder).to_dict()}

    @app.get("/api/projects/{project_id}/sessions")
    def list_sessions(project_id: str):
        if catalog.get(project_id) is None:
            raise HTTPException(404, "Project not found")
        return {"sessions": [r.summary() for r in SessionRecord.list(settings.projects_root / project_id)]}

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str):
        return _view(_session(session_id))

    @app.get("/api/cad/status")
    def cad_status():
        return cad.status()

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
                s.lock.release()
            return _sse(iter(events), request.headers.get("accept"))
        text = next((m.content for m in reversed(run.messages) if m.role == "user"), "")
        if not isinstance(text, str) or not text:
            raise HTTPException(422, "No user message.")
        if not s.lock.acquire(blocking=False):
            raise HTTPException(409, "A message is already running in this Session.")
        if s.interrupt_id:  # moving on without deciding rejects the open Change Set
            s.interrupt_id = None
            ChangeSet(s.ws).clear()
            s.notes.append("Note: the user did not approve your previous Change Set; it was discarded.")

        def turn():
            try:
                yield from _turn(s, text, run.thread_id, run.run_id, llm_factory)
            finally:
                s.record.save()
                s.lock.release()

        return _sse(turn(), request.headers.get("accept"))

    dist = settings.app_dir / "frontend" / "dist"
    if (dist / "index.html").is_file():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            f = (dist / path).resolve()
            if path and f.is_file() and dist.resolve() in f.parents:
                return FileResponse(f)
            return FileResponse(dist / "index.html")

    return app
