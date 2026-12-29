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
from .changeset import ChangeSet, git_status
from .config import Settings, load_settings
from .session import LlmFactory, Session, default_llm_factory, make_session_flow
from .workspace import ProjectWorkspace


def _sse(events: Iterator[Any], accept: str | None) -> StreamingResponse:
    encoder = EventEncoder(accept=accept)

    async def body():
        it = iter(events)
        sentinel = object()
        while (event := await asyncio.to_thread(next, it, sentinel)) is not sentinel:
            yield encoder.encode(event)

    return StreamingResponse(body(), media_type=encoder.get_content_type())


def _turn(s: Session, text: str, thread_id: str, run_id: str) -> Iterator[Any]:
    tr = AguiTranslator(thread_id, run_id, answer_agent="Lead")
    yield from tr.start()
    try:
        stream = s.flow.stream_turn(text, session_id=thread_id)
        for frame in stream:
            yield from tr.frame(frame)
        reply = stream.result
    except Exception as exc:
        ChangeSet(s.ws).clear()
        yield from tr.error(f"{type(exc).__name__}: {exc}")
        return
    reply = reply if isinstance(reply, str) else str(reply)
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
        metadata={"changes": changes, "choices": ["approved", "rejected"]},
    )


def _decide(s: Session, entry: dict, thread_id: str, run_id: str) -> list[Any]:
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
        out.append(E.CustomEvent(name="change_set_applied",
                                 value={"files": files, "git_status": git_status(s.ws.root)}))
        return out + tr.finish()
    reason = str(payload.get("reason") or "").strip()
    cs.clear()
    s.notes.append("Note: the user rejected your previous Change Set; nothing was applied."
                   + (f" Their reason: {reason}" if reason else ""))
    out.append(E.CustomEvent(name="change_set_rejected", value={"reason": reason}))
    return out + tr.finish()


def create_app(settings: Settings | None = None, llm_factory: LlmFactory | None = None) -> FastAPI:
    settings = settings or load_settings()
    llm_factory = llm_factory or default_llm_factory
    sessions: dict[str, Session] = {}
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
        ws = ProjectWorkspace(settings.projects_root / project_id, settings.app_dir)
        notes: list[str] = []
        s = Session(project_id, make_session_flow(ws, p.title, llm_factory, notes))
        s.notes, s.ws = notes, ws
        ChangeSet(ws).clear()  # a new Session starts with an empty Change Set
        sessions[s.id] = s
        return {"id": s.id, "project_id": project_id}

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str):
        s = sessions.get(session_id)
        if s is None:
            raise HTTPException(404, "Session not found")
        return {"id": s.id, "project_id": s.project_id}

    @app.get("/api/sessions/{session_id}/git-status")
    def session_git_status(session_id: str):
        s = sessions.get(session_id)
        if s is None:
            raise HTTPException(404, "Session not found")
        return git_status(s.ws.root)

    @app.post("/api/agent")
    async def agent(request: Request):
        """AG-UI endpoint: threadId is the Session id."""
        run = RunAgentInput.model_validate(await request.json())
        s = sessions.get(run.thread_id)
        if s is None:
            raise HTTPException(404, "Session not found")
        if run.resume:
            entry = run.resume[0].model_dump()
            if not s.interrupt_id or entry.get("interrupt_id") != s.interrupt_id:
                raise HTTPException(409, "No such open approval.")
            if not s.lock.acquire(blocking=False):
                raise HTTPException(409, "A message is already running in this Session.")
            try:
                s.interrupt_id = None
                events = _decide(s, entry, run.thread_id, run.run_id)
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
                yield from _turn(s, text, run.thread_id, run.run_id)
            finally:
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
