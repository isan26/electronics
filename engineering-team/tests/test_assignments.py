"""Assignment lifecycle events on the agent stream, for the Crew panel (ticket 12)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import tool_call  # noqa: E402
from test_crew import crew  # noqa: E402
from test_session_chat import project, send, start  # noqa: E402


def custom(ev, name):
    return [e["value"] for e in ev if e["type"] == "CUSTOM" and e["name"] == name]


def test_one_delegation_emits_assignment_lifecycle(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "firmware", "task": "Which pin blinks?"}),
                      "Pin 13 blinks."],
                Firmware=[tool_call("read_file", {"path": "README.md"}), "It is pin 13."])
    c = make_client(llms=llms)
    ev = send(c, start(c), "which pin blinks?")
    [started] = custom(ev, "assignment_started")
    assert started["role"] == "Firmware" and started["task"] == "Which pin blinks?" and started["id"]
    [finished] = custom(ev, "assignment_finished")
    assert finished == {"id": started["id"], "role": "Firmware", "status": "done", "answer": "It is pin 13."}
    calls = [c for c in custom(ev, "assignment_tool_call") if c["role"] == "Firmware"]
    assert [(c["assignment_id"], c["name"], c["args"]) for c in calls] == [
        (started["id"], "read_file", {"path": "README.md"})]
    [result] = [r for r in custom(ev, "assignment_tool_result") if r["tool_call_id"] == calls[0]["tool_call_id"]]
    assert result["assignment_id"] == started["id"] and "blinking widget" in result["result"]
    pos = {(e["name"], e["value"].get("role")): i for i, e in enumerate(ev) if e["type"] == "CUSTOM"}
    assert (pos[("assignment_started", "Firmware")] < pos[("assignment_tool_call", "Firmware")]
            < pos[("assignment_finished", "Firmware")])


def test_two_delegations_to_one_specialist_are_two_assignments(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Research", "task": "Find part A"}),
                      tool_call("delegate_to_specialist", {"specialist": "Research", "task": "Find part B"}),
                      "Both found."],
                Research=[tool_call("list_files", {"path": "."}), "A found.", "B found."])
    c = make_client(llms=llms)
    ev = send(c, start(c), "find parts")
    started = custom(ev, "assignment_started")
    assert [(s["role"], s["task"]) for s in started] == [("Research", "Find part A"), ("Research", "Find part B")]
    assert started[0]["id"] != started[1]["id"]
    finished = custom(ev, "assignment_finished")
    assert [(f["id"], f["answer"]) for f in finished] == [(started[0]["id"], "A found."), (started[1]["id"], "B found.")]
    [call] = [c for c in custom(ev, "assignment_tool_call") if c["name"] == "list_files"]
    assert call["assignment_id"] == started[0]["id"]


def test_lead_tool_calls_are_attributed_to_the_lead(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("read_file", {"path": "notes.txt"}),
                      tool_call("delegate_to_specialist", {"specialist": "PCB", "task": "look"}), "ok"],
                PCB=[tool_call("search_files", {"query": "R1"}), "found"])
    c = make_client(llms=llms)
    ev = send(c, start(c), "go")
    calls = {c["name"]: c for c in custom(ev, "assignment_tool_call")}
    assert calls["read_file"]["role"] == "Lead" and calls["read_file"]["assignment_id"] is None
    assert calls["delegate_to_specialist"]["role"] == "Lead" and calls["delegate_to_specialist"]["assignment_id"] is None
    [pcb] = custom(ev, "assignment_started")
    assert calls["search_files"]["role"] == "PCB" and calls["search_files"]["assignment_id"] == pcb["id"]
    results = {r["tool_call_id"]: r for r in custom(ev, "assignment_tool_result")}
    assert results[calls["read_file"]["tool_call_id"]]["assignment_id"] is None
    assert results[calls["search_files"]["tool_call_id"]]["assignment_id"] == pcb["id"]
    # the plain AG-UI tool-call events are still streamed
    assert sum(e["type"] == "TOOL_CALL_START" for e in ev) == 3


def test_qa_review_is_an_assignment(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("propose_change", {"path": "notes.txt", "content": "R1 is 220 ohm\n"}), "Changed."],
                QA=["QA: pass"])
    c = make_client(llms=llms)
    ev = send(c, start(c), "change R1")
    [qa] = custom(ev, "assignment_started")
    assert qa["role"] == "QA" and "notes.txt" in qa["task"]
    assert custom(ev, "assignment_finished") == [{"id": qa["id"], "role": "QA", "status": "done", "answer": "QA: pass"}]


def test_unknown_specialist_makes_no_assignment(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Chef", "task": "cook"}), "ok"])
    c = make_client(llms=llms)
    ev = send(c, start(c), "go")
    assert custom(ev, "assignment_started") == [] and custom(ev, "assignment_finished") == []


# --- ticket 13: saved Assignments ---------------------------------------------------------

def test_assignments_saved_with_reply_and_survive_restart(projects_root, make_client):
    import json
    from stub_llm import StubLLM
    root = project(projects_root)
    llms = crew(Lead=[tool_call("read_file", {"path": "README.md"}),
                      tool_call("delegate_to_specialist", {"specialist": "firmware", "task": "Which pin?"}),
                      "Pin 13."],
                Firmware=[tool_call("read_file", {"path": "README.md"}), "It is pin 13."])
    c = make_client(llms=llms)
    sid = start(c)
    send(c, sid, "which pin?")
    view = make_client(StubLLM()).get(f"/api/sessions/{sid}").json()  # restart: a fresh app
    user, reply = view["messages"]
    assert "crew" not in user
    saved = reply["crew"]
    assert [c["name"] for c in saved["lead_calls"]] == ["read_file"] and saved["lead_calls"][0]["done"]
    [a] = saved["assignments"]
    assert (a["role"], a["task"], a["status"], a["answer"]) == ("Firmware", "Which pin?", "done", "It is pin 13.")
    assert [(x["name"], x["args"], x["done"]) for x in a["calls"]] == [("read_file", {"path": "README.md"}, True)]
    on_disk = json.loads((root / ".crew/sessions" / f"{sid}.json").read_text())
    assert on_disk["messages"][1]["crew"] == saved


def test_old_session_file_without_assignments_loads(projects_root, make_client):
    import json
    from stub_llm import StubLLM
    root = project(projects_root)
    sid = "ab" * 16
    d = root / ".crew/sessions"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{sid}.json").write_text(json.dumps({
        "id": sid, "project_id": "widget", "created": "2026-01-01T00:00:00.000000",
        "history_file": None, "title": "old", "interrupt_id": None, "notes": [],
        "messages": [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]}))
    c = make_client(StubLLM())
    view = c.get(f"/api/sessions/{sid}").json()
    assert [m["content"] for m in view["messages"]] == ["hi", "hello"]
    assert all("crew" not in m for m in view["messages"])
    assert any(s["id"] == sid for s in c.get("/api/projects/widget/sessions").json()["sessions"])
