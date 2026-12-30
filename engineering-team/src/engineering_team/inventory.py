"""The Inventory: everything the user owns, one Item per row of a CSV file (`name,value,notes`)
next to the Workshop Profile (ADR 0002). This module owns reading, rendering and validating it."""
from __future__ import annotations

import csv
import io
from pathlib import Path

INVENTORY_PATH = "@engineering-team/inventory.csv"
INVENTORY_FILE = "inventory.csv"
INVENTORY_TEMPLATE = "inventory.example.csv"
COLUMNS = ["name", "value", "notes"]


def ensure_inventory(app_dir: Path) -> Path:
    """Copy the template to the Inventory if it is missing; never overwrite."""
    f = Path(app_dir) / INVENTORY_FILE
    t = Path(app_dir) / INVENTORY_TEMPLATE
    if not f.exists():
        f.write_text(t.read_text(encoding="utf-8") if t.is_file() else ",".join(COLUMNS) + "\n",
                     encoding="utf-8")
    return f


def read_inventory_text(app_dir: Path | None) -> str:
    """The raw CSV; a missing file is an empty Inventory."""
    if app_dir is None:
        return ""
    try:
        return (Path(app_dir) / INVENTORY_FILE).read_text(encoding="utf-8")
    except OSError:
        return ""


def parse(text: str) -> list[dict[str, str]]:
    """Rows of a valid CSV; raises ValueError (with a message an agent can act on) otherwise."""
    if not text.strip():
        return []
    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader, None)
    if header != COLUMNS:
        raise ValueError(f"the Inventory's header must be exactly {','.join(COLUMNS)} "
                         f"(got {','.join(header or [])!r})")
    rows = []
    for n, row in enumerate(reader, 2):
        if not any(cell.strip() for cell in row):
            continue  # a blank line
        if len(row) != len(COLUMNS):
            raise ValueError(f"row {n} of the Inventory has {len(row)} fields, not {len(COLUMNS)} "
                             "(quote a value or notes that contains a comma)")
        item = dict(zip(COLUMNS, row))
        if not item["name"].strip():
            raise ValueError(f"row {n} of the Inventory has an empty name; every Item needs one")
        rows.append(item)
    return rows


def read_inventory(app_dir: Path | None) -> list[dict[str, str]]:
    """The Items on disk; a file that does not parse (hand-edited) reads as empty."""
    try:
        return parse(read_inventory_text(app_dir))
    except ValueError:
        return []


def render(rows: list[dict[str, str]]) -> str:
    """Items as readable lines for agent context."""
    lines = []
    for r in rows:
        line = r["name"] + (f" ({r['value']})" if r["value"].strip() else "")
        if r["notes"].strip():
            line += " — " + " ".join(r["notes"].split())
        lines.append("- " + line)
    return "\n".join(lines)
