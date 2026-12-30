"""The Stop button (ticket 15): POST /api/sessions/{id}/stop ends the running reply.

The stub LLM blocks mid-reply (a response that waits on a threading.Event) so the test can
call Stop from another thread while the stream is open. Every wait has a timeout."""
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, tool_call  # noqa: E402
from test_assignments import custom  # noqa: E402
from test_change_sets import PROPOSALS, interrupt, resume  # noqa: E402
from test_crew import crew  # noqa: E402
from fake_cad import FakeCad, FakeExecuteCode  # noqa: E402
from test_session_chat import project, send, start  # noqa: E402

WAIT = 10


def blocking(entered: threading.Event, release: threading.Event, then: str):
    """A stub response that signals it is running, waits until the test lets it go, then answers `then`.
    It stands for a call that was already in flight when Stop was pressed."""
    def respond(messages, response_model):
        entered.set()
        assert release.wait(WAIT), "the test never released the blocked call"
        return then
    return respond


def in_background(fn):
    out: dict = {}
    t = threading.Thread(target=lambda: out.setdefault("value", fn()), daemon=True)
    t.start()
    return t, out


def stop_mid_reply(c, sid, entered, release, text="go", while_blocked=lambda: None):
    t, out = in_background(lambda: send(c, sid, text))
    assert entered.wait(WAIT), "the reply never reached the blocking call"
    while_blocked()
    r = c.post(f"/api/sessions/{sid}/stop")
    assert r.status_code == 200 and r.json() == {"stopping": True}
    release.set()
    t.join(WAIT)
    assert not t.is_alive(), "the stream did not end after Stop"
    return out["value"]


def test_stop_mid_reply_ends_stream_and_marks_assignments_stopped(projects_root, make_client):
    d = project(projects_root)
    entered, release = threading.Event(), threading.Event()
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "firmware", "task": "Blink faster"}),
                      "Lead must not get here."],
                Firmware=[tool_call("propose_change", {"path": "src/main.c", "content": "int x;\n"}),
                          blocking(entered, release, tool_call("read_file", {"path": "README.md"})),
                          "Firmware must not get here."])
    c = make_client(llms=llms)
    sid = start(c)
    staged = d / ".crew" / "staging" / "files" / "src" / "main.c"

    def was_staged():
        assert staged.is_file()  # staged before Stop...

    ev = stop_mid_reply(c, sid, entered, release, while_blocked=was_staged)

    assert ev[-1]["type"] == "RUN_FINISHED" and ev[-1]["outcome"] == {"type": "cancelled"}
    assert custom(ev, "reply_stopped")
    [fw] = custom(ev, "assignment_started")
    [finished] = custom(ev, "assignment_finished")
    assert finished["id"] == fw["id"] and finished["status"] == "stopped"
    # no new model call started after Stop: the in-flight one finished, nothing after it
    assert len(llms["Firmware"].calls) == 2 and len(llms["Lead"].calls) == 1
    assert not llms["QA"].calls  # QA never runs on a stopped reply
    # this reply's staging is gone, and the Project is untouched
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["pending_approval"] is None
    assert not staged.exists()  # ...and discarded by it
    assert not (d / "src" / "main.c").exists()
    # saved as stopped, with the stopped Assignment
    user, reply = view["messages"]
    assert {k: user[k] for k in ("role", "content")} == {"role": "user", "content": "go"} and "stopped" not in user
    assert reply["stopped"] is True and "Stopped by the user" in reply["content"]
    assert reply["crew"]["assignments"][0]["status"] == "stopped"


def test_session_accepts_a_new_message_after_stop(projects_root, make_client):
    project(projects_root)
    entered, release = threading.Event(), threading.Event()
    llm = StubLLM(responses=[blocking(entered, release, tool_call("list_files", {"path": "."})),
                             "Second answer."])
    c = make_client(llm)
    sid = start(c)
    ev = stop_mid_reply(c, sid, entered, release)
    assert ev[-1]["outcome"] == {"type": "cancelled"}
    ev2 = send(c, sid, "try again", run="r2")
    assert ev2[-1]["type"] == "RUN_FINISHED" and not ev2[-1].get("outcome")
    assert "Second answer." in "".join(e["delta"] for e in ev2 if e["type"] == "TEXT_MESSAGE_CONTENT")
    msgs = c.get(f"/api/sessions/{sid}").json()["messages"]
    assert [m.get("stopped", False) for m in msgs] == [False, True, False, False]
    # the Lead hears about the stopped reply in the next turn's history
    assert "Stopped by the user" in str(llm.calls[-1]["messages"])


def test_stop_with_nothing_running_is_harmless(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(default_response="Hello."))
    sid = start(c)
    r = c.post(f"/api/sessions/{sid}/stop")
    assert r.status_code == 200 and r.json() == {"stopping": False}
    ev = send(c, sid, "hi")
    assert ev[-1]["type"] == "RUN_FINISHED" and not ev[-1].get("outcome")
    assert c.post(f"/api/sessions/{sid}/stop").json() == {"stopping": False}
    assert [m.get("stopped", False) for m in c.get(f"/api/sessions/{sid}").json()["messages"]] == [False, False]
    assert c.post("/api/sessions/nope/stop").status_code == 404


def test_stop_leaves_an_earlier_pending_change_set_alone(projects_root, make_client):
    d = project(projects_root)
    c = make_client(StubLLM(responses=PROPOSALS))
    sid = start(c)
    intr = interrupt(send(c, sid, "update R1"))
    assert intr
    assert c.post(f"/api/sessions/{sid}/stop").json() == {"stopping": False}
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["pending_approval"]["id"] == intr["id"]
    assert {x["path"] for x in view["pending_approval"]["changes"]} == {"notes.txt", "src/new.c", "README.md"}
    r, ev = resume(c, sid, intr["id"], "approved")
    assert r.status_code == 200 and custom(ev, "change_set_applied")
    assert (d / "notes.txt").read_text() == "resistor R1 is 470 ohm\n"


def test_stop_blocks_the_next_tool_call(projects_root, make_client):
    """A tool call the model asks for after Stop is refused by the before-tool-call hook."""
    d = project(projects_root)
    entered, release = threading.Event(), threading.Event()
    llm = StubLLM(responses=[blocking(entered, release, tool_call("propose_change", {
        "path": "late.txt", "content": "should never be staged\n"})), "done"])
    c = make_client(llm)
    sid = start(c)
    ev = stop_mid_reply(c, sid, entered, release)
    assert ev[-1]["outcome"] == {"type": "cancelled"}
    assert len(llm.calls) == 1
    assert not (d / ".crew" / "staging" / "files" / "late.txt").exists()
    assert c.get(f"/api/sessions/{sid}").json()["pending_approval"] is None


class BlockingCad(FakeCad):
    """A FreeCAD whose execute_code call stays in flight until the test releases it."""

    def __init__(self, entered: threading.Event, release: threading.Event):
        super().__init__(True)
        outer = self

        class Blocking(FakeExecuteCode):
            def _run(self, code: str) -> str:
                entered.set()
                assert release.wait(WAIT), "the test never released the CAD call"
                outer.finished = True
                return super()._run(code)

        self.inner = Blocking()
        self.finished = False


def test_in_flight_cad_call_finishes_but_no_more_calls_start(projects_root, make_client):
    d = project(projects_root)
    entered, release = threading.Event(), threading.Event()
    code = "save_fcstd('mechanical/box.FCStd')"
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "mechanical", "task": "Make a box"}),
                      "Answer to the next message."],
                Mechanical=[tool_call("execute_code", {"code": code}),
                            "Mechanical must not get here."])
    cad = BlockingCad(entered, release)
    c = make_client(llms=llms, cad=cad)
    sid = start(c)
    t, out = in_background(lambda: send(c, sid, "box please"))
    assert entered.wait(WAIT)
    assert c.post(f"/api/sessions/{sid}/stop").json() == {"stopping": True}
    t.join(WAIT)  # the stream ends while the CAD call is still running
    assert not t.is_alive() and not cad.finished
    ev = out["value"]
    assert ev[-1]["outcome"] == {"type": "cancelled"}
    assert [f["status"] for f in custom(ev, "assignment_finished")] == ["stopped"]
    release.set()  # the CAD call now finishes; nothing starts after it
    # a new message waits for the stopped reply's last call, then runs normally
    ev2 = send(c, sid, "never mind", run="r2")
    assert ev2[-1]["type"] == "RUN_FINISHED" and not ev2[-1].get("outcome")
    assert cad.finished and len(cad.inner.log) == 1
    assert len(llms["Mechanical"].calls) == 1 and not llms["QA"].calls
    # what the CAD call saved into staging after Stop was discarded too
    assert not (d / ".crew" / "staging" / "files" / "mechanical" / "box.FCStd").exists()
    assert c.get(f"/api/sessions/{sid}").json()["pending_approval"] is None
