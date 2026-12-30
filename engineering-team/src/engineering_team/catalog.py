"""Project Catalog: discovers Projects in the Projects root."""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path
from urllib.parse import unquote

PAGE_SIZE = 12  # cards per page, counting the "New project" card
EXCLUDED = {"docs", "engineering-team"}
_HISTORY_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
_LINK = re.compile(r"\[([^\]]+)\]\(\s*(<[^>]+>|[^)\s]+)")


@dataclass
class Project:
    id: str  # folder name
    title: str
    description: str
    last_session: str | None

    def to_dict(self) -> dict:
        return asdict(self)


class ProjectCatalog:
    def __init__(self, root: Path, app_dir: Path | None = None):
        self.root = Path(root).resolve()
        self.app_dir = Path(app_dir).resolve() if app_dir else None

    def _is_project(self, p: Path) -> bool:
        if not p.is_dir() or p.name.startswith(".") or p.name in EXCLUDED:
            return False
        if self.app_dir and p.resolve() == self.app_dir:
            return False
        return True

    def _index(self) -> dict[str, tuple[str, str]]:
        """Rows of the root README index table, keyed by Project folder."""
        readme = self.root / "README.md"
        rows: dict[str, tuple[str, str]] = {}
        if not readme.is_file():
            return rows
        text = readme.read_text(encoding="utf-8", errors="replace")
        # Map heading anchors to link targets, e.g. "## [Title](<folder/x/>)".
        anchors: dict[str, str] = {}
        for line in text.splitlines():
            if line.startswith("#"):
                m = _LINK.search(line)
                if m:
                    anchors[_slug(m.group(1))] = m.group(2)
        for line in text.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.lstrip().startswith("|") or len(cells) < 2:
                continue
            m = _LINK.search(cells[0])
            if not m:
                continue
            title, target = m.group(1), m.group(2)
            if target.startswith("#"):
                target = anchors.get(target[1:], "")
            folder = _first_segment(target)
            if folder and folder not in rows:
                rows[folder] = (title, cells[1])
        return rows

    def _project(self, p: Path, index: dict[str, tuple[str, str]]) -> Project:
        if p.name in index:
            title, desc = index[p.name]
        else:
            title, desc = p.name, _readme_paragraph(p / "README.md")
        return Project(id=p.name, title=title, description=desc, last_session=_last_session(p))

    def list_projects(self) -> list[Project]:
        index = self._index()
        dirs = sorted((d for d in self.root.iterdir() if self._is_project(d)), key=lambda d: d.name.lower())
        return [self._project(d, index) for d in dirs]

    def page(self, page: int) -> dict:
        projects = self.list_projects()
        per_first = PAGE_SIZE - 1
        total_cards = len(projects) + 1
        pages = max(1, -(-total_cards // PAGE_SIZE))
        page = min(max(1, page), pages)
        if page == 1:
            items = projects[:per_first]
        else:
            start = per_first + (page - 2) * PAGE_SIZE
            items = projects[start:start + PAGE_SIZE]
        return {
            "page": page,
            "pages": pages,
            "total": len(projects),
            "page_size": PAGE_SIZE,
            "include_new_project_card": page == 1,
            "has_previous": page > 1,
            "has_next": page < pages,
            "projects": [p.to_dict() for p in items],
        }

    def get(self, project_id: str) -> Project | None:
        p = self.root / project_id
        if "/" in project_id or project_id in ("", ".", "..") or not self._is_project(p):
            return None
        return self._project(p, self._index())


def _slug(title: str) -> str:
    s = re.sub(r"[^\w\s-]", "", title.lower())
    return re.sub(r"\s", "-", s.strip())


def _first_segment(target: str) -> str:
    t = unquote(target.strip("<>")).strip()
    if t.startswith("./"):
        t = t[2:]
    if not t or "://" in t or t.startswith("#"):
        return ""
    return t.split("/")[0]


def _readme_paragraph(readme: Path) -> str:
    if not readme.is_file():
        return ""
    para: list[str] = []
    for line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s:
            if para:
                break
            continue
        if s.startswith(("#", "!", "<", "|", "---")) and not para:
            continue
        para.append(s)
    return " ".join(para)


def _last_session(project: Path) -> str | None:
    history = project / ".crew" / "history"
    if not history.is_dir():
        return None
    dates = [m.group(1) for f in history.glob("*.md") if (m := _HISTORY_DATE.match(f.name))]
    return max(dates) if dates else None


def _link(target: str) -> str:
    return f"<{target}>" if re.search(r"[\s()<>]", target) else target


def with_index_row(readme: str, folder: str, title: str, description: str) -> str:
    """The root README with a new index row (and section) for a Project: a proposed change."""
    row = f"| [{title}](#{_slug(title)}) | {description} |"
    section = f"## [{title}]({_link(folder + '/')})\n\n{description}\n"
    lines = readme.splitlines()
    last = max((i for i, l in enumerate(lines) if l.lstrip().startswith("|")), default=None)
    if last is None:
        head = lines or ["# Electronics", "", "An index of the electronics projects in this repository."]
        lines = head + ["", "| Project | Description |", "| --- | --- |", row]
    else:
        lines.insert(last + 1, row)
    return "\n".join(lines).rstrip("\n") + "\n\n" + section
