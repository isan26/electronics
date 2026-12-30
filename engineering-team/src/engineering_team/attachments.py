"""Attachments: files the user adds to a message as context for the Crew.

A Session's Attachments are stored in its Project's `.crew/attachments/<session id>/` (git-ignored
by a repository-wide rule): `<id>.json` holds the record and `<id>/<name>` the file. A record is
``{id, name, media_type, size, kind}`` with kind ``text``, ``pdf`` or ``image``.

An uploaded Attachment belongs to the Session; it becomes part of the conversation when a message
refers to it by id (the saved user message carries the records). The Lead's prompt lists every
Attachment sent in the Session and includes the text ones as fenced text (see `prompt_block`).
"""
from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import BinaryIO, Iterable

ATTACHMENTS = ".crew/attachments"
MAX_BYTES = 20 * 1024 * 1024  # per file
MAX_PER_MESSAGE = 10
TEXT_CAP = 30_000  # characters of one text Attachment in the Lead's prompt
TEXT_BUDGET = 100_000  # characters of all text Attachments in one prompt

TEXT_TYPES = {
    ".md": "text/markdown", ".markdown": "text/markdown", ".txt": "text/plain", ".csv": "text/csv",
    ".tsv": "text/tab-separated-values", ".json": "application/json", ".yaml": "application/yaml",
    ".yml": "application/yaml", ".ino": "text/x-arduino", ".c": "text/x-c", ".h": "text/x-c",
    ".cpp": "text/x-c++", ".hpp": "text/x-c++", ".cc": "text/x-c++", ".py": "text/x-python",
    # KiCad files are S-expression text; netlists are text in KiCad or SPICE form.
    ".kicad_sch": "text/plain", ".kicad_pcb": "text/plain", ".kicad_pro": "application/json",
    ".kicad_sym": "text/plain", ".kicad_mod": "text/plain", ".kicad_dru": "text/plain",
    ".net": "text/plain", ".cir": "text/plain", ".sp": "text/plain", ".spice": "text/plain",
}
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
               ".gif": "image/gif"}
_MAGIC = {"image/png": (b"\x89PNG\r\n\x1a\n",), "image/jpeg": (b"\xff\xd8\xff",),
          "image/gif": (b"GIF87a", b"GIF89a"), "application/pdf": (b"%PDF-",)}
ACCEPTED = "text and code files, PDFs and images (PNG, JPEG, WebP, GIF)"
_ID = re.compile(r"[0-9a-f]{32}")


class AttachmentRefused(ValueError):
    """Why a file can't be attached, or a message's Attachments can't be sent; names the file."""


def safe_name(name: str | None) -> str:
    """The display (and on-disk) name: the last path part, without control characters."""
    base = re.split(r"[\\/]", name or "")[-1]
    base = re.sub(r"[\x00-\x1f\x7f]", "", base).strip().lstrip(".") or "attachment"
    if len(base) > 120:
        stem, dot, ext = base.rpartition(".")
        base = (stem[:100] + dot + ext[:19]) if dot else base[:120]
    return base


def classify(name: str, data: bytes) -> tuple[str, str]:
    """(kind, media type) of a file, by its extension checked against its content."""
    ext = Path(name.lower()).suffix
    if ext == ".pdf":
        kind, media = "pdf", "application/pdf"
    elif ext in IMAGE_TYPES:
        kind, media = "image", IMAGE_TYPES[ext]
    elif ext in TEXT_TYPES:
        kind, media = "text", TEXT_TYPES[ext]
    else:
        raise AttachmentRefused(f"“{name}” can't be attached: only {ACCEPTED} are accepted.")
    if kind == "text":
        try:
            if b"\x00" in data:
                raise UnicodeDecodeError("utf-8", data, 0, 1, "NUL byte")
            data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise AttachmentRefused(f"“{name}” can't be attached: it isn't a text file.") from None
        return kind, media
    if media == "image/webp":
        ok = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    else:
        ok = data.startswith(_MAGIC[media])
    if not ok:
        what = "a PDF" if kind == "pdf" else f"a {ext.lstrip('.').upper()} image"
        raise AttachmentRefused(f"“{name}” can't be attached: it isn't {what}.")
    return kind, media


def read_limited(f: BinaryIO, name: str) -> bytes:
    """The whole upload, refused once it passes MAX_BYTES."""
    chunks, size = [], 0
    while chunk := f.read(1024 * 1024):
        size += len(chunk)
        if size > MAX_BYTES:
            raise AttachmentRefused(f"“{name}” is over 20 MB, the limit for one file.")
        chunks.append(chunk)
    return b"".join(chunks)


class AttachmentStore:
    """One Session's Attachments, in `dir`."""

    def __init__(self, dir: Path):
        self.dir = Path(dir)

    def add(self, name: str, data: bytes) -> dict:
        name = safe_name(name)
        if len(data) > MAX_BYTES:
            raise AttachmentRefused(f"“{name}” is over 20 MB, the limit for one file.")
        kind, media = classify(name, data)
        rec = {"id": uuid.uuid4().hex, "name": name, "media_type": media, "size": len(data), "kind": kind}
        f = self.dir / rec["id"] / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        (self.dir / f"{rec['id']}.json").write_text(json.dumps(rec), encoding="utf-8")
        return rec

    def get(self, attachment_id: str) -> dict | None:
        if not _ID.fullmatch(attachment_id or ""):
            return None
        f = self.dir / f"{attachment_id}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None

    def path(self, rec: dict) -> Path:
        return self.dir / rec["id"] / rec["name"]

    def resolve(self, ids: object) -> list[dict]:
        """The records a message refers to, or AttachmentRefused (bad shape, too many, unknown)."""
        if ids is None:
            return []
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise AttachmentRefused("Attachments must be a list of Attachment ids.")
        ids = list(dict.fromkeys(ids))
        if len(ids) > MAX_PER_MESSAGE:
            raise AttachmentRefused(f"A message can have at most {MAX_PER_MESSAGE} Attachments ({len(ids)} given).")
        out = []
        for i in ids:
            rec = self.get(i)
            if rec is None:
                raise AttachmentRefused(f"Unknown Attachment {i!r}: it is not one of this Session's.")
            out.append(rec)
        return out

    def text(self, rec: dict) -> str:
        return self.path(rec).read_bytes().decode("utf-8-sig", errors="replace")


def sent_attachments(messages: Iterable[dict]) -> list[dict]:
    """Every Attachment the user's messages carried, in order, each once."""
    seen: dict[str, dict] = {}
    for m in messages:
        for a in m.get("attachments") or []:
            seen.setdefault(a["id"], a)
    return list(seen.values())


def names(records: Iterable[dict]) -> str:
    return ", ".join(a["name"] for a in records)


def _fence(text: str) -> str:
    longest = max((len(m) for m in re.findall(r"`{3,}", text)), default=0)
    return "`" * max(3, longest + 1)


def _size(n: int) -> str:
    return f"{n} bytes" if n < 1024 else f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1048576:.1f} MB"


def native_files_available() -> bool:
    """Whether crewai's file-processing extra (crewai_files) can be imported, checked at runtime.
    Without it, PDFs and images must not be passed as files (see the Fallback in prompt_block)."""
    try:
        import crewai_files  # noqa: F401
    except ImportError:
        return False
    return True


def input_files(store: AttachmentStore, records: Iterable[dict]) -> dict:
    """The PDFs and images among `records`, as crewai `input_files` keyed by Attachment name
    (the key is the name the model sees; a repeated name gets " (2)", " (3)"…)."""
    from crewai_files import FileBytes, ImageFile, PDFFile
    out: dict = {}
    for a in records:
        if a["kind"] not in ("pdf", "image"):
            continue
        try:
            data = store.path(a).read_bytes()
        except OSError:
            continue
        key, n = a["name"], 1
        while key in out:
            n += 1
            stem, dot, ext = a["name"].rpartition(".")
            key = f"{stem} ({n}){dot}{ext}" if dot else f"{a['name']} ({n})"
        cls = PDFFile if a["kind"] == "pdf" else ImageFile
        out[key] = cls(source=FileBytes(data=data, filename=a["name"]))
    return out


def pdf_text(path: Path) -> str:
    """The text of a PDF, extracted with pypdf (the Fallback when PDFs can't be passed natively)."""
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    return "\n\n".join((page.extract_text() or "").strip() for page in reader.pages).strip()


def prompt_block(store: AttachmentStore | None, earlier: list[dict], current: list[dict],
                 native: bool = True) -> str:
    """The Lead's view of the Session's Attachments: all listed by name and kind, text ones fenced
    (each capped at TEXT_CAP, all together at TEXT_BUDGET).

    With `native`, the current message's PDFs and images are passed as files (see input_files) and
    earlier ones are listed by name only. Without it (the Fallback), PDFs are included as text
    extracted with pypdf and images are listed with a note that the Crew can't see them."""
    current_ids = {a["id"] for a in current}
    every = [a for a in earlier if a["id"] not in current_ids] + list(current)
    if not every:
        return ""
    lines = ["## Attachments in this Session",
             "Files the user attached, by name. Refer to them by name; earlier ones stay available."]
    for a in every:
        when = "this message" if a["id"] in current_ids else "an earlier message"
        lines.append(f"- {a['name']} ({a['kind']}, {_size(a['size'])}; from {when})")
    files = [a for a in every if a["kind"] != "text"]
    if native:
        if any(a["id"] in current_ids for a in files):
            lines.append("The PDFs and images of this message are attached to it, so you can read and see them.")
        if any(a["id"] not in current_ids for a in files):
            lines.append("PDFs and images from earlier messages are not attached again: they are listed by name only.")
    else:
        if any(a["kind"] == "pdf" for a in files):
            lines.append("PDFs are included as text extracted from them: tables, drawings and layout may be lost.")
        if any(a["kind"] == "image" for a in files):
            lines.append("Images are listed by name only: the Crew can't see them, because file processing isn't "
                         "available. If the user asks about one, say so and ask them to describe it.")
    lines.append("To give a Specialist some of them, name them in delegate_to_specialist's attachments (any "
                 "Attachment of this Session, earlier ones included): only the named ones are passed to it.")
    return "\n".join(lines + _contents(store, every, native))


def find(records: list[dict], name: str) -> dict | None:
    """The Session's Attachment called `name` (the newest when several share it; exact name first,
    then ignoring case)."""
    name = (name or "").strip()
    for same in (lambda r: r["name"] == name, lambda r: r["name"].casefold() == name.casefold()):
        rec = next((r for r in reversed(records) if same(r)), None)
        if rec is not None:
            return rec
    return None


def pick(records: list[dict], wanted: Iterable[str]) -> tuple[list[dict], list[str]]:
    """(the records named in `wanted`, each once; the names that match no Attachment)."""
    picked: dict[str, dict] = {}
    unknown: list[str] = []
    for name in wanted:
        rec = find(records, name)
        if rec is None:
            unknown.append(name)
        else:
            picked.setdefault(rec["id"], rec)
    return list(picked.values()), unknown


def assignment_block(store: AttachmentStore | None, picked: list[dict], native: bool = True) -> str:
    """A Specialist's view of the Attachments its Assignment names: listed, text ones fenced; with
    `native` the PDFs and images are attached as files, else the Fallback as in prompt_block."""
    if not picked:
        return ""
    lines = ["## Attachments for this Assignment", "Files the user attached that the Lead passed to you."]
    lines += [f"- {a['name']} ({a['kind']}, {_size(a['size'])})" for a in picked]
    files = [a for a in picked if a["kind"] != "text"]
    if files and native:
        lines.append("The PDFs and images are attached, so you can read and see them.")
    elif files:
        if any(a["kind"] == "pdf" for a in files):
            lines.append("PDFs are included as text extracted from them: tables, drawings and layout may be lost.")
        if any(a["kind"] == "image" for a in files):
            lines.append("Images are listed by name only: you can't see them, because file processing isn't "
                         "available. Say so if the Assignment depends on one.")
    return "\n".join(lines + _contents(store, picked, native))


def _contents(store: AttachmentStore | None, every: list[dict], native: bool) -> list[str]:
    """The text Attachments (and, without `native`, the PDFs' text) fenced, under the caps."""
    lines: list[str] = []
    budget = TEXT_BUDGET
    for a in every:
        if store is None or not (a["kind"] == "text" or (a["kind"] == "pdf" and not native)):
            continue
        try:
            text = store.text(a) if a["kind"] == "text" else pdf_text(store.path(a))
        except OSError:
            lines.append(f"\n### {a['name']}\n\n[The file of this Attachment is missing.]")
            continue
        except Exception:  # an unreadable PDF
            lines.append(f"\n### {a['name']}\n\n[No text could be extracted from this PDF.]")
            continue
        if a["kind"] == "pdf" and not text:
            lines.append(f"\n### {a['name']}\n\n[This PDF has no extractable text (it may be scanned).]")
            continue
        cap = min(TEXT_CAP, budget)
        if cap <= 0:
            lines.append(f"\n### {a['name']}\n\n[Not included: the text Attachments of this prompt are "
                         f"over {TEXT_BUDGET} characters.]")
            continue
        shown = text[:cap]
        budget -= len(shown)
        fence = _fence(shown)
        lang = "text" if a["kind"] == "pdf" else Path(a["name"]).suffix.lstrip(".")
        title = f"{a['name']} (text extracted from the PDF)" if a["kind"] == "pdf" else a["name"]
        lines.append(f"\n### {title}\n\n{fence}{lang}\n{shown}\n{fence}")
        if len(text) > len(shown):
            lines.append(f"[Truncated: showing the first {len(shown)} of {len(text)} characters.]")
    return lines
