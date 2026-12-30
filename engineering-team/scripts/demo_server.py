"""Demo server: the app with the stub LLM, fake FreeCAD/KiCad and scripted replies, so the UI can
be shown and screenshotted without an API key.

    uv run python scripts/demo_server.py               # http://127.0.0.1:8766/, data in a temp folder
    uv run python scripts/demo_server.py --port 8800 --root /tmp/demo

It builds a throwaway repository with these Projects:

- **Domino Stand** (the mockups' case): created through a new-Project Session whose scaffold
  Change Set was approved; then the Lead delegated to Mechanical, which is waiting on the
  bed-size Question.
- **Fume Extractor**: a Session with a pending Change Set (QA pass) waiting for approval.
- **Tile Counter**: a message with three Attachments (a sketch image, a PDF datasheet and a sketch
  file) and the Lead's reply (ticket 25), which delegated to Firmware with two of them named
  (ticket 27); then a pending Change Set that keeps the datasheet in the
  Project as a copy of the Attachment (ticket 28).
- **Bench Power Supply**: a plain Project, so the picker has several cards.

FreeCAD and KiCad are reported missing, so their banners show. Any new message gets a short
scripted reply; no model is called. Build the frontend first (`cd frontend && npm run build`).
Later UI tickets add their scenes to `build_demo`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import struct
import zlib
from collections import deque
from pathlib import Path

os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
for _k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
    os.environ.pop(_k, None)

APP_DIR = Path(__file__).resolve().parents[1]  # engineering-team/
sys.path[:0] = [str(APP_DIR / "src"), str(APP_DIR / "tests")]  # the stub LLM and fakes live in tests/

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from engineering_team.app import create_app  # noqa: E402
from engineering_team.config import Settings  # noqa: E402
from fake_cad import FakeCad  # noqa: E402
from fake_kicad import FakeFirmware, FakeKiCad, FakeKiCadCli  # noqa: E402
from stub_llm import StubLLM, tool_call  # noqa: E402

ROLES = ["Lead", "Electronics", "Firmware", "Research", "Mechanical", "PCB", "QA"]
DEMO_REPLY = ("This is the demo server: a scripted reply, no model was called. "
              "Run `uv run engineering-team` with an API key for the real Crew.")

ROOT_README = """# Electronics

An index of the electronics projects in this repository.

| Project | Description |
| --- | --- |
| [Bench Power Supply](#bench-power-supply) | An adjustable 0–30 V, 3 A lab supply built around an LM317 and a buck pre-regulator |
| [Fume Extractor](#fume-extractor) | A solder fume extractor with a PWM fan, a speed knob and an ATtiny85 controller |
| [Tile Counter](#tile-counter) | Counts domino tiles on a tray with a hall sensor |

## [Bench Power Supply](bench-power-supply/)

An adjustable lab supply.

## [Fume Extractor](fume-extractor/)

A solder fume extractor.

## [Tile Counter](tile-counter/)

Counts domino tiles.
"""

WORKSHOP = """# Workshop Profile

## Printers

- (unknown: the Crew will ask)

## Preferences

- Metric units.
"""

DOMINO_ASK = ("Create a stand for domino tiles. It should hold up to 10 tiles, each 25 × 50 × 10 mm, "
              "in two tiered rows.")
DOMINO_SCAFFOLD = tool_call("propose_new_project", {
    "folder": "domino-stand", "title": "Domino Stand",
    "description": "A 3D-printed stand that holds 10 domino tiles in two tiered rows",
    "agents_md": "Use metric units. Parts are printed in PLA on an FDM printer.",
    "glossary": "# Glossary\n\n- **Tile**: one domino, 25 × 50 × 10 mm"})
DOMINO_SCAFFOLD_REPLY = (
    "I've proposed the new Project, `domino-stand/`, with its README, Project Instructions and a "
    "glossary entry for **Tile**. Approve the scaffold and I'll hand the model to Mechanical.")
DOMINO_GO = "Approved. Go ahead and model the stand."
DOMINO_DELEGATE = tool_call("delegate_to_specialist", {
    "specialist": "mechanical",
    "task": "Model a two-row stand for 10 tiles (25 × 50 × 10 mm) as a Parametric Model and export STL and STEP."})
BED = {"question": "What is your printer's bed size?", "default": "220 × 220 mm"}
DOMINO_REPLY = """Mechanical needs one answer before it models the stand.

- Plan: two tiered rows of 5, about 136 × 70 mm, with a 15° lean.
- 1 mm slot clearance, so tiles drop in without sticking.

**Assumption:** PLA with a 0.4 mm nozzle."""

FAN_INO = """// Fume extractor fan controller (ATtiny85)
const int FAN = 0;  // PB0, OC0A
const int KNOB = A1;
const int MIN_DUTY = 60;  // Minimum Running Duty

void setup() { pinMode(FAN, OUTPUT); }

void loop() {
  int duty = map(analogRead(KNOB), 0, 1023, 0, 255);
  analogWrite(FAN, duty < 8 ? 0 : max(duty, MIN_DUTY));
  delay(20);
}
"""


TILE_ASK = "Here's my tray sketch, the sensor datasheet and the sketch so far. Can you check the pin for the hall sensor?"
TILE_INO = """// Tile counter: one A3144 hall sensor per slot
const int HALL = 2;  // PB2
void setup() { pinMode(HALL, INPUT_PULLUP); }
void loop() {}
"""
TILE_REPLY = """I read `tile-counter.ino`: the sensor is on **PB2** with the internal pull-up, which suits the
A3144's open-collector output.

- The datasheet runs the A3144 from 4.5 V to 24 V, so the ATtiny's 5 V rail is fine.
- In the tray sketch the sensor sits under the centre slot; keep the magnet within about 5 mm."""


TILE_KEEP = "Keep the datasheet in the Project, next to the README."
TILE_KEEP_REPLY = "I copied your datasheet to `docs/datasheets/A3144.pdf` and linked it from the README."
TILE_README = """# Tile Counter

Counts domino tiles.

## Datasheets

- [A3144 hall sensor](docs/datasheets/A3144.pdf)
"""


def sketch_png(w: int = 160, h: int = 120) -> bytes:
    """A small tray sketch: pale paper with a grid of tile slots, as a PNG (no imaging library)."""
    rows = []
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            line = (x % 32 in (0, 1) or y % 40 in (0, 1)) and 8 <= x < w - 8 and 8 <= y < h - 8
            row += bytes((40, 70, 140) if line else (246, 242, 230))
        rows.append(bytes(row))
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def datasheet_pdf() -> bytes:
    """A one-page PDF with a title line."""
    text = b"BT /F1 18 Tf 72 720 Td (A3144 Hall-effect sensor: datasheet) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(text) + text + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for n, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % off for off in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


class Script:
    """One stub LLM per Crew role; each takes scripted responses queued for the next step, then
    falls back to the demo reply."""

    def __init__(self) -> None:
        self.queues = {r: deque() for r in ROLES}
        self.llms = {r: StubLLM(responder=self._responder(r),
                                default_response=DEMO_REPLY if r == "Lead" else f"{r}: done.")
                     for r in ROLES}
        self.memory = StubLLM(default_response="NO_CHANGE")

    def _responder(self, role: str):
        def respond(messages, response_model):
            q = self.queues[role]
            if q:
                return q.popleft()
            return DEMO_REPLY if role == "Lead" else ("QA: pass" if role == "QA" else f"{role}: done.")
        return respond

    def queue(self, **responses: list[str]) -> None:
        for role, items in responses.items():
            self.queues[role].extend(items)

    def factory(self, role: str):
        return self.memory if role == "Memory" else self.llms.get(role, self.llms["Lead"])


def _send(c: TestClient, sid: str, text: str, run: str, attachments: list[str] | None = None) -> list[dict]:
    body = {"threadId": sid, "runId": run, "state": {}, "messages": [{"id": run, "role": "user", "content": text}],
            "tools": [], "context": [], "forwardedProps": {"attachments": attachments or []}}
    r = c.post("/api/agent", json=body, headers={"accept": "text/event-stream"})
    r.raise_for_status()
    return [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]


def _interrupt_id(ev: list[dict]) -> str:
    outcome = ev[-1].get("outcome") or {}
    assert outcome.get("type") == "interrupt", f"expected a Change Set, got {ev[-1]}"
    return outcome["interrupts"][0]["id"]


def _approve(c: TestClient, sid: str, interrupt_id: str) -> None:
    body = {"threadId": sid, "runId": "approve", "state": {}, "messages": [], "tools": [], "context": [],
            "forwardedProps": {}, "resume": [{"interruptId": interrupt_id, "status": "resolved",
                                              "payload": {"decision": "approved"}}]}
    c.post("/api/agent", json=body, headers={"accept": "text/event-stream"}).raise_for_status()


def _project(root: Path, folder: str, title: str, text: str) -> None:
    d = root / folder
    d.mkdir()
    (d / "README.md").write_text(f"# {title}\n\n{text}\n")
    (d / "AGENTS.md").write_text("Use metric units.\n")


def build_demo(root: Path) -> FastAPI:
    """Fill `root` with the demo repository, play the scripted Sessions, and return the app."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text(ROOT_README)
    _project(root, "bench-power-supply", "Bench Power Supply", "An adjustable lab supply.")
    _project(root, "fume-extractor", "Fume Extractor", "A solder fume extractor.")
    (root / "fume-extractor" / "firmware").mkdir()
    _project(root, "tile-counter", "Tile Counter", "Counts domino tiles.")
    # The app folder: the real frontend build, and a demo Workshop Profile (never the user's own).
    app_dir = root / "engineering-team"
    app_dir.mkdir()
    (app_dir / "frontend").symlink_to(APP_DIR / "frontend", target_is_directory=True)
    (app_dir / "workshop.md").write_text(WORKSHOP)

    script = Script()
    app = create_app(Settings(projects_root=root, app_dir=app_dir), llm_factory=script.factory,
                     cad=FakeCad(available=False), kicad=FakeKiCad(available=False),
                     kicad_cli=FakeKiCadCli(present=False), firmware=FakeFirmware(pio=False, arduino=False))
    c = TestClient(app)

    # Domino Stand: a new-Project Session, scaffold approved, then Mechanical asks for the bed size.
    sid = c.post("/api/sessions").json()["id"]
    script.queue(Lead=[DOMINO_SCAFFOLD, DOMINO_SCAFFOLD_REPLY], QA=["QA: pass\n\nThe scaffold is complete."])
    _approve(c, sid, _interrupt_id(_send(c, sid, DOMINO_ASK, "d1")))
    script.queue(Lead=[DOMINO_DELEGATE, DOMINO_REPLY],
                 Mechanical=[tool_call("read_file", {"path": "README.md"}), tool_call("raise_question", BED),
                             "Waiting on Question 1 (bed size). Assumption: PLA, 0.4 mm nozzle."])
    _send(c, sid, DOMINO_GO, "d2")

    # Fume Extractor: a Change Set from Firmware, reviewed by QA, waiting for approval.
    sid = c.post("/api/projects/fume-extractor/sessions").json()["id"]
    script.queue(
        Lead=[tool_call("delegate_to_specialist", {"specialist": "firmware",
                                                   "task": "Write the fan controller sketch with a Minimum Running Duty."}),
              "Firmware wrote the fan controller. Review the Change Set below."],
        Firmware=[tool_call("propose_change", {"path": "firmware/fan.ino", "content": FAN_INO}),
                  tool_call("propose_change", {"path": "README.md", "content":
                            "# Fume Extractor\n\nA solder fume extractor.\n\n## Firmware\n\n`firmware/fan.ino`: PWM fan with a speed knob.\n"}),
                  "Proposed firmware/fan.ino and a README section."],
        QA=["QA: pass\n\nThe sketch clamps the duty to the Minimum Running Duty and stops below 8."])
    _interrupt_id(_send(c, sid, "Write the fan controller firmware.", "f1"))

    # Tile Counter: a message with Attachments (image, PDF, text) and the Lead's reply.
    sid = c.post("/api/projects/tile-counter/sessions").json()["id"]
    ids = []
    for name, data in [("tray-sketch.png", sketch_png()), ("A3144-datasheet.pdf", datasheet_pdf()),
                       ("tile-counter.ino", TILE_INO.encode())]:
        r = c.post(f"/api/sessions/{sid}/attachments", files={"file": (name, data)})
        r.raise_for_status()
        ids.append(r.json()["id"])
    script.queue(Lead=[tool_call("delegate_to_specialist", {
                           "specialist": "firmware", "task": "Check the hall sensor's pin against the datasheet.",
                           "attachments": ["A3144-datasheet.pdf", "tile-counter.ino"]}), TILE_REPLY],
                 Firmware=["The sensor is on PB2 with the internal pull-up, which suits the A3144's "
                           "open-collector output. Supply range 4.5–24 V covers the 5 V rail."])
    _send(c, sid, TILE_ASK, "t1", ids)
    script.queue(Lead=[tool_call("copy_attachment", {"attachment": "A3144-datasheet.pdf",
                                                     "path": "docs/datasheets/A3144.pdf"}),
                       tool_call("propose_change", {"path": "README.md", "content": TILE_README}),
                       TILE_KEEP_REPLY],
                 QA=["QA: pass\n\nThe datasheet is a copy of the user's Attachment; the README links to it."])
    _interrupt_id(_send(c, sid, TILE_KEEP, "t2"))
    return app


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--root", type=Path, help="folder for the demo repository (default: a new temp folder)")
    ap.add_argument("--no-file-processing", action="store_true",
                    help="act as if crewai's file-processing extra were missing (shows the fallback banner)")
    a = ap.parse_args()
    if a.no_file_processing:
        sys.modules["crewai_files"] = None  # `import crewai_files` now fails, as without the extra
    if not (APP_DIR / "frontend" / "dist" / "index.html").is_file():
        sys.exit("Build the frontend first: cd frontend && npm run build")
    root = a.root or Path(tempfile.mkdtemp(prefix="engineering-team-demo-"))
    if a.root and a.root.exists() and any(a.root.iterdir()):
        sys.exit(f"{a.root} is not empty")
    app = build_demo(root)
    print(f"Demo repository: {root}\nServing http://{a.host}:{a.port}/ (stub LLM, no API key)")
    import uvicorn
    uvicorn.run(app, host=a.host, port=a.port)


if __name__ == "__main__":
    main()
