"""QA's full report goes to the Crew panel and the Change Set card; the reply keeps a one-line verdict."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, tool_call  # noqa: E402
from test_change_sets import interrupt  # noqa: E402
from test_crew import crew  # noqa: E402
from test_session_chat import project, send, start, text  # noqa: E402

from engineering_team.session import qa_verdict  # noqa: E402

REPORT = ("QA: pass\n\n## Findings\n- R1 at 220 ohm keeps the LED under 15 mA.\n"
          "- Proposed fix: add a note on tolerance. UNIQUE-DETAIL-42")


def run(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[tool_call("propose_change", {"path": "notes.txt", "content": "R1 is 220 ohm\n"}),
                      "R1 changed."],
                QA=[REPORT])
    c = make_client(llms=llms)
    sid = start(c)
    return c, sid, send(c, sid, "change R1")


def test_reply_keeps_only_a_one_line_verdict(projects_root, make_client):
    c, sid, ev = run(projects_root, make_client)
    streamed = text(ev)
    assert "UNIQUE-DETAIL-42" not in streamed and "QA: pass" in streamed
    saved = c.get(f"/api/sessions/{sid}").json()["messages"][-1]
    assert "UNIQUE-DETAIL-42" not in saved["content"]
    assert saved["content"].rstrip().splitlines()[-1].startswith("QA: pass")
    qa = [a for a in saved["crew"]["assignments"] if a["role"] == "QA"]
    assert len(qa) == 1 and "UNIQUE-DETAIL-42" in qa[0]["answer"]


def test_report_in_approval_data(projects_root, make_client):
    _, _, ev = run(projects_root, make_client)
    md = interrupt(ev)["metadata"]
    assert md["qa_report"] == REPORT and md["changes"]


def test_report_survives_a_restart(projects_root, make_client):
    _, sid, _ = run(projects_root, make_client)
    view = make_client(StubLLM()).get(f"/api/sessions/{sid}").json()  # fresh app
    assert view["pending_approval"]["qa_report"] == REPORT
    qa = [a for a in view["messages"][-1]["crew"]["assignments"] if a["role"] == "QA"]
    assert "UNIQUE-DETAIL-42" in qa[0]["answer"]


def test_verdict_line():
    assert qa_verdict("QA: fail\nbad").startswith("QA: fail")
    assert qa_verdict("**QA: Pass**").startswith("QA: pass")
    assert qa_verdict("looks fine").startswith("QA: see report")
