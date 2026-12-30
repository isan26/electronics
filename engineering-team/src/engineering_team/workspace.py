"""Project Workspace: the only code that touches a Project's files.

Agents get the reading side (list, read, search). Every path is resolved and
refused if it leaves the Project root (including symlink escapes), enters
`.git/`, or lands in the Engineering Team folder.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from .inventory import INVENTORY_FILE, INVENTORY_PATH

MAX_READ = 100_000
MAX_HITS = 200


# The one Engineering Team file a Change Set may target, in an explicit path form that
# cannot collide with a Project path. Read tools never reach it; its content is in context.
WORKSHOP_PATH = "@engineering-team/workshop.md"
WORKSHOP_FILE = "workshop.md"
WORKSHOP_TEMPLATE = "workshop.example.md"

class ProfileFile(NamedTuple):
    file: str  # in the app dir
    name: str  # as messages to the agents name it


# The Workshop Profile's files a Change Set may target, by alias. Read tools never reach them;
# their content is in context.
PROFILE_FILES = {WORKSHOP_PATH: ProfileFile(WORKSHOP_FILE, "the Workshop Profile"),
                 INVENTORY_PATH: ProfileFile(INVENTORY_FILE, "the Inventory")}


class PathRefused(ValueError):
    pass


def ensure_workshop_profile(app_dir: Path) -> Path:
    """Copy the template to the Workshop Profile if it is missing; never overwrite."""
    f = Path(app_dir) / WORKSHOP_FILE
    t = Path(app_dir) / WORKSHOP_TEMPLATE
    if not f.exists():
        f.write_text(t.read_text(encoding="utf-8") if t.is_file() else "# Workshop Profile\n",
                     encoding="utf-8")
    return f


def read_workshop_profile(app_dir: Path | None) -> str:
    if app_dir is None:
        return ""
    try:
        return (Path(app_dir) / WORKSHOP_FILE).read_text(encoding="utf-8")
    except OSError:
        return ""


class ProjectWorkspace:
    def __init__(self, root: Path, app_dir: Path | None = None):
        self.root = Path(root).resolve()
        self.app_dir = Path(app_dir).resolve() if app_dir else None

    def resolve(self, path: str | None) -> Path:
        """Resolve a Project-relative path, or raise PathRefused."""
        rel = (path or ".").strip() or "."
        if rel in PROFILE_FILES:
            name = PROFILE_FILES[rel].name
            raise PathRefused(f"{rel!r} is {name}: it is in your context; change it with propose_change")
        p = Path(rel)
        target = (p if p.is_absolute() else self.root / p).resolve()
        if target != self.root and self.root not in target.parents:
            raise PathRefused(f"{rel!r} is outside the Project")
        if ".git" in target.relative_to(self.root).parts:
            raise PathRefused(f"{rel!r} is inside .git/")
        if self.app_dir and (target == self.app_dir or self.app_dir in target.parents):
            raise PathRefused(f"{rel!r} is inside the Engineering Team folder")
        return target

    def allowed(self, path: str | None) -> bool:
        if path in PROFILE_FILES and self.app_dir:
            return True  # only ChangeSet stages it; resolve() refuses reading it
        try:
            self.resolve(path)
            return True
        except PathRefused:
            return False

    def _rel(self, p: Path) -> str:
        return p.relative_to(self.root).as_posix() if p != self.root else "."

    def _visible(self, p: Path) -> bool:
        return self.allowed(str(p))

    def list(self, path: str = ".") -> list[str]:
        d = self.resolve(path)
        if not d.is_dir():
            raise PathRefused(f"{path!r} is not a folder")
        out = []
        for c in sorted(d.iterdir(), key=lambda c: c.name.lower()):
            if self._visible(c):
                out.append(self._rel(c) + ("/" if c.is_dir() else ""))
        return out

    def read(self, path: str) -> str:
        f = self.resolve(path)
        if not f.is_file():
            raise PathRefused(f"{path!r} is not a file")
        return f.read_text(encoding="utf-8", errors="replace")[:MAX_READ]

    def read_optional(self, path: str) -> str | None:
        try:
            return self.read(path)
        except (PathRefused, OSError):
            return None

    def search(self, query: str, path: str = ".") -> list[str]:
        base = self.resolve(path)
        hits: list[str] = []
        stack = [base]
        while stack and len(hits) < MAX_HITS:
            d = stack.pop()
            for c in sorted(d.iterdir()) if d.is_dir() else [d]:
                if not self._visible(c):
                    continue
                if c.is_dir():
                    stack.append(c)
                    continue
                try:
                    for n, line in enumerate(c.read_text(encoding="utf-8").splitlines(), 1):
                        if query.lower() in line.lower():
                            hits.append(f"{self._rel(c)}:{n}: {line.strip()[:200]}")
                            if len(hits) >= MAX_HITS:
                                break
                except (UnicodeDecodeError, OSError):
                    continue
        return hits
