"""Workshop Profile kept up to date (ticket 19): the Memory-update pass routes workshop facts to
the Workshop Profile and Project facts to Memory, replaces contradicted lines, and a profile-only
update comes as its own Change Set."""
from stub_llm import StubLLM, prompt_text, tool_call
from test_change_sets import interrupt, resume
from test_crew import crew
from test_open_questions import BED
from test_session_chat import project, send, start

WP = "@engineering-team/workshop.md"
PROFILE = "# Workshop Profile\n\n## Printers\n\n- Prusa MK4, bed 250 x 210 mm\n\n## Tools\n\n- multimeter\n"


def setup(projects_root):
    d = project(projects_root)
    a = projects_root / "engineering-team"
    a.mkdir(exist_ok=True)
    (a / "workshop.md").write_text(PROFILE)
    return d, a


def changes(intr):
    return {x["path"]: x for x in intr["metadata"]["changes"]}


def test_workshop_answer_goes_to_profile_not_memory(projects_root, make_client):
    d, a = setup(projects_root)
    new_profile = PROFILE.replace("- Prusa MK4, bed 250 x 210 mm", "- Prusa MK4, bed 256 x 256 mm")
    mem = StubLLM(default_response=f"<workshop>\n{new_profile}</workshop>")
    llms = crew(Lead=[tool_call("raise_question", BED), "Waiting for your bed size.", "Thanks, noted."])
    c = make_client(llms=llms, memory_llm=mem)
    sid = start(c)
    send(c, sid, "make a domino stand")
    ev = send(c, sid, "My bed is 256 x 256 mm.", run="r2")
    seen = prompt_text(mem.calls[-1])
    assert "Current Workshop Profile:\n# Workshop Profile" in seen and "bed 250 x 210 mm" in seen
    assert "What is your printer's bed size?" in seen and "The user's answer: My bed is 256 x 256 mm." in seen
    assert "workshop fact goes to the Workshop Profile and NOT to Memory" in seen
    intr = interrupt(ev)
    assert list(changes(intr)) == [WP]  # nothing for Memory
    resume(c, sid, intr["id"], "approved")
    assert (a / "workshop.md").read_text() == new_profile
    assert not (d / ".crew" / "memory.md").exists()


def test_fact_in_passing_replaces_contradicting_line(projects_root, make_client):
    _, a = setup(projects_root)
    new_profile = PROFILE.replace("- Prusa MK4, bed 250 x 210 mm", "- Bambu Lab P1S, bed 256 x 256 mm")
    mem = StubLLM(default_response=f"<workshop>\n{new_profile}</workshop>")
    c = make_client(StubLLM(responses=["Nice printer."]), memory_llm=mem)
    sid = start(c)
    intr = interrupt(send(c, sid, "I just got a P1S, it replaces the MK4"))
    assert "replace that line instead of\nadding a second one" in prompt_text(mem.calls[-1])
    diff = changes(intr)[WP]["diff"]
    assert "-- Prusa MK4, bed 250 x 210 mm" in diff and "+- Bambu Lab P1S, bed 256 x 256 mm" in diff
    resume(c, sid, intr["id"], "approved")
    text = (a / "workshop.md").read_text()
    assert text.count("bed ") == 1 and "Prusa" not in text and "- multimeter" in text


def test_profile_only_change_set(projects_root, make_client):
    d, a = setup(projects_root)
    mem = StubLLM(default_response=f"NO_CHANGE to Memory.\n<workshop>\n{PROFILE}- hot-air station\n</workshop>")
    c = make_client(StubLLM(responses=["Good to know.", "ok"]), memory_llm=mem)
    sid = start(c)
    ev = send(c, sid, "by the way I have a hot-air station now")
    intr = interrupt(ev)
    assert intr and list(changes(intr)) == [WP] and intr["metadata"]["changes"][0]["action"] == "change"
    assert "1 file change" in str(intr)
    resume(c, sid, intr["id"], "rejected", reason="not yet")
    assert (a / "workshop.md").read_text() == PROFILE


def test_project_answer_still_goes_to_memory(projects_root, make_client):
    d, a = setup(projects_root)
    q = {"question": "Which supply voltage does the meter run on?", "default": "5 V"}
    mem = StubLLM(default_response="<memory>\nSupply: 12 V.\n</memory>")
    llms = crew(Lead=[tool_call("raise_question", q), "Waiting.", "12 V it is."])
    c = make_client(llms=llms, memory_llm=mem)
    sid = start(c)
    send(c, sid, "a power meter")
    intr = interrupt(send(c, sid, "12 V", run="r2"))
    assert list(changes(intr)) == [".crew/memory.md"]
    resume(c, sid, intr["id"], "approved")
    assert (d / ".crew" / "memory.md").read_text() == "Supply: 12 V.\n"
    assert (a / "workshop.md").read_text() == PROFILE


def test_both_files_in_one_pass(projects_root, make_client):
    d, a = setup(projects_root)
    mem = StubLLM(default_response=f"<memory>\nSupply: 12 V.\n</memory>\n<workshop>\n{PROFILE}- scope\n</workshop>")
    c = make_client(StubLLM(responses=["ok"]), memory_llm=mem)
    intr = interrupt(send(c, start(c), "12 V supply; also I bought a scope"))
    assert set(changes(intr)) == {".crew/memory.md", WP}
    assert len(mem.calls) == 1  # one pass, one call


def test_parse_failure_changes_nothing(projects_root, make_client):
    d, a = setup(projects_root)
    for bad in ["<workshop>\n- only half a file", "<workshop>\n</workshop>",
                "<workshop>a</workshop><workshop>b</workshop>", "Sure! Your bed is 256 mm."]:
        c = make_client(StubLLM(responses=["ok"]), memory_llm=StubLLM(default_response=bad))
        assert interrupt(send(c, start(c), "my bed is actually 256 mm")) is None, bad
    assert (a / "workshop.md").read_text() == PROFILE
    assert not (d / ".crew" / "memory.md").exists()


def test_pass_builds_on_a_profile_the_lead_already_staged(projects_root, make_client):
    _, a = setup(projects_root)
    staged = PROFILE + "- scope\n"
    mem = StubLLM(default_response=f"<workshop>\n{staged}- hot-air station\n</workshop>")
    c = make_client(StubLLM(responses=[tool_call("propose_change", {"path": WP, "content": staged}), "Recorded."]),
                    memory_llm=mem)
    intr = interrupt(send(c, start(c), "I have a scope and a hot-air station"))
    assert "- scope" in prompt_text(mem.calls[-1])  # it saw the staged profile, not only the file
    assert "+- scope" in changes(intr)[WP]["diff"] and "+- hot-air station" in changes(intr)[WP]["diff"]


def test_lead_and_mechanical_check_profile_first(projects_root, make_client):
    setup(projects_root)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Mechanical", "task": "size a box"}),
                      "Done."])
    c = make_client(llms=llms)
    send(c, start(c), "a box")
    lead = prompt_text(llms["Lead"].calls[0])
    assert "in this order, the Workshop Profile, Memory, the Project Instructions" in lead
    mech = prompt_text(llms["Mechanical"].calls[0])
    assert "printer bed in the Workshop Profile" in mech and "without asking or stating an Assumption" in mech
