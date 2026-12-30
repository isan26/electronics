"""The Crew keeps the Inventory up to date (ticket 31): the Memory-update pass sees the Inventory CSV,
routes owned things to an <inventory> block holding the complete new CSV, and stages it only when it
is well-formed, valid and different."""
from stub_llm import StubLLM, prompt_text, tool_call
from test_change_sets import interrupt, resume
from test_session_chat import project, send, start

INV = "@engineering-team/inventory.csv"
WP = "@engineering-team/workshop.md"
PROFILE = "# Workshop Profile\n\n## Preferences\n\n- metric units\n"
CSV = 'name,value,notes\nBC547,,"~5, NPN, TO-92, blue drawer 3"\nResistor,10k,~50\n'


def setup(projects_root):
    d = project(projects_root)
    a = projects_root / "engineering-team"
    a.mkdir(exist_ok=True)
    (a / "workshop.md").write_text(PROFILE)
    (a / "inventory.csv").write_text(CSV)
    return d, a


def changes(intr):
    return {x["path"]: x for x in intr["metadata"]["changes"]}


def test_bought_parts_stage_the_inventory_and_approval_writes_it(projects_root, make_client):
    d, a = setup(projects_root)
    new = CSV.replace("~5, NPN", "~15, NPN")
    mem = StubLLM(default_response=f"<inventory>\n{new}</inventory>")
    c = make_client(StubLLM(responses=["Noted, ten more BC547s."]), memory_llm=mem)
    sid = start(c)
    intr = interrupt(send(c, sid, "I just bought ten BC547s"))
    seen = prompt_text(mem.calls[-1])
    assert "Current Inventory (CSV):\n" + CSV.strip() in seen
    assert list(changes(intr)) == [INV]  # an Inventory-only update is its own Change Set
    assert '-BC547,,"~5, NPN' in changes(intr)[INV]["diff"] and '+BC547,,"~15, NPN' in changes(intr)[INV]["diff"]
    resume(c, sid, intr["id"], "approved")
    assert (a / "inventory.csv").read_text() == new
    assert (a / "workshop.md").read_text() == PROFILE
    assert not (d / ".crew" / "memory.md").exists()


def test_rejection_leaves_the_inventory_unchanged(projects_root, make_client):
    _, a = setup(projects_root)
    mem = StubLLM(default_response=f"<inventory>\n{CSV}BC557,,~10\n</inventory>")
    c = make_client(StubLLM(responses=["ok"]), memory_llm=mem)
    sid = start(c)
    intr = interrupt(send(c, sid, "I also have ten BC557s"))
    assert list(changes(intr)) == [INV]
    resume(c, sid, intr["id"], "rejected", reason="miscounted")
    assert (a / "inventory.csv").read_text() == CSV


def test_owned_things_preferences_and_project_facts_each_land_in_their_place(projects_root, make_client):
    d, a = setup(projects_root)
    inv = CSV + "Hakko FX-888D,,soldering station\n"
    prefs = PROFILE + "- through-hole only\n"
    mem = StubLLM(default_response=f"<memory>\nSupply: 12 V.\n</memory>\n<workshop>\n{prefs}</workshop>\n"
                                   f"<inventory>\n{inv}</inventory>")
    c = make_client(StubLLM(responses=["ok"]), memory_llm=mem)
    sid = start(c)
    intr = interrupt(send(c, sid, "12 V supply. I got a Hakko FX-888D. Through-hole only from now on."))
    seen = prompt_text(mem.calls[-1])
    assert "a thing the user owns (or no longer owns) goes to the Inventory" in seen
    assert "goes to the Inventory and NOT to either markdown file" in seen
    assert "One Item per name and value" in seen and "Remove an Item when the user says none are left" in seen
    assert "Quantity, package, location, specs and anything else go into notes" in seen
    assert set(changes(intr)) == {".crew/memory.md", WP, INV} and len(mem.calls) == 1
    resume(c, sid, intr["id"], "approved")
    assert (a / "inventory.csv").read_text() == inv
    assert (a / "workshop.md").read_text() == prefs
    assert (d / ".crew" / "memory.md").read_text() == "Supply: 12 V.\n"


def test_malformed_invalid_or_identical_inventory_changes_nothing(projects_root, make_client):
    d, a = setup(projects_root)
    for bad in [f"<inventory>\n{CSV}",  # never closed
                "<inventory>\n</inventory>",  # empty
                f"<inventory>{CSV}</inventory><inventory>{CSV}</inventory>",  # twice
                "<inventory>\nname,qty\nBC547,10\n</inventory>",  # wrong header
                "<inventory>\nname,value,notes\n,10k,~50\n</inventory>",  # an Item without a name
                "<inventory>\nname,value,notes\nResistor,10k,~50, drawer 3\n</inventory>",  # unquoted comma
                f"<inventory>\n{CSV}</inventory>"]:  # same as the file
        c = make_client(StubLLM(responses=["ok"]), memory_llm=StubLLM(default_response=bad))
        assert interrupt(send(c, start(c), "I just bought ten BC547s")) is None, bad
    assert (a / "inventory.csv").read_text() == CSV
    assert (a / "workshop.md").read_text() == PROFILE
    assert not (d / ".crew" / "memory.md").exists()


def test_invalid_inventory_does_not_drop_the_other_updates(projects_root, make_client):
    _, a = setup(projects_root)
    mem = StubLLM(default_response=f"<workshop>\n{PROFILE}- through-hole only\n</workshop>\n"
                                   "<inventory>\nname,qty\n</inventory>")
    c = make_client(StubLLM(responses=["ok"]), memory_llm=mem)
    intr = interrupt(send(c, start(c), "through-hole only from now on"))
    assert list(changes(intr)) == [WP]


def test_pass_builds_on_an_inventory_the_lead_already_staged(projects_root, make_client):
    _, a = setup(projects_root)
    staged = CSV + "BC557,,~10\n"
    mem = StubLLM(default_response=f"<inventory>\n{staged}2N3904,,~20\n</inventory>")
    c = make_client(StubLLM(responses=[tool_call("propose_change", {"path": INV, "content": staged}), "Recorded."]),
                    memory_llm=mem)
    intr = interrupt(send(c, start(c), "I have ten BC557s and twenty 2N3904s"))
    assert "BC557,,~10" in prompt_text(mem.calls[-1])  # it saw the staged Inventory, not only the file
    diff = changes(intr)[INV]["diff"]
    assert "+BC557,,~10" in diff and "+2N3904,,~20" in diff
