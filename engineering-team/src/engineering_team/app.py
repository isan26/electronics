"""FastAPI application: Web API plus the built frontend."""
from __future__ import annotations

from pathlib import Path

import asyncio
from collections.abc import Iterator
from typing import Any

from ag_ui.core import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .catalog import ProjectCatalog
from .agui_bridge import stream_conversational_turn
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
        s = Session(project_id, make_session_flow(ws, p.title, llm_factory))
        sessions[s.id] = s
        return {"id": s.id, "project_id": project_id}

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str):
        s = sessions.get(session_id)
        if s is None:
            raise HTTPException(404, "Session not found")
        return {"id": s.id, "project_id": s.project_id}

    @app.post("/api/agent")
    async def agent(request: Request):
        """AG-UI endpoint: threadId is the Session id."""
        run = RunAgentInput.model_validate(await request.json())
        s = sessions.get(run.thread_id)
        if s is None:
            raise HTTPException(404, "Session not found")
        text = next((m.content for m in reversed(run.messages) if m.role == "user"), "")
        if not isinstance(text, str) or not text:
            raise HTTPException(422, "No user message.")
        if not s.lock.acquire(blocking=False):
            raise HTTPException(409, "A message is already running in this Session.")

        def turn():
            try:
                yield from stream_conversational_turn(
                    s.flow, text, thread_id=run.thread_id, run_id=run.run_id, answer_agent="Lead"
                )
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
