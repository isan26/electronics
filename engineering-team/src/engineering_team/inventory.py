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

# How Items are kept, for every agent that writes the Inventory: the Storekeeper and the summariser.
ITEM_RULES = f"""Item rules for the Inventory (a CSV file with the header {','.join(COLUMNS)}):
- One Item per name and value, on one line of the CSV. The same thing kept in two places is one Item,
  with both places in its notes.
- Put a difference that matters, such as the package, into the name, e.g. LM358 (SOIC-8) next to
  LM358 (DIP-8).
- Leave value blank when it does not apply (e.g. a multimeter or a printer).
- Quantity, package, location, specs and anything else go into notes as free text ('~20',
  'a handful', 'blue drawer 3').
- Add to the matching Item instead of adding a second one for the same thing.
- Remove an Item when the user says none are left. Change a quantity only when the user says so;
  never guess what they have used.
- Keep every other Item as it is. Quote a field that contains a comma, a quote or a newline."""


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


def read_inventory(app_dir: Path | None) -> tuple[list[dict[str, str]], str | None]:
    """The Items on disk, and None; or, for a file that does not parse (hand-edited), no Items and
    the reason it does not."""
    try:
        return parse(read_inventory_text(app_dir)), None
    except ValueError as e:
        return [], str(e)


def render(rows: list[dict[str, str]]) -> str:
    """Items as readable lines for agent context."""
    lines = []
    for r in rows:
        line = r["name"] + (f" ({r['value']})" if r["value"].strip() else "")
        if r["notes"].strip():
            line += " — " + " ".join(r["notes"].split())
        lines.append("- " + line)
    return "\n".join(lines)
