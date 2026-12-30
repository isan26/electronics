"""New Project scaffold: a Session with no Project yet.

Its workspace is the Projects root, but the path guard only lets agents reach
the root `README.md` (for the index row) and the new Project's folder, once
`propose_new_project` has named it. The Change Set is staged in a temporary
folder outside the repository, so rejecting it leaves nothing behind.
"""
from __future__ import annotations

import datetime as dt
import shutil
import tempfile
from pathlib import Path
from typing import Any

from crewai.tools import BaseTool
from pydantic import BaseModel, Field, PrivateAttr

from .attachments import message_label
from .catalog import EXCLUDED, with_index_row
from .changeset import ChangeSet
from .store import new_message
from .workspace import PathRefused, ProjectWorkspace

STANDARD_FOLDERS = ("hardware", "firmware", "docs")
ATTACH_PREFIX = "engineering-team-attach-"  # a draft Session's Attachment folder, in the temp folder
STAGING_IGNORE = "# Engineering Team staging area (temporary)\n.crew/staging/\n"

STARTER_AGENTS = """# Project Instructions

Instructions for the Engineering Team Crew working on this Project. Edit them freely.

- Read README.md and GLOSSARY.md before changing anything.
- Keep hardware in `hardware/`, firmware in `firmware/` and documentation in `docs/`.
- Use metric units and the terms in GLOSSARY.md.
"""


class ScaffoldWorkspace(ProjectWorkspace):
    def __init__(self, projects_root: Path, app_dir: Path | None = None):
        super().__init__(projects_root, app_dir)
        self.folder: str | None = None
        self.staging_dir = Path(tempfile.mkdtemp(prefix="engineering-team-new-"))
        # The draft Session's Attachments: not inside staging_dir, which a cleared Change Set removes.
        self.attachments_dir = Path(tempfile.mkdtemp(prefix=ATTACH_PREFIX))

    def resolve(self, path: str | None) -> Path:
        target = super().resolve(path)
        if target == self.root or target == self.root / "README.md":
            return target
        if self.folder and (target == self.root / self.folder or self.root / self.folder in target.parents):
            return target
        raise PathRefused(f"{path!r} is outside the new Project")

    def list(self, path: str = ".") -> list[str]:
        if self.resolve(path) == self.root:
            out = ["README.md"] if (self.root / "README.md").is_file() else []
            return out + ([self.folder + "/"] if self.folder and (self.root / self.folder).is_dir() else [])
        return super().list(path)

    def search(self, query: str, path: str = ".") -> list[str]:
        if self.resolve(path) == self.root:
            return super().search(query, "README.md")
        return super().search(query, path)

    def adopt_attachments(self, target: Path) -> None:
        """Move the draft's Attachments to `target` (the new Project's folder for this Session)."""
        if self.attachments_dir.is_dir():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(self.attachments_dir), str(target))

    def discard(self) -> None:
        """The draft ended: drop its staged scaffold and its Attachments."""
        shutil.rmtree(self.staging_dir, ignore_errors=True)
        shutil.rmtree(self.attachments_dir, ignore_errors=True)


def sweep_draft_attachments() -> None:
    """Remove the Attachment folders of drafts whose app was killed before it could drop them
    (run at startup, before this app has drafts of its own)."""
    for d in Path(tempfile.gettempdir()).glob(ATTACH_PREFIX + "*"):
        shutil.rmtree(d, ignore_errors=True)


class _NewProjectArgs(BaseModel):
    folder: str = Field(..., description="Folder name for the new Project, e.g. 'usb-power-meter'")
    title: str = Field(..., description="Short title for the README index")
    description: str = Field(..., description="One-line description for the README index")
    readme: str = Field("", description="Content of the Project's README.md (default: title and description)")
    agents_md: str = Field("", description="Content of AGENTS.md, the Project Instructions (default: a starter)")
    glossary: str = Field("", description="Content of GLOSSARY.md (default: an empty glossary)")


class ProposeNewProject(BaseTool):
    name: str = "propose_new_project"
    description: str = (
        "Propose the scaffold of a new Project: its folder with README.md, AGENTS.md, GLOSSARY.md, "
        "hardware/, firmware/ and docs/, a staging ignore rule, and a row in the repository's README "
        "index. It goes into the Change Set; nothing is created until the user approves. After "
        "calling it you may also propose_change files inside the new folder."
    )
    args_schema: type[BaseModel] = _NewProjectArgs
    _ws: ScaffoldWorkspace = PrivateAttr()

    def __init__(self, ws: ScaffoldWorkspace, **kw: Any):
        super().__init__(**kw)
        self._ws = ws

    def _run(self, folder: str, title: str, description: str, readme: str = "",
             agents_md: str = "", glossary: str = "") -> str:
        ws = self._ws
        folder = folder.strip().strip("/")
        title, description = " ".join(title.split()), " ".join(description.split())
        if (not folder or "/" in folder or "\\" in folder or folder.startswith(".")
                or folder in EXCLUDED or "|" in title + description or not title):
            return f"Refused: {folder!r} is not a valid Project folder (or the title/description is invalid)."
        if (ws.root / folder).exists():
            return f"Refused: {folder!r} already exists."
        if ws.folder and ws.folder != folder and ChangeSet(ws).entries():
            return f"Refused: this Session already proposes the Project {ws.folder!r}."
        ws.folder = folder
        cs = ChangeSet(ws)
        files = {
            "README.md": readme.strip() + "\n" if readme.strip() else f"# {title}\n\n{description}\n",
            "AGENTS.md": agents_md.strip() + "\n" if agents_md.strip() else STARTER_AGENTS,
            "GLOSSARY.md": glossary.strip() + "\n" if glossary.strip() else f"# Glossary: {title}\n",
            ".gitignore": STAGING_IGNORE,
            **{f"{d}/.gitkeep": "" for d in STANDARD_FOLDERS},
        }
        for rel, content in files.items():
            cs.propose(f"{folder}/{rel}", content)
        root_readme = ws.read_optional("README.md") or ""
        cs.propose("README.md", with_index_row(root_readme, folder, title, description))
        return (f"Staged the scaffold of {folder}/ and its README index row. The user will review "
                "the Change Set.")


class DraftRecord:
    """In-memory stand-in for SessionRecord until the Project exists."""

    def __init__(self, session_id: str):
        self.id = session_id
        self.project_id = None
        self.messages: list[dict] = []
        self.notes: list[str] = []
        self.open_questions: list[dict] = []
        self.answered_questions: list[dict] = []
        self.interrupt_id: str | None = None
        self.active = True
        self.created = dt.datetime.now().isoformat(timespec="microseconds")
        self.title: str | None = None

    def append(self, role: str, content: str, crew: dict | None = None, stopped: bool = False,
               questions: list[dict] | None = None, attachments: list[dict] | None = None) -> None:
        label = message_label(content, attachments)
        if self.title is None and label:
            self.title = label.splitlines()[0][:80]
        self.messages.append(new_message(role, content, crew, stopped, questions, attachments))

    def save(self) -> None:
        pass

    def summary(self) -> dict:
        return {"id": self.id, "project_id": None, "created": self.created, "title": self.title,
                "history_file": None, "active": True, "read_only": False, "workshop": False}

