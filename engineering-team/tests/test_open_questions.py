"""Open Questions block dependent work (ticket 17): unanswered Questions are kept in the Session,
fed into the Lead's next turn as UNANSWERED with the re-ask rule, closed by an answer, and the
answers are proposed as Memory updates. The domino-stand case, offline."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, prompt_text, tool_call  # noqa: E402
from test_assignments import custom  # noqa: E402
from test_change_sets import interrupt, resume  # noqa: E402
from test_crew import crew  # noqa: E402
from test_new_project import ROOT_README, SCAFFOLD, new_session  # noqa: E402
from test_session_chat import project, send, start  # noqa: E402

BED = {"question": "What is your printer's bed size?", "default": "220 x 220 mm"}
MEMORY = lambda text: StubLLM(default_response=f"<memory>\n{text}\n</memory>")  # noqa: E731


def record(root, pid, sid):
    return json.loads((root / pid / ".crew" / "sessions" / f"{sid}.json").read_text())


def lead_prompt(llms, n=0):
    return prompt_text(llms["Lead"].calls[n])


def test_domino_stand_scaffold_and_question_then_unrelated_message(projects_root, make_client):
    project(projects_root)
    (projects_root / "README.md").write_text(ROOT_README)
    # Reply 1: the Lead stages the scaffold (independent work) and asks for the bed size.
    llms = crew(Lead=[SCAFFOLD, tool_call("raise_question", BED),
                      "I proposed the scaffold; the stand waits for your bed size."])
    c = make_client(llms=llms)
    sid = new_session(c)
    ev = send(c, sid, "a stand for 28 dominoes")
    # Both come in the same reply: the Question card first, then the Change Set.
    assert custom(ev, "questions") == [{"questions": [
        {"number": 1, "text": BED["question"], "asked_by": "Lead", "default": "220 x 220 mm"}]}]
    intr = interrupt(ev)
    assert intr and "power meter/README.md" in {x["path"] for x in intr["metadata"]["changes"]}
    names = [e.get("name") or e["type"] for e in ev]
    assert names.index("questions") < len(names) - 1  # before the RUN_FINISHED interrupt
    assert c.get(f"/api/sessions/{sid}").json()["open_questions"][0]["text"] == BED["question"]

    # The user approves; the Questions stay open and move with the Session onto the new Project.
    resume(c, sid, intr["id"], "approved")
    rec = record(projects_root, "power meter", sid)
    assert [q["text"] for q in rec["open_questions"]] == [BED["question"]]
    assert rec["answered_questions"] == []

    # Restart; the user asks something else. The Lead re-asks (as the rule tells it to).
    llms2 = crew(Lead=[tool_call("raise_question", BED),
                       "The 3D files will be in mechanical/ once you tell me the bed size."])
    mem = StubLLM(default_response="NO_CHANGE")
    c2 = make_client(llms=llms2, memory_llm=mem)
    assert c2.get(f"/api/sessions/{sid}").json()["open_questions"][0]["text"] == BED["question"]
    ev2 = send(c2, sid, "where are the 3d model files?", run="r2")
    saw = lead_prompt(llms2)
    assert "UNANSWERED open Questions from your previous reply" in saw
    assert "1. What is your printer's bed size? (asked by Lead; suggested default: 220 x 220 mm)" in saw
    assert "if the new message does not answer a Question, raise it again with raise_question" in saw
    assert "instead of proceeding" in saw
    assert saw.index("UNANSWERED") < saw.index("where are the 3d model files?")
    # The Lead's instructions carry the rules too.
    for rule in ("do not take it as permission to go ahead", "use your defaults",
                 "the Workshop Profile, Memory, the Project Instructions", "to Research instead of asking"):
        assert rule in saw
    # Re-raised: it stays open; nothing was answered, so Memory got no answers.
    assert custom(ev2, "questions")[0]["questions"][0]["text"] == BED["question"]
    rec = record(projects_root, "power meter", sid)
    assert [q["text"] for q in rec["open_questions"]] == [BED["question"]]
    assert rec["answered_questions"] == []
    assert "Questions the Crew asked" not in prompt_text(mem.calls[-1])


def test_answer_closes_reaches_specialist_and_memory(projects_root, make_client):
    d = project(projects_root)
    llms = crew(Lead=[tool_call("raise_question", BED), "Waiting for your bed size.",
                      tool_call("delegate_to_specialist", {"specialist": "mechanical", "task": "Model the stand"}),
                      "Modelled for your bed."],
                Mechanical=["Stand modelled to fit 256 x 256 mm."])
    mem = MEMORY("Printer bed: 256 x 256 mm.")
    c = make_client(llms=llms, memory_llm=mem)
    sid = start(c)
    send(c, sid, "make a domino stand")
    assert record(projects_root, "widget", sid)["open_questions"][0]["text"] == BED["question"]
    # The first reply's Memory pass saw no answers yet (its proposal is discarded by the next message).
    assert "Questions the Crew asked" not in prompt_text(mem.calls[0])
    ev = send(c, sid, "My bed is 256 x 256 mm.", run="r2")  # sending discards that Change Set
    # The answer reaches the Specialist's Assignment.
    task = prompt_text(llms["Mechanical"].calls[0])
    assert "What is your printer's bed size?" in task and "My bed is 256 x 256 mm." in task
    # Closed, with the answer, and persisted.
    rec = record(projects_root, "widget", sid)
    assert rec["open_questions"] == []
    assert rec["answered_questions"] == [{"number": 1, "text": BED["question"], "asked_by": "Lead",
                                          "default": "220 x 220 mm", "answer": "My bed is 256 x 256 mm."}]
    # The Memory pass got the Question and the answer, and its update is in the next Change Set.
    asked = prompt_text(mem.calls[-1])
    assert "Questions the Crew asked, which the user's message answers:\n1. What is your printer's bed size?" in asked
    assert "The user's answer: My bed is 256 x 256 mm." in asked
    intr = interrupt(ev)
    assert ".crew/memory.md" in {x["path"] for x in intr["metadata"]["changes"]}
    resume(c, sid, intr["id"], "approved")
    assert (d / ".crew" / "memory.md").read_text() == "Printer bed: 256 x 256 mm.\n"


def test_defaults_message_closes_questions(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("raise_question", BED), "Waiting.", "Going on with 220 x 220 mm."])
    c = make_client(llms=llms)
    sid = start(c)
    send(c, sid, "make a stand")
    msg = "Use the suggested defaults for the open Questions:\n1. What is your printer's bed size? — 220 x 220 mm"
    send(c, sid, msg, run="r2")
    assert "UNANSWERED open Questions" in lead_prompt(llms, -1)
    rec = record(projects_root, "widget", sid)
    assert rec["open_questions"] == [] and rec["answered_questions"][0]["answer"] == msg
    send(c, sid, "thanks", run="r3")
    assert "UNANSWERED open Questions" not in lead_prompt(llms, -1)  # nothing open any more


def test_stopped_or_failed_reply_keeps_questions_open(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("raise_question", BED), "Waiting."])
    c = make_client(llms=llms)
    sid = start(c)
    send(c, sid, "make a stand")

    class Boom(StubLLM):
        def call(self, *a, **kw):
            raise RuntimeError("model down")

    c2 = make_client(llms={"Lead": Boom()})
    ev = send(c2, sid, "where are the files?", run="r2")
    assert any(e["type"] == "RUN_ERROR" for e in ev)
    assert [q["text"] for q in record(projects_root, "widget", sid)["open_questions"]] == [BED["question"]]
