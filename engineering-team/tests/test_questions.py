"""Questions (ticket 16): a Specialist or the Lead raises a Question instead of guessing; the
reply ends with a CUSTOM `questions` event, and the Questions are saved on the reply."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import prompt_text, tool_call  # noqa: E402
from test_assignments import custom  # noqa: E402
from test_crew import crew, ran  # noqa: E402
from test_session_chat import project, results, send, start  # noqa: E402

BED = {"question": "What is your printer's bed size?", "default": "220 x 220 mm"}


def saved(projects_root, sid):
    return json.loads((projects_root / "widget" / ".crew" / "sessions" / f"{sid}.json").read_text())


def test_specialist_question_ends_assignment_and_reply(projects_root, make_client):
    d = project(projects_root)
    llms = crew(
        Lead=[tool_call("delegate_to_specialist", {"specialist": "mechanical", "task": "Model the stand"}),
              tool_call("delegate_to_specialist", {"specialist": "pcb", "task": "Lay out the board"}),
              "Mechanical needs your bed size before modelling the stand."],
        Mechanical=[tool_call("raise_question", BED),
                    tool_call("propose_change", {"path": "mechanical/stand.txt", "content": "220 bed\n"}),
                    "Waiting on Question 1 (bed size). Assumption: PLA."],
    )
    c = make_client(llms=llms)
    sid = start(c)
    ev = send(c, sid, "make a domino stand")

    # The Specialist's other tools are refused after its Question: nothing was staged.
    assert "Tool execution blocked by hook. Tool: propose_change" in prompt_text(llms["Mechanical"].calls[-1])
    assert not (d / ".crew" / "staging" / "files" / "mechanical" / "stand.txt").exists()
    # Its Assignment ended, and the Lead was told it is waiting.
    finished = custom(ev, "assignment_finished")
    assert [(a["role"], a["status"]) for a in finished] == [("Mechanical", "done")]
    assert "Waiting on Question 1" in finished[0]["answer"]
    lead_saw = prompt_text(llms["Lead"].calls[1])
    assert "Mechanical is waiting on Question(s) 1" in lead_saw
    # No further delegation after the Question: PCB never ran, and QA had nothing to review.
    assert ran(llms) == {"Lead", "Mechanical"}
    assert any("A Question for the user is open" in r for r in results(ev))
    # The reply ends with the questions event and no Change Set.
    q = custom(ev, "questions")
    assert q == [{"questions": [{"number": 1, "text": BED["question"], "asked_by": "Mechanical",
                                 "default": "220 x 220 mm"}]}]
    names = [e.get("name") or e["type"] for e in ev]
    assert names.index("questions") > names.index("TEXT_MESSAGE_END")
    assert ev[-1]["type"] == "RUN_FINISHED" and not ev[-1].get("outcome")
    # Saved on the reply message, and returned with the Session.
    msgs = saved(projects_root, sid)["messages"]
    assert msgs[-1]["role"] == "assistant" and msgs[-1]["questions"] == q[0]["questions"]
    assert c.get(f"/api/sessions/{sid}").json()["messages"][-1]["questions"] == q[0]["questions"]


def test_lead_question_without_default(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("raise_question", {"question": "Which board: Uno or ESP32?"}),
                      tool_call("raise_question", {"question": "Supply voltage?", "default": "5 V USB"}),
                      "I need two answers before I start."])
    c = make_client(llms=llms)
    sid = start(c)
    ev = send(c, sid, "build a blinker")
    assert ran(llms) == {"Lead"}
    assert custom(ev, "questions") == [{"questions": [
        {"number": 1, "text": "Which board: Uno or ESP32?", "asked_by": "Lead", "default": None},
        {"number": 2, "text": "Supply voltage?", "asked_by": "Lead", "default": "5 V USB"}]}]
    assert len(saved(projects_root, sid)["messages"][-1]["questions"]) == 2


def test_next_turn_sees_the_questions_and_starts_fresh(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("raise_question", BED), "Waiting for your bed size.", "Thanks, noted."])
    c = make_client(llms=llms)
    sid = start(c)
    send(c, sid, "make a stand")
    ev = send(c, sid, "Use the suggested defaults: 1. 220 x 220 mm", run="r2")
    assert "[Question 1 (asked by Lead): What is your printer's bed size? Suggested default: 220 x 220 mm]" \
        in prompt_text(llms["Lead"].calls[-1])
    assert custom(ev, "questions") == []  # this reply raised none
    assert "questions" not in saved(projects_root, sid)["messages"][-1]


def test_qa_has_no_question_tool_and_others_do(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "electronics", "task": "R1"}), "ok"],
                Electronics=[tool_call("propose_change", {"path": "notes.txt", "content": "R1 220\n"}), "done"],
                QA=["QA: pass"])
    c = make_client(llms=llms)
    send(c, start(c), "go")
    assert "raise_question" in prompt_text(llms["Lead"].calls[0])
    assert "raise_question" in prompt_text(llms["Electronics"].calls[0])
    assert "raise_question" not in prompt_text(llms["QA"].calls[0])
