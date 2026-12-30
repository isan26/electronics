import json
import subprocess

from stub_llm import StubLLM, prompt_text, tool_call
from test_session_chat import project, send, start, types


def resume(client, sid, interrupt_id, decision=None, reason=None, status="resolved", run="r9"):
    payload = {"decision": decision} if decision else {}
    if reason:
        payload["reason"] = reason
    body = {"threadId": sid, "runId": run, "state": {}, "messages": [], "tools": [], "context": [],
            "forwardedProps": {}, "resume": [{"interruptId": interrupt_id, "status": status, "payload": payload}]}
    r = client.post("/api/agent", json=body, headers={"accept": "text/event-stream"})
    return r, [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]


def interrupt(ev):
    last = ev[-1]
    assert last["type"] == "RUN_FINISHED"
    outcome = last.get("outcome") or {}
    return outcome.get("interrupts", [None])[0] if outcome.get("type") == "interrupt" else None


PROPOSALS = [
    tool_call("propose_change", {"path": "notes.txt", "content": "resistor R1 is 470 ohm\n"}),
    tool_call("propose_change", {"path": "src/new.c", "content": "int main(void){}\n"}),
    tool_call("propose_change", {"path": "README.md", "delete": True}),
    "I proposed three changes.",
]


def staged_run(projects_root, make_client, extra=()):
    d = project(projects_root)
    llm = StubLLM(responses=PROPOSALS + list(extra))
    c = make_client(llm)
    sid = start(c)
    ev = send(c, sid, "update R1")
    return d, c, sid, ev, llm


def test_propose_change_stages_without_touching_project(projects_root, make_client):
    d, c, sid, ev, _ = staged_run(projects_root, make_client)
    assert (d / "notes.txt").read_text() == "resistor R1 is 330 ohm\n"
    assert not (d / "src").exists() and (d / "README.md").is_file()
    intr = interrupt(ev)
    assert intr and intr["reason"] == "human_approval"
    changes = {x["path"]: x for x in intr["metadata"]["changes"]}
    assert {k: v["action"] for k, v in changes.items()} == {
        "notes.txt": "change", "src/new.c": "add", "README.md": "delete"}
    assert "-resistor R1 is 330 ohm" in changes["notes.txt"]["diff"]
    assert "+resistor R1 is 470 ohm" in changes["notes.txt"]["diff"]
    assert "+int main" in changes["src/new.c"]["diff"]
    assert "-# Widget" in changes["README.md"]["diff"]


def test_change_set_rows_carry_line_counts(projects_root, make_client):
    """Each file of the Change Set says how many lines it adds and removes (for the card's +/−),
    both in the approval request and when the Session is reopened; a binary file has none."""
    d, c, sid, ev, _ = staged_run(projects_root, make_client)
    counts = {x["path"]: (x["added"], x["removed"]) for x in interrupt(ev)["metadata"]["changes"]}
    # notes.txt: one line replaced; src/new.c: one new line; README.md: three lines deleted
    assert counts == {"notes.txt": (1, 1), "src/new.c": (1, 0), "README.md": (0, 3)}
    reopened = c.get(f"/api/sessions/{sid}").json()["pending_approval"]["changes"]
    assert {x["path"]: (x["added"], x["removed"]) for x in reopened} == counts


def test_binary_change_has_no_line_counts(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(responses=[tool_call("propose_change", {"path": "cad/stand.stl", "content": "solid x\n"}),
                                       "Exported the stand."]))
    ev = send(c, start(c), "export")
    (row,) = interrupt(ev)["metadata"]["changes"]
    assert row["diff"] is None and row["added"] is None and row["removed"] is None


def test_run_without_changes_does_not_pause(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(responses=["just talking"]))
    ev = send(c, start(c), "hi")
    assert interrupt(ev) is None


def test_propose_outside_project_refused(projects_root, make_client):
    project(projects_root)
    llm = StubLLM(responses=[tool_call("propose_change", {"path": "../evil.txt", "content": "x"}),
                             tool_call("propose_change", {"path": ".git/config", "content": "x"}), "ok"])
    c = make_client(llm)
    ev = send(c, start(c), "go")
    assert interrupt(ev) is None
    assert not (projects_root / "evil.txt").exists()


def test_approve_applies_all_and_reports_git_status(projects_root, make_client):
    d = project(projects_root)
    subprocess.run(["git", "init", "-q"], cwd=projects_root, check=True)
    subprocess.run(["git", "add", "."], cwd=projects_root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
                   cwd=projects_root, check=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=projects_root, capture_output=True, text=True).stdout
    llm = StubLLM(responses=PROPOSALS)
    c = make_client(llm)
    sid = start(c)
    intr = interrupt(send(c, sid, "update R1"))
    r, ev = resume(c, sid, intr["id"], "approved")
    assert r.status_code == 200 and types(ev)[-1] == "RUN_FINISHED"
    assert (d / "notes.txt").read_text() == "resistor R1 is 470 ohm\n"
    assert (d / "src" / "new.c").is_file() and not (d / "README.md").exists()
    assert not (d / ".crew" / "staging").exists()
    applied = next(e for e in ev if e["type"] == "CUSTOM" and e["name"] == "change_set_applied")["value"]
    st = {f["path"]: f["status"] for f in applied["git_status"]["files"]}
    assert st == {"notes.txt": "M", "src/new.c": "??", "README.md": "D"}
    assert c.get(f"/api/sessions/{sid}/git-status").json()["files"] == applied["git_status"]["files"]
    after = subprocess.run(["git", "rev-parse", "HEAD"], cwd=projects_root, capture_output=True, text=True).stdout
    assert after == head  # never commits
    assert resume(c, sid, intr["id"], "approved")[0].status_code == 409  # replay refused


def test_approve_is_all_or_nothing(projects_root, make_client):
    d, c, sid, ev, _ = staged_run(projects_root, make_client)
    (d / "src").write_text("now a file, so src/new.c cannot be created")
    r, ev2 = resume(c, sid, interrupt(ev)["id"], "approved")
    assert types(ev2)[-1] == "RUN_ERROR", ev2
    assert (d / "notes.txt").read_text() == "resistor R1 is 330 ohm\n" and (d / "README.md").is_file()


def test_reject_with_reason_reaches_next_turn(projects_root, make_client):
    d, c, sid, ev, llm = staged_run(projects_root, make_client, extra=["understood"])
    r, ev2 = resume(c, sid, interrupt(ev)["id"], "rejected", reason="R1 must stay 330 ohm")
    assert r.status_code == 200 and types(ev2)[-1] == "RUN_FINISHED"
    assert (d / "notes.txt").read_text() == "resistor R1 is 330 ohm\n" and (d / "README.md").is_file()
    assert not (d / "src").exists() and not (d / ".crew" / "staging").exists()
    send(c, sid, "ok what now", run="r3")
    assert "R1 must stay 330 ohm" in prompt_text(llm.calls[-1])


def test_empty_change_set_resume_refused(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(responses=["nothing to change"]))
    sid = start(c)
    assert interrupt(send(c, sid, "hi")) is None
    assert resume(c, sid, "cs-made-up", "approved")[0].status_code == 409
