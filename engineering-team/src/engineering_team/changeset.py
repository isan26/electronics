"""Change Set: files the Crew proposes, staged in the Project's `.crew/staging/`.

Agents only ever add to the Change Set (ADR 0001). Application code applies it
to the Project after the user approves, all files or none, then clears staging.
"""
from __future__ import annotations

import difflib
import json
import shutil
import subprocess
import uuid
from pathlib import Path

from .workspace import PathRefused, ProjectWorkspace

STAGING = ".crew/staging"


class ChangeSet:
    def __init__(self, ws: ProjectWorkspace):
        self.ws = ws
        self.dir = getattr(ws, "staging_dir", None) or ws.root / STAGING
        self.manifest = self.dir / "changeset.json"

    # -- staging --------------------------------------------------------------
    def entries(self) -> dict[str, str]:
        """path -> action ('add' | 'change' | 'delete')."""
        if not self.manifest.is_file():
            return {}
        return json.loads(self.manifest.read_text())

    def _target(self, path: str) -> tuple[str, Path]:
        target = self.ws.resolve(path)
        rel = target.relative_to(self.ws.root).as_posix() if target != self.ws.root else "."
        if rel == "." or any(rel == d or rel.startswith(d + "/")
                             for d in (".crew/staging", ".crew/sessions", ".crew/history")):
            raise PathRefused(f"{path!r} cannot be changed")
        if target.is_dir():
            raise PathRefused(f"{path!r} is a folder")
        if rel == "AGENTS.md" and target.exists():
            raise PathRefused("AGENTS.md is the user's Project Instructions and is used as-is")
        return rel, target

    def propose(self, path: str, content: str | None, delete: bool = False) -> str:
        rel, target = self._target(path)
        entries = self.entries()
        staged = self.dir / "files" / rel
        if delete:
            if not target.is_file():
                raise PathRefused(f"{path!r} does not exist")
            staged.unlink(missing_ok=True)
            entries[rel] = "delete"
        else:
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_text(content or "", encoding="utf-8")
            entries[rel] = "change" if target.is_file() else "add"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.manifest.write_text(json.dumps(entries, indent=1))
        return f"Staged {entries[rel]} of {rel}. The user will review the Change Set."

    def clear(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)

    # -- review ---------------------------------------------------------------
    def summary(self) -> list[dict]:
        out = []
        for rel, action in sorted(self.entries().items()):
            target = self.ws.root / rel
            old = _text(target) if action != "add" else ""
            new = _text(self.dir / "files" / rel) if action != "delete" else ""
            diff = None
            if old is not None and new is not None:
                diff = "".join(difflib.unified_diff(
                    old.splitlines(True), new.splitlines(True),
                    fromfile="/dev/null" if action == "add" else f"a/{rel}",
                    tofile="/dev/null" if action == "delete" else f"b/{rel}"))
            out.append({"path": rel, "action": action, "diff": diff})
        return out

    # -- apply ----------------------------------------------------------------
    def apply(self) -> list[str]:
        """Copy every staged file into the Project, or none; then clear staging."""
        entries = self.entries()
        plan = [(rel, action, self._target(rel)[1]) for rel, action in entries.items()]  # re-check paths
        backup = self.ws.root / ".crew" / f"apply-backup-{uuid.uuid4().hex[:8]}"
        done: list[tuple[str, Path, bool]] = []  # (rel, target, existed)
        try:
            for rel, action, target in plan:
                existed = target.exists()
                if existed:
                    (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target, backup / rel)
                done.append((rel, target, existed))
                if action == "delete":
                    target.unlink()
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(self.dir / "files" / rel, target)
        except Exception:
            for rel, target, existed in reversed(done):
                try:
                    if existed:
                        shutil.copy2(backup / rel, target)
                    else:
                        target.unlink(missing_ok=True)
                except OSError:
                    pass
            raise
        finally:
            shutil.rmtree(backup, ignore_errors=True)
        self.clear()
        return sorted(entries)


def _text(p: Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def git_status(root: Path) -> dict:
    """Read-only: the uncommitted files of the Project (never commits)."""
    try:
        r = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "."],
                           cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return {"git": False, "files": []}
    if r.returncode != 0:
        return {"git": False, "files": []}
    top = subprocess.run(["git", "rev-parse", "--show-prefix"], cwd=root, capture_output=True, text=True).stdout.strip()
    files = []
    for line in r.stdout.splitlines():
        p = line[3:].strip('"')
        if top and p.startswith(top):
            p = p[len(top):]
        if not p.startswith(".crew/"):
            files.append({"status": line[:2].strip(), "path": p})
    return {"git": True, "files": files}
