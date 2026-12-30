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

from .attachments import is_text
from .inventory import INVENTORY_PATH, parse
from .workspace import PROFILE_FILES, PathRefused, ProjectWorkspace

STAGING = ".crew/staging"
BINARY_EXT = (".fcstd", ".stl", ".step", ".stp", ".brep")


class ChangeSet:
    def __init__(self, ws: ProjectWorkspace):
        self.ws = ws
        self.dir = getattr(ws, "staging_dir", None) or ws.root / STAGING
        self.manifest = self.dir / "changeset.json"
        self.origins_file = self.dir / "origins.json"  # {rel: {name, kind}} for copied Attachments

    # -- staging --------------------------------------------------------------
    @property
    def files_dir(self) -> Path:
        """Where staged files live; CAD tools write their output here too."""
        return self.dir / "files"

    def entries(self) -> dict[str, str]:
        """path -> action ('add' | 'change' | 'delete')."""
        entries = json.loads(self.manifest.read_text()) if self.manifest.is_file() else {}
        return self._adopt(entries)

    def _adopt(self, entries: dict[str, str]) -> dict[str, str]:
        """Files a tool (e.g. FreeCAD) wrote straight into staging join the Change Set."""
        if not self.files_dir.is_dir():
            return entries
        added = False
        for f in sorted(self.files_dir.rglob("*")):
            rel = f.relative_to(self.files_dir).as_posix()
            if not f.is_file() or rel in entries or f.name.endswith((".FCBak", ".fcstd1")):
                continue
            try:
                _, target = self._target(rel)
            except PathRefused:
                f.unlink(missing_ok=True)  # never applied; drop it
                continue
            entries[rel] = "change" if target.is_file() else "add"
            added = True
        if added:
            self.manifest.write_text(json.dumps(entries, indent=1))
        return entries

    def _target(self, path: str) -> tuple[str, Path]:
        if path in PROFILE_FILES and self.ws.app_dir:
            return path, self.ws.app_dir / PROFILE_FILES[path].file  # the only targets outside the Project
        target = self.ws.resolve(path)
        rel = target.relative_to(self.ws.root).as_posix() if target != self.ws.root else "."
        if rel == "." or any(rel == d or rel.startswith(d + "/")
                             for d in (".crew/staging", ".crew/sessions", ".crew/history", ".crew/attachments")):
            raise PathRefused(f"{path!r} cannot be changed")
        if target.is_dir():
            raise PathRefused(f"{path!r} is a folder")
        if rel == "AGENTS.md" and target.exists():
            raise PathRefused("AGENTS.md is the user's Project Instructions and is used as-is")
        return rel, target

    def propose(self, path: str, content: str | None, delete: bool = False) -> str:
        rel, target = self._target(path)
        if delete and rel in PROFILE_FILES:
            raise PathRefused(f"{PROFILE_FILES[rel].name} cannot be deleted")
        if rel == INVENTORY_PATH and not delete:
            try:
                parse(content or "")
            except ValueError as e:
                raise PathRefused(f"{e}. Propose the complete corrected CSV") from None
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
        self._set_origin(rel, None)  # new content replaces a copied Attachment
        return f"Staged {entries[rel]} of {rel}. The user will review the Change Set."

    def propose_copy(self, path: str, src: Path, attachment: str, kind: str) -> str:
        """Stage a byte-for-byte copy of an Attachment at `path`, recording where it came from.
        `kind` is the Attachment's ('text' | 'pdf' | 'image'): only a text one gets a text diff."""
        rel, target = self._target(path)
        if rel in PROFILE_FILES:
            raise PathRefused(f"{PROFILE_FILES[rel].name} cannot be replaced by an Attachment")
        entries = self.entries()
        staged = self.files_dir / rel
        staged.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, staged)
        entries[rel] = "change" if target.is_file() else "add"
        self.manifest.write_text(json.dumps(entries, indent=1))
        self._set_origin(rel, {"name": attachment, "kind": kind})
        return (f"Staged {entries[rel]} of {rel}, a copy of the Attachment {attachment}. "
                "The user will review the Change Set.")

    def origins(self) -> dict[str, dict]:
        try:
            return json.loads(self.origins_file.read_text())
        except (OSError, ValueError):
            return {}

    def _set_origin(self, rel: str, attachment: dict | None) -> None:
        origins = self.origins()
        if attachment is None and rel not in origins:
            return
        if attachment is None:
            origins.pop(rel)
        else:
            origins[rel] = attachment
        self.origins_file.write_text(json.dumps(origins, indent=1))

    def clear(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)

    # -- review ---------------------------------------------------------------
    def summary(self) -> list[dict]:
        out = []
        origins = self.origins()
        for rel, action in sorted(self.entries().items()):
            target = self._target(rel)[1]
            old = _text(target) if action != "add" else ""
            new = _text(self.dir / "files" / rel) if action != "delete" else ""
            diff = None
            origin = origins.get(rel) if action != "delete" else None
            if rel.lower().endswith(BINARY_EXT) or (origin and not is_text(origin)):
                pass
            elif old is not None and new is not None:
                diff = "".join(difflib.unified_diff(
                    old.splitlines(True), new.splitlines(True),
                    fromfile="/dev/null" if action == "add" else f"a/{rel}",
                    tofile="/dev/null" if action == "delete" else f"b/{rel}"))
            added, removed = _counts(diff) if diff is not None else (None, None)
            item = {"path": rel, "action": action, "diff": diff, "added": added, "removed": removed}
            if origin:
                item["from_attachment"] = origin["name"]
            if action != "delete" and rel.lower().endswith(".fcstd"):
                from .cad import check_parametric
                item["check"] = check_parametric(self.dir / "files" / rel)
            if action != "delete" and rel.lower().endswith(".stl"):
                item["preview"] = "stl"
            if action != "delete" and rel.lower().endswith((".kicad_sch", ".kicad_pcb")):
                item["preview"] = "kicad"
            out.append(item)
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


def _counts(diff: str) -> tuple[int, int]:
    """Lines added and removed by a unified diff; the ---/+++ file headers come before the first hunk."""
    lines = diff.splitlines()
    first = next((n for n, ln in enumerate(lines) if ln.startswith("@@")), len(lines))
    lines = [ln for ln in lines[first:] if not ln.startswith("@@")]
    return sum(ln.startswith("+") for ln in lines), sum(ln.startswith("-") for ln in lines)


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
