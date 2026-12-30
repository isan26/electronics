"""The demo server (ticket 20): the app with the stub LLM and scripted replies, set up with the
domino-stand case so UI tickets can take screenshots without an API key."""
import importlib.util
import json
from pathlib import Path

from fastapi.testclient import TestClient

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "demo_server.py"


def load_demo():
    spec = importlib.util.spec_from_file_location("demo_server", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def active(c, pid):
    sessions = c.get(f"/api/projects/{pid}/sessions").json()["sessions"]
    return c.get(f"/api/sessions/{next(s['id'] for s in sessions if s['active'])}").json()


def test_demo_has_the_domino_stand_waiting_on_the_bed_size_question(tmp_path):
    c = TestClient(load_demo().build_demo(tmp_path))
    projects = {p["id"]: p for p in c.get("/api/projects").json()["projects"]}
    assert projects["domino-stand"]["title"] == "Domino Stand"
    assert len(projects) >= 3  # the picker has several cards
    # The scaffold was applied: the Project exists on disk and in the root README.
    assert (tmp_path / "domino-stand" / "AGENTS.md").is_file()
    assert "[Domino Stand]" in (tmp_path / "README.md").read_text()
    view = active(c, "domino-stand")
    assert view["pending_approval"] is None
    last = view["messages"][-1]
    assert last["role"] == "assistant"
    assert last["questions"] == [{"number": 1, "text": "What is your printer's bed size?",
                                  "asked_by": "Mechanical", "default": "220 × 220 mm"}]
    assert [a["role"] for a in last["crew"]["assignments"]] == ["Mechanical"]


def test_demo_has_a_project_with_a_pending_change_set(tmp_path):
    c = TestClient(load_demo().build_demo(tmp_path))
    pending = active(c, "fume-extractor")["pending_approval"]
    assert pending and {x["path"] for x in pending["changes"]} >= {"firmware/fan.ino"}
    assert pending["qa_report"]


def test_demo_tools_are_reported_missing_so_the_banners_show(tmp_path):
    c = TestClient(load_demo().build_demo(tmp_path))
    assert c.get("/api/cad/status").json()["available"] is False
    assert c.get("/api/kicad/status").json()["available"] is False


def test_demo_answers_new_messages_with_a_scripted_reply(tmp_path):
    c = TestClient(load_demo().build_demo(tmp_path))
    sid = c.post("/api/projects/domino-stand/sessions").json()["id"]
    body = {"threadId": sid, "runId": "r1", "state": {}, "messages": [{"id": "m1", "role": "user", "content": "hi"}],
            "tools": [], "context": [], "forwardedProps": {}}
    r = c.post("/api/agent", json=body, headers={"accept": "text/event-stream"})
    ev = [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]
    reply = "".join(e["delta"] for e in ev if e["type"] == "TEXT_MESSAGE_CONTENT")
    assert "demo" in reply.lower()


def test_demo_has_a_session_whose_message_carries_attachments(tmp_path):
    c = TestClient(load_demo().build_demo(tmp_path))
    view = active(c, "tile-counter")
    first = view["messages"][0]
    assert first["role"] == "user"
    assert {a["kind"] for a in first["attachments"]} == {"image", "pdf", "text"}
    img = next(a for a in first["attachments"] if a["kind"] == "image")
    r = c.get(f"/api/sessions/{view['id']}/attachments/{img['id']}")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"


def test_demo_has_a_pending_change_set_that_copies_an_attachment(tmp_path):
    c = TestClient(load_demo().build_demo(tmp_path))
    pending = active(c, "tile-counter")["pending_approval"]
    rows = {x["path"]: x for x in pending["changes"]}
    assert rows["docs/datasheets/A3144.pdf"]["from_attachment"] == "A3144-datasheet.pdf"
    assert "from_attachment" not in rows["README.md"]


def test_demo_has_an_assignment_that_received_named_attachments(tmp_path):
    c = TestClient(load_demo().build_demo(tmp_path))
    reply = active(c, "tile-counter")["messages"][1]
    [a] = reply["crew"]["assignments"]
    assert a["role"] == "Firmware" and a["attachments"] == ["A3144-datasheet.pdf", "tile-counter.ino"]
