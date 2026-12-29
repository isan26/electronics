import json

from stub_llm import StubLLM, prompt_text, tool_call
from test_change_sets import interrupt, resume
from test_session_chat import project, send

ROOT_README = """# Electronics

An index of the electronics projects in this repository.

| Project | Description |
| --- | --- |
| [Widget](#widget) | A blinking widget |

## [Widget](widget/)

A blinking widget.
"""

SCAFFOLD = tool_call("propose_new_project", {
    "folder": "power meter", "title": "USB Power Meter",
    "description": "Inline USB-C voltage and current meter",
    "agents_md": "Use metric units.", "glossary": "# Glossary\n\n- **Shunt**: sense resistor"})


def new_session(c):
    r = c.post("/api/sessions")
    assert r.status_code == 201 and r.json()["project_id"] is None
    return r.json()["id"]


def scaffold_run(projects_root, make_client, extra=()):
    project(projects_root)
    (projects_root / "README.md").write_text(ROOT_README)
    llm = StubLLM(responses=[SCAFFOLD, "I proposed the scaffold.", *extra])
    c = make_client(llm)
    sid = new_session(c)
    ev = send(c, sid, "a meter that sits inline on a USB-C cable")
    return c, sid, ev, llm


def test_new_project_first_change_set_is_the_scaffold(projects_root, make_client):
    c, sid, ev, _ = scaffold_run(projects_root, make_client)
    intr = interrupt(ev)
    assert intr
    changes = {x["path"]: x["action"] for x in intr["metadata"]["changes"]}
    assert changes == {
        "README.md": "change",
        "power meter/README.md": "add", "power meter/AGENTS.md": "add",
        "power meter/GLOSSARY.md": "add", "power meter/.gitignore": "add",
        "power meter/hardware/.gitkeep": "add", "power meter/firmware/.gitkeep": "add",
        "power meter/docs/.gitkeep": "add"}
    diffs = {x["path"]: x["diff"] for x in intr["metadata"]["changes"]}
    assert "+| [USB Power Meter](#usb-power-meter) | Inline USB-C voltage and current meter |" in diffs["README.md"]
    assert ".crew/staging/" in diffs["power meter/.gitignore"]
    assert not (projects_root / "power meter").exists()  # nothing yet
    assert (projects_root / "README.md").read_text() == ROOT_README


def test_approved_scaffold_appears_in_picker_and_session_continues(projects_root, make_client):
    c, sid, ev, llm = scaffold_run(projects_root, make_client, extra=["hello again"])
    r, ev2 = resume(c, sid, interrupt(ev)["id"], "approved")
    applied = next(e for e in ev2 if e["type"] == "CUSTOM" and e["name"] == "change_set_applied")["value"]
    assert applied["project"]["id"] == "power meter"
    d = projects_root / "power meter"
    for f in ("README.md", "AGENTS.md", "GLOSSARY.md", ".gitignore"):
        assert (d / f).is_file()
    for f in ("hardware", "firmware", "docs"):
        assert (d / f).is_dir()
    assert (d / "AGENTS.md").read_text() == "Use metric units.\n"
    projects = {p["id"]: p for p in c.get("/api/projects").json()["projects"]}
    assert projects["power meter"]["title"] == "USB Power Meter"
    assert projects["power meter"]["description"] == "Inline USB-C voltage and current meter"
    assert projects["widget"]["title"] == "Widget"  # other rows intact
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["project_id"] == "power meter" and len(view["messages"]) == 2
    send(c, sid, "what next?", run="r5")
    assert "Inline USB-C voltage" in prompt_text(llm.calls[-1])  # now runs on the Project
    assert [s["id"] for s in c.get("/api/projects/power meter/sessions").json()["sessions"]] == [sid]


def test_rejected_scaffold_creates_nothing(projects_root, make_client):
    c, sid, ev, _ = scaffold_run(projects_root, make_client)
    before = sorted(p.name for p in projects_root.iterdir())
    assert "power meter" not in before
    r, ev2 = resume(c, sid, interrupt(ev)["id"], "rejected")
    assert r.status_code == 200
    assert sorted(p.name for p in projects_root.iterdir()) == before
    assert (projects_root / "README.md").read_text() == ROOT_README
    assert "power meter" not in {p["id"] for p in c.get("/api/projects").json()["projects"]}


def test_scaffold_cannot_touch_other_projects(projects_root, make_client):
    project(projects_root)
    llm = StubLLM(responses=[
        tool_call("propose_change", {"path": "widget/notes.txt", "content": "x"}),
        tool_call("read_file", {"path": "widget/notes.txt"}),
        tool_call("propose_new_project", {"folder": "widget", "title": "W", "description": "d"}),
        "done"])
    c = make_client(llm)
    ev = send(c, new_session(c), "go")
    assert interrupt(ev) is None
    assert "330 ohm" not in json.dumps(ev)


def test_project_without_agents_md_gets_a_starter(projects_root, make_client):
    d = project(projects_root)
    (d / "AGENTS.md").unlink()
    llm = StubLLM(responses=[tool_call("propose_change", {"path": "AGENTS.md", "content": "Be brief.\n"}), "ok"])
    c = make_client(llm)
    sid = c.post("/api/projects/widget/sessions").json()["id"]
    intr = interrupt(send(c, sid, "hi"))
    assert "no AGENTS.md" in prompt_text(llm.calls[0])
    assert {x["path"]: x["action"] for x in intr["metadata"]["changes"]} == {"AGENTS.md": "add"}


def test_existing_agents_md_is_kept(projects_root, make_client):
    d = project(projects_root)
    llm = StubLLM(responses=[tool_call("propose_change", {"path": "AGENTS.md", "content": "Be brief.\n"}), "ok"])
    c = make_client(llm)
    sid = c.post("/api/projects/widget/sessions").json()["id"]
    assert interrupt(send(c, sid, "hi")) is None
    assert "no AGENTS.md" not in prompt_text(llm.calls[0])
    assert "Always use metric units." in prompt_text(llm.calls[0])
    assert (d / "AGENTS.md").read_text() == "Always use metric units.\n"


def test_fetch_page_reads_pdf(monkeypatch):
    import httpx
    from pypdf import PdfWriter
    import io
    from engineering_team.crew import FetchPage
    buf = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(72, 72)
    w.write(buf)
    monkeypatch.setattr(httpx, "get", lambda *a, **k: httpx.Response(
        200, content=buf.getvalue(), headers={"content-type": "application/pdf"},
        request=httpx.Request("GET", a[0])))
    out = FetchPage()._run("https://example.com/ds.pdf")
    assert "pypdf" not in out and "Could not" not in out
