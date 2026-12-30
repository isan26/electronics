"""The app for the browser tests (frontend/e2e): a stub Crew, no API key, in a temporary repository.

Usage: uv run python scripts/e2e_server.py --port 8793 --root /tmp/some-empty-folder [--slow 4]

The Crew is scripted by the user's message, so each test picks its scenario by what it sends:

- a message with "blink": the Lead hands it to Firmware, which takes `--slow` seconds and then
  proposes firmware/blink.ino; QA passes it, and the Lead replies.
- the first message of a Draft: the Lead takes `--slow` seconds, then proposes the new Project
  "Desk Lamp" (folder desk-lamp).
- a message with "long": the Lead answers at once with a reply long enough to scroll the page.
- anything else: the Lead answers at once.

In a Workshop Session the Storekeeper answers instead:

- a message with "resistor": it proposes the Inventory with a `Resistor,220R` Item added.
- a message with "op-amp": it names the LM358s.
- a message with "unreadable": it asks what is printed on the underside, and a reply with "J3Y"
  gets its answer.
- anything else: it answers at once.

The app dir starts with a Workshop Profile (one preference) and an Inventory of four Items.

The repository starts with Projects blink-a, blink-b, blink-c and notes, one per test file or test
that needs a fresh one.
"""
import argparse
import os
import sys
import time
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR / "tests"))
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from stub_llm import StubLLM, tool_call  # noqa: E402
from fake_cad import FakeCad  # noqa: E402
from fake_kicad import FakeFirmware, FakeKiCad, FakeKiCadCli  # noqa: E402
from engineering_team.app import create_app  # noqa: E402
from engineering_team.config import Settings  # noqa: E402

BLINK_INO = "void setup() { pinMode(13, OUTPUT); }\nvoid loop() { digitalWrite(13, !digitalRead(13)); delay(250); }\n"
BLINK_REPLY = "Firmware wrote firmware/blink.ino: the LED now blinks every 250 ms. Review the Change Set below."
LONG_REPLY = "\n\n".join(f"Paragraph {n}: the stand's base is 100 mm wide and holds ten tiles." for n in range(1, 31))
KEEPER_REPLY = "I've proposed adding the 220R resistors to the Inventory. Review the Change Set below."
WORKSHOP_MD = "# Workshop Profile\n\n## Preferences\n\n- Through-hole where possible.\n"
INVENTORY_CSV = """name,value,notes
Ceramic capacitor,100nF,"~50, 0805, blue drawer 3"
LM358 (DIP-8),,"4 pcs, drawer 1"
Prusa MK4,,"bed 250 x 210 x 220 mm"
Resistor,10k,"a handful, 1/4 W, drawer 3"
"""
LAMP_REPLY = "I've proposed the new Project, `desk-lamp/`. Approve the scaffold to create it."


def first_step(messages) -> bool:
    """The agent's first call in its task (later calls follow a tool's result)."""
    return "Begin!" in messages[-1]["content"]


def crew(slow: float, app_dir: Path):
    def lead(messages, response_model):
        last = messages[-1]["content"]
        if not first_step(messages):
            return LAMP_REPLY if "propose_new_project" in str(messages) else BLINK_REPLY
        if "long" in last.lower():
            return LONG_REPLY
        if "blink" in last.lower():
            return tool_call("delegate_to_specialist", {"specialist": "firmware", "task": "Make the LED blink every 250 ms."})
        if "propose_new_project" in str(messages[0]["content"]):  # a Draft: the scaffold
            time.sleep(slow)
            return tool_call("propose_new_project", {
                "folder": "desk-lamp", "title": "Desk Lamp", "description": "A USB-C desk lamp with a dimmer",
                "agents_md": "Use metric units.", "glossary": "# Glossary\n\n- **Dimmer**: the brightness knob"})
        return "Noted."

    def firmware(messages, response_model):
        if not first_step(messages):
            return "Proposed firmware/blink.ino."
        time.sleep(slow)
        return tool_call("propose_change", {"path": "firmware/blink.ino", "content": BLINK_INO})

    def storekeeper(messages, response_model):
        last = messages[-1]["content"].lower()
        if not first_step(messages):
            return "I need the underside marking to tell." if "unreadable" in str(messages).lower() else KEEPER_REPLY
        if "j3y" in last:  # before "unreadable": the answer's prompt holds the earlier messages
            return "With J3Y on the underside it is an S8050 transistor (fairly sure)."
        if "unreadable" in last:
            return tool_call("raise_question", {"question": "What is printed on the underside?", "default": None})
        if "resistor" in last:
            current = (app_dir / "inventory.csv").read_text()
            return tool_call("propose_change", {"path": "@engineering-team/inventory.csv",
                                                "content": current + 'Resistor,220R,"~30, drawer 2"\n'})
        if "op-amp" in last:
            return "You have LM358 (DIP-8) op-amps: 4 pcs, in drawer 1."
        return "Noted."

    llms = {"Lead": StubLLM(responder=lead), "Storekeeper": StubLLM(responder=storekeeper),
            "Firmware": StubLLM(responder=firmware),
            "QA": StubLLM(default_response="QA: pass\n\nThe sketch blinks pin 13 every 250 ms.")}
    memory = StubLLM(default_response="NO_CHANGE")
    return lambda role: memory if role == "Memory" else llms.get(role, StubLLM(default_response=f"{role}: done."))


def build(root: Path, slow: float):
    root.mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text("# Electronics\n\nThe browser tests' repository.\n")
    for name in ("blink-a", "blink-b", "blink-c", "notes"):
        (root / name).mkdir()
        (root / name / "README.md").write_text(f"# {name}\n\nAn LED that blinks.\n")
    app_dir = root / "engineering-team"
    app_dir.mkdir()
    (app_dir / "frontend").symlink_to(APP_DIR / "frontend", target_is_directory=True)
    (app_dir / "workshop.md").write_text(WORKSHOP_MD)
    (app_dir / "inventory.csv").write_text(INVENTORY_CSV)
    return create_app(Settings(projects_root=root, app_dir=app_dir), llm_factory=crew(slow, app_dir),
                      cad=FakeCad(available=False), kicad=FakeKiCad(available=False),
                      kicad_cli=FakeKiCadCli(present=False), firmware=FakeFirmware(pio=False, arduino=False))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--port", type=int, default=8793)
    ap.add_argument("--root", type=Path, required=True, help="an empty or missing folder for the repository")
    ap.add_argument("--slow", type=float, default=4.0, help="seconds Firmware (or a Draft's Lead) takes")
    a = ap.parse_args()
    if not (APP_DIR / "frontend" / "dist" / "index.html").is_file():
        sys.exit("Build the frontend first: cd frontend && npm run build")
    if a.root.exists() and any(a.root.iterdir()):
        sys.exit(f"{a.root} is not empty")
    import uvicorn
    uvicorn.run(build(a.root, a.slow), host="127.0.0.1", port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
