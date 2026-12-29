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
