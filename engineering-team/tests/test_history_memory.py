import datetime as dt

from stub_llm import StubLLM, prompt_text, tool_call
from test_change_sets import interrupt, resume
from test_session_chat import project, send, start

MEMORY = lambda text: StubLLM(default_response=f"<memory>\n{text}\n</memory>")  # noqa: E731


def history(d):
    files = list((d / ".crew" / "history").glob("*.md"))
    assert len(files) == 1
    return files[0]


def test_every_message_and_reply_goes_to_history(projects_root, make_client):
    d = project(projects_root)
    c = make_client(StubLLM(responses=["R1 is 330 ohm.", "Use 1% tolerance."]))
    sid = start(c)
    send(c, sid, "What is R1?")
    send(c, sid, "Tolerance?", run="r2")
    f = history(d)
    assert f.name.startswith(dt.date.today().isoformat() + "-what-is-r1")
    body = f.read_text()
    for t in ["What is R1?", "R1 is 330 ohm.", "Tolerance?", "Use 1% tolerance."]:
        assert t in body
    assert body.index("What is R1?") < body.index("Use 1% tolerance.")
    assert interrupt(send(c, sid, "more", run="r3")) is None  # no approval asked for History


def test_memory_update_appears_in_change_set_and_applies_on_approval(projects_root, make_client):
    d = project(projects_root)
    c = make_client(StubLLM(responses=["Noted: USB-C."]), memory_llm=MEMORY("Decided: USB-C power."))
    sid = start(c)
    intr = interrupt(send(c, sid, "We'll use USB-C power"))
    assert [x["path"] for x in intr["metadata"]["changes"]] == [".crew/memory.md"]
    assert not (d / ".crew" / "memory.md").exists()
    resume(c, sid, intr["id"], "approved")
    assert (d / ".crew" / "memory.md").read_text() == "Decided: USB-C power.\n"


def test_memory_unchanged_after_rejection(projects_root, make_client):
    d = project(projects_root)
    (d / ".crew").mkdir()
    (d / ".crew" / "memory.md").write_text("Decided: barrel jack.\n")
    c = make_client(StubLLM(responses=["ok"]), memory_llm=MEMORY("Decided: USB-C power."))
    sid = start(c)
    intr = interrupt(send(c, sid, "USB-C instead"))
    resume(c, sid, intr["id"], "rejected")
    assert (d / ".crew" / "memory.md").read_text() == "Decided: barrel jack.\n"


def test_session_continues_after_restart(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(responses=["R1 is 330 ohm."]))
    sid = start(c)
    send(c, sid, "What is R1?")
    llm2 = StubLLM(responses=["Yes."])
    c2 = make_client(llm2)  # restart
    s = c2.get(f"/api/sessions/{sid}").json()
    assert s["active"] and [m["content"] for m in s["messages"]] == ["What is R1?", "R1 is 330 ohm."]
    send(c2, sid, "Are you sure?", run="r2")
    assert "R1 is 330 ohm." in prompt_text(llm2.calls[-1])


def test_session_waiting_on_approval_survives_restart(projects_root, make_client):
    d = project(projects_root)
    c = make_client(StubLLM(responses=[
        tool_call("propose_change", {"path": "notes.txt", "content": "resistor R1 is 470 ohm\n"}), "done"]))
    sid = start(c)
    intr = interrupt(send(c, sid, "update R1"))
    c2 = make_client(StubLLM())  # restart
    pending = c2.get(f"/api/sessions/{sid}").json()["pending_approval"]
    assert pending["id"] == intr["id"] and pending["changes"][0]["path"] == "notes.txt"
    r, _ = resume(c2, sid, intr["id"], "approved")
    assert r.status_code == 200
    assert (d / "notes.txt").read_text() == "resistor R1 is 470 ohm\n"


def test_past_sessions_listed_and_reopened(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(responses=["first reply", "second reply"]))
    s1 = start(c)
    send(c, s1, "first question")
    s2 = start(c)
    send(c, s2, "second question", run="r2")
    lst = make_client(StubLLM()).get("/api/projects/widget/sessions").json()["sessions"]
    assert [x["id"] for x in lst] == [s2, s1]
    assert lst[1]["title"] == "first question" and lst[1]["read_only"]
    old = c.get(f"/api/sessions/{s1}").json()
    assert [m["content"] for m in old["messages"]] == ["first question", "first reply"]


def test_second_session_read_only_while_another_is_active(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(responses=["a"]))
    s1 = start(c)
    s2 = start(c)
    assert c.get(f"/api/sessions/{s2}").json()["active"]
    v1 = c.get(f"/api/sessions/{s1}").json()
    assert v1["read_only"] and not v1["active"]
    body = {"threadId": s1, "runId": "r", "state": {}, "messages": [{"id": "m", "role": "user", "content": "hi"}],
            "tools": [], "context": [], "forwardedProps": {}}
    assert c.post("/api/agent", json=body).status_code == 409


def test_picker_last_session_date_reflects_history(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(responses=["hi"]))
    assert c.get("/api/projects/widget").json()["last_session"] is None
    send(c, start(c), "hello")
    assert c.get("/api/projects/widget").json()["last_session"] == dt.date.today().isoformat()


def test_reopened_messages_carry_their_time(projects_root, make_client):
    """Each saved message has the time it was recorded (for "Lead · 15:07" on a reopened Session)."""
    project(projects_root)
    c = make_client(StubLLM(responses=["R1 is 330 ohm."]))
    sid = start(c)
    before = dt.datetime.now().replace(microsecond=0)  # saved to the second
    send(c, sid, "What is R1?")
    msgs = c.get(f"/api/sessions/{sid}").json()["messages"]
    times = [dt.datetime.fromisoformat(m["at"]) for m in msgs]
    assert len(times) == 2 and all(before <= t <= dt.datetime.now() for t in times)
