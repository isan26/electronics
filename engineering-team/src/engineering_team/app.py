"""FastAPI application: Web API plus the built frontend."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .catalog import ProjectCatalog
from .config import Settings, load_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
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
