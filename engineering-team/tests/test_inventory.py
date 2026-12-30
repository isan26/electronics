"""The Inventory: a CSV file next to the Workshop Profile, created from the template, shown to the Crew,
read through GET /api/workshop, and changed only via an approved, valid Change Set."""
from stub_llm import StubLLM, prompt_text, tool_call
from test_change_sets import interrupt, resume
from test_session_chat import project, send, start

INV = "@engineering-team/inventory.csv"
HEADER = "name,value,notes\n"
ROWS = ('name,value,notes\n'
        'Resistor,10k,"~50, blue drawer 3"\n'
        'Prusa MK4,,"bed 250 x 210 mm, the ""good"" one"\n')


def app_dir(root):
    d = root / "engineering-team"
    d.mkdir(exist_ok=True)
    return d


def test_created_from_template_once_and_never_overwritten(projects_root, make_client):
    a = app_dir(projects_root)
    (a / "inventory.example.csv").write_text(HEADER)
    c = make_client()
    assert (a / "inventory.csv").read_text() == HEADER
    assert c.get("/api/workshop").json()["inventory"] == []
    (a / "inventory.csv").write_text(ROWS)
    c = make_client()
    assert (a / "inventory.csv").read_text() == ROWS


def test_api_returns_rows_with_commas_and_quotes_in_notes(projects_root, make_client):
    a = app_dir(projects_root)
    (a / "workshop.md").write_text("# Workshop Profile\n")
    (a / "inventory.csv").write_text(ROWS)
    assert make_client().get("/api/workshop").json() == {
        "markdown": "# Workshop Profile\n",
        "inventory": [{"name": "Resistor", "value": "10k", "notes": "~50, blue drawer 3"},
                      {"name": "Prusa MK4", "value": "", "notes": 'bed 250 x 210 mm, the "good" one'}],
        "inventory_error": None}


def test_api_reports_an_inventory_that_does_not_parse_instead_of_an_empty_one(projects_root, make_client):
    a = app_dir(projects_root)
    (a / "inventory.csv").write_text("name,value,notes\nResistor,10k,~50,blue drawer 3\n")
    got = make_client().get("/api/workshop").json()
    assert got["inventory"] == []
    assert got["inventory_error"] == ("row 2 of the Inventory has 4 fields, not 3 "
                                      "(quote a value or notes that contains a comma)")


def test_rendered_inventory_reaches_lead_specialists_and_drafts(projects_root, make_client):
    from test_crew import crew
    from test_new_project import new_session
    project(projects_root)
    a = app_dir(projects_root)
    (a / "inventory.csv").write_text(ROWS)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Mechanical", "task": "size a box"}),
                      "Done.", "Drafted."])
    c = make_client(llms=llms)
    send(c, start(c), "a box")
    for role in ("Lead", "Mechanical"):
        text = prompt_text(llms[role].calls[0])
        assert "Inventory" in text and INV in text
        assert "Resistor (10k) — ~50, blue drawer 3" in text
        assert 'Prusa MK4 — bed 250 x 210 mm, the "good" one' in text
    send(c, new_session(c), "a new meter")
    assert "Resistor (10k) — ~50, blue drawer 3" in prompt_text(llms["Lead"].calls[-1])


def test_lead_and_mechanical_are_told_owned_things_are_in_the_inventory(projects_root, make_client):
    from test_crew import crew
    project(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Mechanical", "task": "size a box"}),
                      "Done."])
    c = make_client(llms=llms)
    send(c, start(c), "a box")
    lead, mech = (prompt_text(llms[r].calls[0]) for r in ("Lead", "Mechanical"))
    assert "printers and their bed sizes, are in the Inventory" in lead
    assert "printer's notes in the Inventory" in mech


NEW_ROWS = 'name,value,notes\nBC547,,"10, bag in drawer 2"\n'


def staged(projects_root, make_client, extra=()):
    project(projects_root)
    a = app_dir(projects_root)
    (a / "inventory.csv").write_text(ROWS)
    llm = StubLLM(responses=[tool_call("propose_change", {"path": INV, "content": NEW_ROWS}),
                             "Proposed an Inventory update.", *extra])
    c = make_client(llm)
    sid = start(c)
    return a, c, sid, interrupt(send(c, sid, "I just bought ten BC547s"))


def test_inventory_change_applied_to_the_app_dir_only_on_approve(projects_root, make_client):
    a, c, sid, intr = staged(projects_root, make_client)
    changes = {x["path"]: x for x in intr["metadata"]["changes"]}
    assert changes[INV]["action"] == "change"
    assert '+BC547,,"10, bag in drawer 2"' in changes[INV]["diff"]
    assert (a / "inventory.csv").read_text() == ROWS
    r, _ = resume(c, sid, intr["id"], "approved")
    assert r.status_code == 200
    assert (a / "inventory.csv").read_text() == NEW_ROWS
    assert not (projects_root / "widget" / "@engineering-team").exists()


def test_inventory_change_untouched_on_reject(projects_root, make_client):
    a, c, sid, intr = staged(projects_root, make_client, extra=["ok"])
    resume(c, sid, intr["id"], "rejected", reason="no")
    assert (a / "inventory.csv").read_text() == ROWS


def refused_tries(projects_root, make_client, tries):
    """Each tool call in `tries` is made in turn; returns (app_dir, client, sid, events, llm)."""
    from test_attachments import events, upload
    from test_attachments import send as send_with
    project(projects_root)
    a = app_dir(projects_root)
    (a / "inventory.csv").write_text(ROWS)
    llm = StubLLM(responses=[tool_call(name, args) for name, args in tries] + ["ok"])
    c = make_client(llm)
    sid = start(c)
    rec = upload(c, sid, "stock.csv", NEW_ROWS.encode(), "text/csv").json()
    ev = events(send_with(c, sid, "go", [rec["id"]]))
    return a, ev, "\n".join(prompt_text(k) for k in llm.calls)


def test_read_tools_refuse_the_inventory(projects_root, make_client):
    a, ev, seen = refused_tries(projects_root, make_client, [
        ("read_file", {"path": INV}),
        ("search_files", {"query": "Resistor", "path": INV}),
        ("read_file", {"path": "../engineering-team/inventory.csv"})])
    assert interrupt(ev) is None
    assert "is the Inventory: it is in your context" in seen
    assert "blue drawer 3" not in seen.split("## Inventory")[0]  # only the context shows it
    assert seen.count("blue drawer 3") == seen.count("## Inventory")


def test_deleting_or_replacing_the_inventory_with_an_attachment_is_refused(projects_root, make_client):
    a, ev, seen = refused_tries(projects_root, make_client, [
        ("propose_change", {"path": INV, "delete": True}),
        ("copy_attachment", {"attachment": "stock.csv", "path": INV}),
        ("propose_change", {"path": "../engineering-team/inventory.csv", "content": NEW_ROWS})])
    assert interrupt(ev) is None
    assert "the Inventory cannot be deleted" in seen
    assert "the Inventory cannot be replaced by an Attachment" in seen
    assert (a / "inventory.csv").read_text() == ROWS


def test_an_invalid_inventory_is_refused_with_a_message_the_agent_can_act_on(projects_root, make_client):
    a, ev, seen = refused_tries(projects_root, make_client, [
        ("propose_change", {"path": INV, "content": "item,qty\nBC547,10\n"}),
        ("propose_change", {"path": INV, "content": "name,value,notes\n,10k,a resistor\n"})])
    assert interrupt(ev) is None
    assert "header must be exactly name,value,notes" in seen
    assert "row 2 of the Inventory has an empty name" in seen
    assert (a / "inventory.csv").read_text() == ROWS
