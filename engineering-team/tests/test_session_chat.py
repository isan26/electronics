import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, prompt_text, tool_call  # noqa: E402

from crewai.events.event_bus import crewai_event_bus  # noqa: E402
from crewai.events.types.llm_events import LLMStreamChunkEvent  # noqa: E402


class StreamingStub(StubLLM):
    def call(self, messages, *a, **kw):
        out = super().call(messages, *a, **kw)
        if isinstance(out, str) and "Action:" not in out:
            for w in out.split(" "):
                crewai_event_bus.emit(self, LLMStreamChunkEvent(chunk=w + " ", call_id="c1"))
        return out


def project(root, name="widget"):
    d = root / name
    d.mkdir()
    (d / "README.md").write_text("# Widget\n\nA blinking widget.\n")
    (d / "AGENTS.md").write_text("Always use metric units.\n")
    (d / "notes.txt").write_text("resistor R1 is 330 ohm\n")
    return d


def start(client, pid="widget"):
    r = client.post(f"/api/projects/{pid}/sessions")
    assert r.status_code == 201
    return r.json()["id"]


def send(client, sid, text, run="r1"):
    body = {"threadId": sid, "runId": run, "state": {}, "messages": [{"id": "m1", "role": "user", "content": text}],
            "tools": [], "context": [], "forwardedProps": {}}
    r = client.post("/api/agent", json=body, headers={"accept": "text/event-stream"})
    assert r.status_code == 200, r.text
    return [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]


def types(ev):
    return [e["type"] for e in ev]


def results(ev):
    return [e["content"] for e in ev if e["type"] == "TOOL_CALL_RESULT"]


def text(ev):
    return "".join(e["delta"] for e in ev if e["type"] == "TEXT_MESSAGE_CONTENT")


def test_session_is_bound_to_project(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM())
    sid = start(c)
    assert c.get(f"/api/sessions/{sid}").json()["project_id"] == "widget"
    assert c.post("/api/projects/nope/sessions").status_code == 404


def test_message_streams_text_tool_calls_and_run_finished(projects_root, make_client):
    project(projects_root)
    llm = StreamingStub(responses=[tool_call("read_file", {"path": "notes.txt"}), "R1 is 330 ohm."])
    c = make_client(llm)
    ev = send(c, start(c), "What is R1?")
    t = types(ev)
    assert t[0] == "RUN_STARTED" and t[-1] == "RUN_FINISHED"
    i = t.index("TOOL_CALL_START")
    assert t[i:i + 3] == ["TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END"]
    assert "330 ohm" in results(ev)[0]
    assert t.count("TEXT_MESSAGE_CONTENT") > 1 and text(ev).strip() == "R1 is 330 ohm."


def test_context_files_loaded_and_missing_skipped(projects_root, make_client):
    d = project(projects_root)
    (d / ".crew").mkdir()
    (d / ".crew" / "memory.md").write_text("Decided: USB-C power.\n")
    llm = StubLLM(responses=["ok"])
    c = make_client(llm)
    ev = send(c, start(c), "hi")
    assert types(ev)[-1] == "RUN_FINISHED"
    p = prompt_text(llm.calls[0])
    assert "Always use metric units." in p and "A blinking widget." in p and "USB-C power" in p
    assert "GLOSSARY" not in p  # missing file skipped


def test_second_turn_sees_conversation(projects_root, make_client):
    project(projects_root)
    llm = StubLLM(responses=["first", "second"])
    c = make_client(llm)
    sid = start(c)
    send(c, sid, "remember banana")
    send(c, sid, "what fruit?", run="r2")
    assert "remember banana" in prompt_text(llm.calls[1])


def test_list_and_search_work_inside_project(projects_root, make_client):
    project(projects_root)
    llm = StubLLM(responses=[tool_call("list_files", {"path": "."}),
                             tool_call("search_files", {"query": "resistor"}), "done"])
    c = make_client(llm)
    r = results(send(c, start(c), "look"))
    assert "notes.txt" in r[0] and "README.md" in r[0]
    assert "notes.txt:1:" in r[1]


def test_hook_refuses_escapes(projects_root, make_client):
    d = project(projects_root)
    (projects_root / "other").mkdir()
    (projects_root / "other" / "secret.txt").write_text("TOPSECRET")
    (projects_root / "engineering-team").mkdir(exist_ok=True)
    (projects_root / "engineering-team" / "app.txt").write_text("APPCODE")
    (d / ".git").mkdir()
    (d / ".git" / "config").write_text("GITCONFIG")
    (d / "link").symlink_to(projects_root / "other")
    (d / "et").symlink_to(projects_root / "engineering-team")
    bad = ["../other/secret.txt", str(projects_root / "other" / "secret.txt"), "link/secret.txt",
           ".git/config", "et/app.txt", "../engineering-team/app.txt"]
    llm = StubLLM(responses=[tool_call("read_file", {"path": p}) for p in bad] + [
        tool_call("list_files", {"path": "link"}), "refused all"])
    c = make_client(llm)
    ev = send(c, start(c), "try")
    blob = json.dumps(ev) + "".join(prompt_text(x) for x in llm.calls)
    for leak in ["TOPSECRET", "APPCODE", "GITCONFIG"]:
        assert leak not in blob
    assert sum("Tool execution blocked by hook" in prompt_text(x) for x in llm.calls[1:]) >= 1
    observed = prompt_text(llm.calls[-1])
    assert observed.count("blocked by hook") == len(bad) + 1


def test_listing_hides_git_and_symlink_escapes(projects_root, make_client):
    d = project(projects_root)
    (d / ".git").mkdir()
    (projects_root / "other").mkdir()
    (d / "link").symlink_to(projects_root / "other")
    llm = StubLLM(responses=[tool_call("list_files", {"path": "."}), "ok"])
    c = make_client(llm)
    out = results(send(c, start(c), "ls"))[0]
    assert ".git" not in out and "link" not in out and "notes.txt" in out
