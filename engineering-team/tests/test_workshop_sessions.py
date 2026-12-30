"""Workshop Sessions (ticket 32): the user talks to the Storekeeper directly, in a Session that
belongs to no Project. Its turns never reach the Lead or a Specialist, and it only ever changes
the Workshop Profile files."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, prompt_text, tool_call  # noqa: E402
from test_session_chat import project, send, start  # noqa: E402


def app_dir(root):
    return root / "engineering-team"


def workshop_session(c):
    r = c.post("/api/workshop/sessions")
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_a_workshop_session_is_listed_under_the_workshop_and_in_no_project(projects_root, make_client):
    project(projects_root)
    c = make_client(llms={"Storekeeper": StubLLM(default_response="Hello.")})
    sid = workshop_session(c)
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["id"] == sid and view["workshop"] is True and view["project_id"] is None
    assert not view["read_only"]
    listed = c.get("/api/workshop/sessions").json()["sessions"]
    assert [s["id"] for s in listed] == [sid]
    start(c)  # the Project has a Session of its own
    assert sid not in [s["id"] for s in c.get("/api/projects/widget/sessions").json()["sessions"]]
    assert not (projects_root / "widget" / ".crew" / "sessions" / f"{sid}.json").exists()
    assert (app_dir(projects_root) / ".workshop" / "sessions" / f"{sid}.json").is_file()


def test_a_turn_reaches_the_storekeeper_and_never_the_crew(projects_root, make_client):
    from test_crew import crew, ran
    project(projects_root)
    llms = crew() | {"Storekeeper": StubLLM(default_response="That is a BC547 (fairly sure).")}
    c = make_client(llms=llms)
    sid = workshop_session(c)
    ev = send(c, sid, "TO-92, marked BC547")
    assert ran(llms) == {"Storekeeper"}
    assert ev[-1]["type"] == "RUN_FINISHED"
    assert "".join(e["delta"] for e in ev if e["type"] == "TEXT_MESSAGE_CONTENT") == "That is a BC547 (fairly sure)."
    assert not [e for e in ev if e.get("name") == "assignment_started"]  # the Storekeeper is no Assignment
    view = c.get(f"/api/sessions/{sid}").json()
    assert [(m["role"], m["content"]) for m in view["messages"]] == [
        ("user", "TO-92, marked BC547"), ("assistant", "That is a BC547 (fairly sure).")]
    assert view["title"] == "TO-92, marked BC547"


def test_the_storekeepers_prompt_has_the_workshop_profile_and_the_raw_inventory_csv(projects_root, make_client):
    project(projects_root)
    a = app_dir(projects_root)
    a.mkdir()
    (a / "workshop.md").write_text("# Workshop Profile\n\n- Prefers through-hole parts.\n")
    (a / "inventory.csv").write_text('name,value,notes\nresistor,10k,"~50, blue drawer 3"\n')
    keeper = StubLLM(default_response="You have about 50.")
    c = make_client(llms={"Storekeeper": keeper})
    send(c, workshop_session(c), "How many 10k resistors do I have?")
    prompt = prompt_text(keeper.calls[0])
    assert "Prefers through-hole parts." in prompt
    assert "- resistor (10k) — ~50, blue drawer 3" in prompt  # the rendered Inventory
    assert 'resistor,10k,"~50, blue drawer 3"' in prompt  # and the raw CSV, to edit
    assert "How many 10k resistors do I have?" in prompt
    assert "widget" not in prompt.lower()  # no Project context


NEW_CSV = "name,value,notes\nresistor,10k,\"~50, blue drawer 3\"\nBC547,,\"10, TO-92\"\n"
OLD_CSV = 'name,value,notes\nresistor,10k,"~50, blue drawer 3"\n'


def staged_inventory(projects_root, make_client):
    """A Workshop Session whose Storekeeper proposed adding ten BC547s; the Crew is stubbed too."""
    from test_crew import crew
    d = project(projects_root)
    a = app_dir(projects_root)
    a.mkdir()
    (a / "inventory.csv").write_text(OLD_CSV)
    llms = crew() | {"Storekeeper": StubLLM(responses=[
        tool_call("propose_change", {"path": "@engineering-team/inventory.csv", "content": NEW_CSV}),
        "Added 10 BC547 (certain: the marking is clear)."])}
    memory = StubLLM(default_response="NO_CHANGE")
    c = make_client(llms=llms, memory_llm=memory)
    sid = workshop_session(c)
    ev = send(c, sid, "ten of these, TO-92, marked BC547")
    return d, a, c, sid, ev, llms, memory


def test_an_inventory_proposal_opens_a_change_set_and_approval_writes_the_csv(projects_root, make_client):
    from test_change_sets import interrupt, resume
    from test_crew import ran
    d, a, c, sid, ev, llms, memory = staged_inventory(projects_root, make_client)
    intr = interrupt(ev)
    assert intr and intr["message"] == "Apply 1 file change(s) to the Workshop Profile?"
    [change] = intr["metadata"]["changes"]
    assert change["path"] == "@engineering-team/inventory.csv" and change["action"] == "change"
    assert '+BC547,,"10, TO-92"' in change["diff"]
    assert intr["metadata"]["qa_report"] is None
    assert ran(llms) == {"Storekeeper"} and not memory.calls  # no QA run, no Memory pass
    assert (a / "inventory.csv").read_text() == OLD_CSV  # nothing written before approval
    r, done = resume(c, sid, intr["id"], "approved")
    assert r.status_code == 200
    applied = [e for e in done if e.get("name") == "change_set_applied"]
    assert applied[0]["value"]["files"] == ["@engineering-team/inventory.csv"]
    assert (a / "inventory.csv").read_text() == NEW_CSV
    assert {"name": "BC547", "value": "", "notes": "10, TO-92"} in c.get("/api/workshop").json()["inventory"]
    assert not (d / ".crew").exists()  # nothing was ever written inside the Project


def test_rejecting_the_change_set_leaves_the_inventory_unchanged(projects_root, make_client):
    from test_change_sets import interrupt, resume
    d, a, c, sid, ev, llms, _ = staged_inventory(projects_root, make_client)
    r, done = resume(c, sid, interrupt(ev)["id"], "rejected", reason="They are BC557s")
    assert any(e.get("name") == "change_set_rejected" for e in done)
    assert (a / "inventory.csv").read_text() == OLD_CSV
    send(c, sid, "try again", run="r2")
    assert "They are BC557s" in prompt_text(llms["Storekeeper"].calls[-1])


def test_the_storekeeper_cannot_propose_a_project_file(projects_root, make_client):
    from test_change_sets import interrupt
    d = project(projects_root)
    keeper = StubLLM(responses=[
        tool_call("propose_change", {"path": "notes.txt", "content": "x\n"}),
        tool_call("propose_change", {"path": "../widget/notes.txt", "content": "x\n"}),
        tool_call("propose_change", {"path": "@engineering-team/workshop.md", "delete": True}),
        "I can only change the Workshop Profile."])
    c = make_client(llms={"Storekeeper": keeper})
    ev = send(c, workshop_session(c), "write to my Project")
    assert interrupt(ev) is None
    seen = prompt_text(keeper.calls[-1])
    assert seen.count("Tool execution blocked by hook. Tool: propose_change") == 2
    assert "the Workshop Profile cannot be deleted" in seen
    assert (d / "notes.txt").read_text() == "resistor R1 is 330 ohm\n"
    assert not (d / ".crew").exists()


def test_a_question_ends_the_reply_and_the_answer_resumes_it(projects_root, make_client):
    from test_assignments import custom
    from test_change_sets import interrupt
    project(projects_root)
    ask = {"question": "What is printed on the underside?", "default": None}
    keeper = StubLLM(responses=[
        tool_call("raise_question", ask),
        tool_call("propose_change", {"path": "@engineering-team/inventory.csv", "content": NEW_CSV}),
        "I need the underside marking to tell.",
        "Thanks: with 'J3Y' it is an S8050 (fairly sure)."])
    c = make_client(llms={"Storekeeper": keeper})
    sid = workshop_session(c)
    ev = send(c, sid, "SOT-23 part, top unreadable")
    assert custom(ev, "questions") == [{"questions": [
        {"number": 1, "text": ask["question"], "asked_by": "Storekeeper", "default": None}]}]
    assert interrupt(ev) is None  # its tools are refused once it asked: nothing was staged
    assert "Tool execution blocked by hook. Tool: propose_change" in prompt_text(keeper.calls[2])
    assert c.get(f"/api/sessions/{sid}").json()["open_questions"][0]["text"] == ask["question"]
    send(c, sid, "J3Y", run="r2")
    prompt = prompt_text(keeper.calls[-1])
    assert "UNANSWERED open Questions" in prompt and ask["question"] in prompt and "J3Y" in prompt
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["open_questions"] == [] and view["messages"][-1]["content"].startswith("Thanks")


def test_an_image_attachment_reaches_the_storekeepers_kickoff(projects_root, make_client):
    from test_attachments import PNG, events, upload
    from test_attachments import send as send_with
    from test_native_files import files_of, vision_lead
    d = project(projects_root)
    keeper = vision_lead(default_response="A 1N4007 (certain).")
    c = make_client(llms={"Storekeeper": keeper})
    sid = workshop_session(c)
    png = upload(c, sid, "drawer.png", PNG).json()
    events(send_with(c, sid, "What is this diode?", [png["id"]]))
    files = files_of(keeper.calls[0])
    assert set(files) == {"drawer.png"} and files["drawer.png"].read() == PNG
    assert c.get(f"/api/sessions/{sid}/attachments/{png['id']}").content == PNG
    stored = list((app_dir(projects_root) / ".workshop" / "attachments" / sid).rglob("drawer.png"))
    assert len(stored) == 1 and not (d / ".crew").exists()


def test_a_reload_restores_the_messages_and_the_pending_change_set(projects_root, make_client):
    from test_change_sets import interrupt, resume
    d, a, c, sid, ev, llms, _ = staged_inventory(projects_root, make_client)
    intr = interrupt(ev)
    c2 = make_client(llms=llms)  # the app restarted: the Session comes back from disk
    view = c2.get(f"/api/sessions/{sid}").json()
    assert view["workshop"] is True
    assert [m["role"] for m in view["messages"]] == ["user", "assistant"]
    assert view["pending_approval"]["id"] == intr["id"]
    assert [x["path"] for x in view["pending_approval"]["changes"]] == ["@engineering-team/inventory.csv"]
    assert [s["id"] for s in c2.get("/api/workshop/sessions").json()["sessions"]] == [sid]
    resume(c2, sid, intr["id"], "approved")
    assert (a / "inventory.csv").read_text() == NEW_CSV


def test_deleting_a_workshop_session_removes_it_and_its_attachments(projects_root, make_client):
    from test_attachments import PNG, upload
    d, a, c, sid, ev, llms, _ = staged_inventory(projects_root, make_client)
    upload(c, sid, "drawer.png", PNG)
    other = workshop_session(c)
    assert c.delete(f"/api/sessions/{sid}").status_code == 204
    assert c.get(f"/api/sessions/{sid}").status_code == 404
    assert [s["id"] for s in c.get("/api/workshop/sessions").json()["sessions"]] == [other]
    root = a / ".workshop"
    assert not (root / "attachments" / sid).exists() and not (root / "staging" / sid).exists()
    assert (a / "inventory.csv").read_text() == OLD_CSV  # its pending Change Set was dropped
    assert make_client(llms=llms).get(f"/api/sessions/{sid}").status_code == 404


def test_stop_ends_a_storekeeper_reply(projects_root, make_client):
    import threading
    from test_stop import blocking, stop_mid_reply
    project(projects_root)
    entered, release = threading.Event(), threading.Event()
    keeper = StubLLM(responses=[
        blocking(entered, release, tool_call("propose_change", {
            "path": "@engineering-team/inventory.csv", "content": NEW_CSV})),
        "The Storekeeper must not get here."])
    c = make_client(llms={"Storekeeper": keeper})
    sid = workshop_session(c)
    ev = stop_mid_reply(c, sid, entered, release)
    assert any(e.get("name") == "reply_stopped" for e in ev)
    assert len(keeper.calls) == 1  # no model call after Stop, and nothing staged
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["messages"][-1]["stopped"] is True and view["pending_approval"] is None


def test_the_storekeeper_has_no_project_tools_and_is_not_on_the_leads_team(projects_root, make_client):
    import os
    from engineering_team.crew import model_for
    project(projects_root)
    keeper, lead = StubLLM(default_response="Hi."), StubLLM(default_response="Hi.")
    c = make_client(llms={"Storekeeper": keeper, "Lead": lead})
    send(c, workshop_session(c), "hello")
    tools = keeper.calls[0]["messages"][0]["content"]
    for name in ("web_search", "fetch_page", "propose_change", "raise_question"):
        assert f"Tool Name: {name}" in tools
    for name in ("read_file", "list_files", "search_files", "copy_attachment", "delegate_to_specialist"):
        assert f"Tool Name: {name}" not in tools
    send(c, start(c), "hello")
    assert "Storekeeper" not in prompt_text(lead.calls[0])
    assert model_for("Storekeeper") == "anthropic/claude-opus-5-6"
    os.environ["ENGINEERING_TEAM_MODEL_STOREKEEPER"] = "anthropic/other"
    try:
        assert model_for("Storekeeper") == "anthropic/other"
    finally:
        del os.environ["ENGINEERING_TEAM_MODEL_STOREKEEPER"]
