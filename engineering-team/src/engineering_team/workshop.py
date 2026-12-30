"""Workshop Sessions: the user and the Storekeeper, in a Session that belongs to no Project.

Everything a Workshop Session keeps lives under the git-ignored `.workshop/` folder of the app
directory, never in a Project:

    .workshop/sessions/<id>.json     its record (messages, notes, Questions, open approval)
    .workshop/attachments/<id>/      its Attachments
    .workshop/staging/<id>/          its Change Set, until approved or rejected

Its workspace reaches no file at all: the only paths a Change Set may target are the Workshop
Profile's (see workspace.PROFILE_FILES), which the Change Set maps to the app directory.
A Workshop Session has no History file and no Memory: the Inventory is what carries over.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
from pathlib import Path

from .store import SessionRecord
from .workspace import PROFILE_FILES, PathRefused, ProjectWorkspace

WORKSHOP_DIR = ".workshop"


def workshop_root(app_dir: Path) -> Path:
    return Path(app_dir) / WORKSHOP_DIR


class WorkshopWorkspace(ProjectWorkspace):
    """A Workshop Session's workspace: no readable files, and a Change Set of its own."""

    def __init__(self, app_dir: Path, session_id: str):
        root = workshop_root(app_dir)
        root.mkdir(parents=True, exist_ok=True)
        super().__init__(root, app_dir)
        self.staging_dir = self.root / "staging" / session_id
        self.attachments_dir = self.root / "attachments" / session_id

    def resolve(self, path: str | None) -> Path:
        rel = (path or ".").strip() or "."
        if rel in PROFILE_FILES:
            return super().resolve(rel)  # refused, with the "it is in your context" message
        if rel == ".":  # a tool call without a path (the path guard's default); never a Change Set target
            return self.root
        raise PathRefused(f"{rel!r} is not a Workshop Profile file: a Workshop Session can change only "
                          + " and ".join(PROFILE_FILES))

    def discard(self) -> None:
        """The Session was deleted: drop its Change Set and its Attachments."""
        shutil.rmtree(self.staging_dir, ignore_errors=True)
        shutil.rmtree(self.attachments_dir, ignore_errors=True)


class WorkshopRecord(SessionRecord):
    """The persisted part of a Workshop Session. Every Workshop Session stays writable, and it has
    no History file: History belongs to a Project."""

    keeps_history = False

    def __init__(self, app_dir: Path, data: dict):
        super().__init__(workshop_root(app_dir), data)

    @property
    def path(self) -> Path:
        return self.project_root / "sessions" / f"{self.id}.json"

    @property
    def active(self) -> bool:
        return True

    @classmethod
    def create(cls, app_dir: Path, session_id: str) -> "WorkshopRecord":  # type: ignore[override]
        rec = cls(app_dir, {
            "id": session_id, "project_id": None, "workshop": True,
            "created": dt.datetime.now().isoformat(timespec="microseconds"),
            "history_file": None, "title": None,
            "messages": [], "notes": [], "interrupt_id": None,
            "open_questions": [], "answered_questions": [],
        })
        rec.save()
        return rec

    @classmethod
    def load(cls, app_dir: Path, session_id: str) -> "WorkshopRecord | None":  # type: ignore[override]
        if not re.fullmatch(r"[0-9a-f]{32}", session_id):
            return None
        f = workshop_root(app_dir) / "sessions" / f"{session_id}.json"
        return cls(app_dir, json.loads(f.read_text())) if f.is_file() else None

    @classmethod
    def list(cls, app_dir: Path) -> list["WorkshopRecord"]:  # type: ignore[override]
        d = workshop_root(app_dir) / "sessions"
        recs = [cls(app_dir, json.loads(f.read_text())) for f in d.glob("*.json")] if d.is_dir() else []
        return sorted(recs, key=lambda r: r.data["created"], reverse=True)

    def delete(self) -> None:
        self.path.unlink(missing_ok=True)

    def summary(self) -> dict:
        return super().summary() | {"workshop": True}
