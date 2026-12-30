"""A delegated Assignment gets only the Attachments the Lead names for it (ticket 27)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import tool_call, prompt_text  # noqa: E402
from test_attachments import PNG, PDF, events, send, upload  # noqa: E402
from test_assignments import custom  # noqa: E402
from test_crew import crew  # noqa: E402
from test_native_files import VisionStub, files_of, without_file_processing, text_pdf  # noqa: E402
from test_session_chat import project, start  # noqa: E402


def delegate(specialist, task, attachments=None):
    args = {"specialist": specialist, "task": task}
    if attachments is not None:
        args["attachments"] = attachments
    return tool_call("delegate_to_specialist", args)


def tool_results(lead):
    """The text of every tool result the Lead was given back."""
    return "\n".join(prompt_text(call) for call in lead.calls[1:])


def test_a_delegated_assignment_gets_only_the_attachments_it_names(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[delegate("Electronics", "Check the sensor wiring", ["A3144-datasheet.pdf", "wiring.md"]),
                      "Wired."])
    llms["Electronics"] = VisionStub(provider="anthropic", default_response="Pin 3 is the output.")
    c = make_client(llms=llms)
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", PDF).json()
    png = upload(c, sid, "tray-sketch.png", PNG).json()
    md = upload(c, sid, "wiring.md", b"Sensor OUT goes to D2.\n").json()
    notes = upload(c, sid, "notes.txt", b"Unrelated shopping list.\n").json()
    events(send(c, sid, "Wire the sensor", [pdf["id"], png["id"], md["id"], notes["id"]]))
    spec = llms["Electronics"].calls[0]
    assert set(files_of(spec)) == {"A3144-datasheet.pdf"}  # the sketch was not named
    assert files_of(spec)["A3144-datasheet.pdf"].read() == PDF
    prompt = prompt_text(spec)
    assert "Sensor OUT goes to D2." in prompt  # a named text Attachment is fenced into the task
    assert "Unrelated shopping list." not in prompt and "notes.txt" not in prompt
    assert "tray-sketch.png" not in prompt


def test_an_assignment_naming_no_attachments_gets_none(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[delegate("Electronics", "Pick a resistor"), "Done."])
    llms["Electronics"] = VisionStub(provider="anthropic", default_response="220 ohm.")
    c = make_client(llms=llms)
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", PDF).json()
    events(send(c, sid, "Pick a resistor", [pdf["id"]]))
    spec = llms["Electronics"].calls[0]
    assert files_of(spec) == {}
    assert "A3144-datasheet.pdf" not in prompt_text(spec)


def test_an_attachment_from_an_earlier_message_can_be_named(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=["Noted.", delegate("Electronics", "Use the datasheet I sent earlier", ["A3144-datasheet.pdf"]),
                      "Done."])
    llms["Electronics"] = VisionStub(provider="anthropic", default_response="Pin 3.")
    c = make_client(llms=llms)
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", PDF).json()
    events(send(c, sid, "The datasheet", [pdf["id"]]))
    events(send(c, sid, "Which pin is the output? Use the datasheet I sent earlier", run="r2"))
    assert set(files_of(llms["Electronics"].calls[0])) == {"A3144-datasheet.pdf"}
    # the Lead is told it can name earlier Attachments for an Assignment
    assert "delegate_to_specialist's attachments" in prompt_text(llms["Lead"].calls[-1])


def test_unknown_attachment_names_are_reported_back_to_the_lead(projects_root, make_client):
    project(projects_root)
    llms = crew(Lead=[delegate("Electronics", "Check it", ["A3144-datasheet.pdf", "missing.pdf"]), "Done."])
    llms["Electronics"] = VisionStub(provider="anthropic", default_response="Checked.")
    c = make_client(llms=llms)
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", PDF).json()
    ev = events(send(c, sid, "Check it", [pdf["id"]]))
    assert set(files_of(llms["Electronics"].calls[0])) == {"A3144-datasheet.pdf"}
    result = tool_results(llms["Lead"])
    assert "no Attachment named 'missing.pdf'" in result  # the unknown name is reported back,
    assert "(Attachments: A3144-datasheet.pdf)" in result  # with the names the Lead can use
    [started] = custom(ev, "assignment_started")
    assert started["attachments"] == ["A3144-datasheet.pdf"]


def test_assignment_events_and_saved_assignments_carry_the_received_attachment_names(projects_root, make_client):
    from stub_llm import StubLLM
    project(projects_root)
    llms = crew(Lead=[delegate("Electronics", "Check it", ["wiring.md"]), delegate("Firmware", "Blink"), "Done."])
    c = make_client(llms=llms)
    sid = start(c)
    md = upload(c, sid, "wiring.md", b"OUT to D2\n").json()
    ev = events(send(c, sid, "Go", [md["id"]]))
    assert [(s["role"], s["attachments"]) for s in custom(ev, "assignment_started")] == [
        ("Electronics", ["wiring.md"]), ("Firmware", [])]
    view = make_client(StubLLM()).get(f"/api/sessions/{sid}").json()  # a reopened Session
    saved = view["messages"][1]["crew"]["assignments"]
    assert [(a["role"], a["attachments"]) for a in saved] == [("Electronics", ["wiring.md"]), ("Firmware", [])]


def test_without_file_processing_a_named_pdf_reaches_the_specialist_as_text(projects_root, make_client, monkeypatch):
    without_file_processing(monkeypatch)
    project(projects_root)
    llms = crew(Lead=[delegate("Electronics", "Check it", ["A3144-datasheet.pdf"]), "Done."])
    llms["Electronics"] = VisionStub(provider="anthropic", default_response="Pin 3.")
    c = make_client(llms=llms)
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", text_pdf("Pin 3 is the open-collector output")).json()
    events(send(c, sid, "Check it", [pdf["id"]]))
    spec = llms["Electronics"].calls[0]
    assert files_of(spec) == {}
    assert "Pin 3 is the open-collector output" in prompt_text(spec)
