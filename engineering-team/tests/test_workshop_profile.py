"""Workshop Profile: created from the template, given to every agent, changed only via an approved Change Set."""
from stub_llm import StubLLM, prompt_text, tool_call
from test_change_sets import interrupt, resume
from test_crew import crew
from test_session_chat import project, send, start

WP = "@engineering-team/workshop.md"
TEMPLATE = "# Workshop Profile\n\n## Printers\n\n- Prusa MK4, bed 250 x 210 mm\n"


def app_dir(root):
    d = root / "engineering-team"
    d.mkdir(exist_ok=True)
    return d


def test_created_from_template_once_and_never_overwritten(projects_root, make_client):
    a = app_dir(projects_root)
    (a / "workshop.example.md").write_text(TEMPLATE)
    c = make_client()
    assert (a / "workshop.md").read_text() == TEMPLATE
    assert c.get("/api/workshop").json() == {"markdown": TEMPLATE}
    (a / "workshop.md").write_text("# Mine\n\n- Bambu P1S\n")
    c = make_client()
    assert (a / "workshop.md").read_text() == "# Mine\n\n- Bambu P1S\n"
    assert c.get("/api/workshop").json()["markdown"] == "# Mine\n\n- Bambu P1S\n"


def test_contents_reach_lead_and_specialists_fresh_each_run(projects_root, make_client):
    project(projects_root)
    a = app_dir(projects_root)
    (a / "workshop.md").write_text("- Prusa MK4, bed 250 x 210 mm\n")
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Mechanical", "task": "size a box"}),
                      "Done.", "Second."])
    c = make_client(llms=llms)
    sid = start(c)
    send(c, sid, "a box")
    assert "bed 250 x 210 mm" in prompt_text(llms["Lead"].calls[0])
    assert "bed 250 x 210 mm" in prompt_text(llms["Mechanical"].calls[0])
    (a / "workshop.md").write_text("- Bambu P1S, bed 256 x 256 mm\n")  # edited in my own editor
    send(c, sid, "again", run="r2")
    assert "bed 256 x 256 mm" in prompt_text(llms["Lead"].calls[-1])


def staged(projects_root, make_client, extra=()):
    project(projects_root)
    a = app_dir(projects_root)
    (a / "workshop.md").write_text("# Workshop\n\n- Prusa MK4\n")
    llm = StubLLM(responses=[tool_call("propose_change", {"path": WP, "content": "# Workshop\n\n- Bambu P1S\n"}),
                             "Proposed a Workshop Profile update.", *extra])
    c = make_client(llm)
    sid = start(c)
    ev = send(c, sid, "I just got a P1S")
    return a, c, sid, interrupt(ev)


def test_profile_change_applied_only_on_approve(projects_root, make_client):
    a, c, sid, intr = staged(projects_root, make_client)
    changes = {x["path"]: x for x in intr["metadata"]["changes"]}
    assert changes[WP]["action"] == "change"
    assert "-- Prusa MK4" in changes[WP]["diff"] and "+- Bambu P1S" in changes[WP]["diff"]
    assert (a / "workshop.md").read_text() == "# Workshop\n\n- Prusa MK4\n"
    r, _ = resume(c, sid, intr["id"], "approved")
    assert r.status_code == 200
    assert (a / "workshop.md").read_text() == "# Workshop\n\n- Bambu P1S\n"
    assert not (projects_root / "widget" / "@engineering-team").exists()


def test_profile_change_untouched_on_reject(projects_root, make_client):
    a, c, sid, intr = staged(projects_root, make_client, extra=["ok"])
    resume(c, sid, intr["id"], "rejected", reason="no")
    assert (a / "workshop.md").read_text() == "# Workshop\n\n- Prusa MK4\n"


def test_path_guard_refuses_other_engineering_team_paths(projects_root, make_client):
    project(projects_root)
    a = app_dir(projects_root)
    (a / "workshop.md").write_text("- Prusa MK4\n")
    (a / "secret.py").write_text("x = 1\n")
    llm = StubLLM(responses=[
        tool_call("propose_change", {"path": "../engineering-team/secret.py", "content": "evil"}),
        tool_call("propose_change", {"path": "../engineering-team/workshop.md", "content": "evil"}),
        tool_call("read_file", {"path": "../engineering-team/secret.py"}),
        tool_call("read_file", {"path": WP}),
        "ok"])
    c = make_client(llm)
    ev = send(c, start(c), "go")
    assert interrupt(ev) is None
    assert (a / "secret.py").read_text() == "x = 1\n"
    assert (a / "workshop.md").read_text() == "- Prusa MK4\n"
    assert "x = 1" not in "".join(prompt_text(k) for k in llm.calls)
