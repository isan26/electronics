"""The hierarchical Crew: the Lead delegates to only the Specialists a request needs; QA runs last
on runs with changes. Driven through the Web API with stub LLMs, one per agent."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, prompt_text, tool_call  # noqa: E402
from test_session_chat import project, results, send, start  # noqa: E402

ROLES = ["Lead", "Electronics", "Firmware", "Research", "Mechanical", "PCB", "QA"]


def crew(**responses):
    return {r: StubLLM(responses=responses.get(r, []), default_response=f"{r} done.") for r in ROLES}


def steps(ev):
    return [e["stepName"] for e in ev if e["type"] == "STEP_STARTED"]


def ran(llms):
    return {r for r, l in llms.items() if l.calls}


def test_question_needing_one_specialist_runs_only_that_one(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Firmware", "task": "Which pin blinks?"}),
                      "Pin 13 blinks."],
                Firmware=["It is pin 13."])
    c = make_client(llms=llms)
    ev = send(c, start(c), "which pin blinks?")
    assert ran(llms) == {"Lead", "Firmware"}
    assert "It is pin 13." in results(ev)
    assert "Firmware" in steps(ev) and "Lead" in steps(ev)
    assert ev[-1]["type"] == "RUN_FINISHED" and not ev[-1].get("outcome")


def test_specialist_changes_then_qa_runs_last(projects_root, make_client):
    d = project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "electronics", "task": "Use 220 ohm"}),
                      "R1 changed."],
                Electronics=[tool_call("propose_change", {"path": "notes.txt", "content": "R1 is 220 ohm\n"}),
                             "Proposed R1 = 220 ohm."],
                QA=["QA: pass"])
    c = make_client(llms=llms)
    ev = send(c, start(c), "change R1 to 220 ohm")
    assert ran(llms) == {"Lead", "Electronics", "QA"}
    s = steps(ev)
    assert s.index("Electronics") < s.index("QA") and s[-1] == "QA"
    assert "notes.txt" in prompt_text(llms["QA"].calls[0])
    assert ev[-1]["outcome"]["type"] == "interrupt"
    assert (d / "notes.txt").read_text() == "resistor R1 is 330 ohm\n"
    texts = "".join(e.get("delta", "") for e in ev if e["type"] == "TEXT_MESSAGE_CONTENT")
    assert "QA: pass" in texts


def test_path_guard_covers_specialists(projects_root, make_client):
    project(projects_root)
    (projects_root / "secret.txt").write_text("other project")
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "PCB", "task": "read it"}), "ok"],
                PCB=[tool_call("read_file", {"path": "../secret.txt"}),
                     tool_call("propose_change", {"path": "../evil.txt", "content": "x"}), "done"])
    c = make_client(llms=llms)
    ev = send(c, start(c), "go")
    assert not any("other project" in r for r in results(ev))
    assert not (projects_root / "evil.txt").exists()
    assert ran(llms) == {"Lead", "PCB"}  # nothing staged, so no QA


def test_research_has_web_tools_and_others_do_not(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Research", "task": "x"}),
                      tool_call("delegate_to_specialist", {"specialist": "Mechanical", "task": "y"}), "ok"])
    c = make_client(llms=llms)
    send(c, start(c), "go")
    research, mech = prompt_text(llms["Research"].calls[0]), prompt_text(llms["Mechanical"].calls[0])
    assert "web_search" in research and "fetch_page" in research
    assert "web_search" not in mech and "fetch_page" not in mech
    assert "propose_change" in mech


def test_fetch_page_refuses_non_http(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Research", "task": "x"}), "ok"],
                Research=[tool_call("fetch_page", {"url": "file:///etc/passwd"}), "done"])
    c = make_client(llms=llms)
    ev = send(c, start(c), "go")
    assert any(r.startswith("Refused") for r in results(ev))
