"""Session Store: Session state, History and Memory proposals on disk.

A Session's state lives in `.crew/sessions/<id>.json` inside its Project, so it
survives restarts, including an open Change Set approval (whose files stay in
`.crew/staging/`). Each Project has one active Session (`.crew/sessions/active`):
the newest. Every other Session opens read-only.

History is appended to `.crew/history/<YYYY-MM-DD>-<slug>.md` without approval.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from .attachments import attachment_names, message_label

SESSIONS = ".crew/sessions"
HISTORY = ".crew/history"
MEMORY = ".crew/memory.md"


def new_message(role: str, content: str, crew: dict | None = None, stopped: bool = False,
                questions: list[dict] | None = None, attachments: list[dict] | None = None) -> dict:
    """A saved message: its role and content, and only the extras it has (see SessionRecord.append)."""
    msg: dict = {"role": role, "content": content}
    if crew is not None:
        msg["crew"] = crew
    if stopped:
        msg["stopped"] = True
    if questions:
        msg["questions"] = questions
    if attachments:
        msg["attachments"] = attachments
    return msg


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40].strip("-") or "session"


class SessionRecord:
    """The persisted part of a Session."""

    keeps_history = True  # a History file in the Project (a Workshop Session has none)

    def __init__(self, project_root: Path, data: dict):
        self.project_root = Path(project_root)
        self.data = data

    # fields
    id = property(lambda self: self.data["id"])
    project_id = property(lambda self: self.data["project_id"])
    messages: list = property(lambda self: self.data["messages"])  # type: ignore[assignment]
    notes: list = property(lambda self: self.data["notes"])  # type: ignore[assignment]
    # Questions still waiting for the user's answer ([{number, text, asked_by, default}]), and
    # the closed ones with the user message that closed them (see questions.close_questions).
    open_questions: list = property(lambda self: self.data.setdefault("open_questions", []))  # type: ignore[assignment]
    answered_questions: list = property(lambda self: self.data.setdefault("answered_questions", []))  # type: ignore[assignment]

    @property
    def interrupt_id(self) -> str | None:
        return self.data.get("interrupt_id")

    @interrupt_id.setter
    def interrupt_id(self, value: str | None) -> None:
        self.data["interrupt_id"] = value
        self.save()

    @property
    def path(self) -> Path:
        return self.project_root / SESSIONS / f"{self.id}.json"

    @property
    def history_dir(self) -> Path:
        """Where the Session's History file goes, when it keeps_history."""
        return self.project_root / HISTORY

    @property
    def active(self) -> bool:
        f = self.project_root / SESSIONS / "active"
        return f.is_file() and f.read_text().strip() == self.id

    @classmethod
    def create(cls, project_root: Path, project_id: str, session_id: str) -> "SessionRecord":
        rec = cls(project_root, {
            "id": session_id, "project_id": project_id,
            "created": dt.datetime.now().isoformat(timespec="microseconds"),
            "history_file": None, "title": None,
            "messages": [], "notes": [], "interrupt_id": None,
            "open_questions": [], "answered_questions": [],
        })
        rec.save()
        (project_root / SESSIONS / "active").write_text(session_id)
        return rec

    @classmethod
    def load(cls, project_root: Path, session_id: str) -> "SessionRecord | None":
        if not re.fullmatch(r"[0-9a-f]{32}", session_id):
            return None
        f = Path(project_root) / SESSIONS / f"{session_id}.json"
        if not f.is_file():
            return None
        return cls(project_root, json.loads(f.read_text()))

    @classmethod
    def list(cls, project_root: Path) -> list["SessionRecord"]:
        d = Path(project_root) / SESSIONS
        recs = [cls(project_root, json.loads(f.read_text())) for f in d.glob("*.json")] if d.is_dir() else []
        return sorted(recs, key=lambda r: r.data["created"], reverse=True)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=1))
        tmp.replace(self.path)

    # history
    def append(self, role: str, content: str, crew: dict | None = None, stopped: bool = False,
               questions: list[dict] | None = None, attachments: list[dict] | None = None,
               at: str | None = None) -> None:
        """Record one message in the Session state and its History file.

        A Lead reply may carry ``crew``: its Assignments ({lead_calls, assignments}) for the
        Crew panel. Messages saved before Assignments were kept simply have no ``crew``.
        Each message records the time it was saved (``at``, local ISO time; given when an earlier
        message is copied over, e.g. a draft's on adoption).
        A reply the user stopped is saved with ``stopped: True``. A reply that raised Questions
        carries ``questions``: [{number, text, asked_by, default}] (default may be None).
        A user message may carry ``attachments``: its Attachment records (see attachments.py);
        History notes their names. A message of Attachments only is titled by their names.
        """
        label = message_label(content, attachments)
        if self.data["title"] is None:
            self.data["title"] = label.splitlines()[0][:80] if label else "Session"
        if self.keeps_history and self.data["history_file"] is None:
            day = dt.date.today().isoformat()
            name = f"{day}-{_slug(label)}-{self.id[:6]}.md"
            self.data["history_file"] = name
            hist = self.history_dir / name
            hist.parent.mkdir(parents=True, exist_ok=True)
            hist.write_text(f"# Session {day}: {self.data['title']}\n\n", encoding="utf-8")
        self.messages.append(new_message(role, content, crew, stopped, questions, attachments)
                             | {"at": at or dt.datetime.now().isoformat(timespec="seconds")})
        self.save()
        if not self.keeps_history:
            return
        label = "User" if role == "user" else "Crew"
        with (self.history_dir / self.data["history_file"]).open("a", encoding="utf-8") as f:
            f.write(f"## {label}\n\n" + (f"{content.strip()}\n\n" if content.strip() else ""))
            if attachments:
                f.write(f"Attachments: {attachment_names(attachments)}\n\n")
            if questions:
                f.write("Questions:\n\n" + "".join(
                    f"{q['number']}. {q['text']} (asked by {q['asked_by']}"
                    + (f"; suggested default: {q['default']}" if q.get("default") else "") + ")\n"
                    for q in questions) + "\n")

    def summary(self) -> dict:
        return {
            "id": self.id, "project_id": self.project_id, "created": self.data["created"],
            "title": self.data["title"], "history_file": self.data["history_file"],
            "active": self.active, "read_only": not self.active, "workshop": False,
        }
