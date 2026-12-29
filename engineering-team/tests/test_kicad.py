"""KiCad schematics and PCBs, through the Web API with a fake KiCad Adapter and kicad-cli."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fake_kicad import FakeKiCad, FakeKiCadCli  # noqa: E402
from stub_llm import prompt_text, tool_call  # noqa: E402
from test_change_sets import interrupt, resume  # noqa: E402
from test_crew import crew, ran  # noqa: E402
from test_session_chat import project, send, start  # noqa: E402


def pcb_run(args):
    return crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "PCB", "task": "Make a board"}),
                      "Board made."],
                PCB=[tool_call("create_project", args), "Created the board."],
                QA=["QA: pass"])


def test_kicad_status_reports_available_and_missing(projects_root, make_client):
    assert make_client(kicad=FakeKiCad(True)).get("/api/kicad/status").json()["available"] is True
    s = make_client(kicad=FakeKiCad(False)).get("/api/kicad/status").json()
    assert s["available"] is False and "KiCad not available" in s["message"]


def test_unavailable_kicad_pcb_runs_without_kicad_tools(projects_root, make_client):
    project(projects_root)
    kicad = FakeKiCad(False)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "PCB", "task": "Make a board"}),
                      "No KiCad."])
    c = make_client(llms=llms, kicad=kicad)
    send(c, start(c), "make a board")
    assert kicad.opened == 0
    assert "KiCad not available" in prompt_text(llms["PCB"].calls[0])


def test_staged_kicad_files_join_change_set_with_previews(projects_root, make_client):
    d = project(projects_root)
    llms = pcb_run({"path": "pcb", "name": "blinky"})
    cli = FakeKiCadCli()
    c = make_client(llms=llms, kicad=FakeKiCad(True), kicad_cli=cli)
    sid = start(c)
    ev = send(c, sid, "make a board")
    assert ran(llms) == {"Lead", "PCB", "QA"}
    assert "staging folder" in prompt_text(llms["PCB"].calls[0])
    intr = interrupt(ev)
    changes = {x["path"]: x for x in intr["metadata"]["changes"]}
    assert set(changes) == {"pcb/blinky.kicad_pro", "pcb/blinky.kicad_sch", "pcb/blinky.kicad_pcb"}
    assert changes["pcb/blinky.kicad_sch"]["preview"] == "kicad"
    assert changes["pcb/blinky.kicad_pcb"]["preview"] == "kicad"
    assert "preview" not in changes["pcb/blinky.kicad_pro"]
    assert not (d / "pcb").exists()  # only staged
    for f, kind in (("blinky.kicad_sch", "sch"), ("blinky.kicad_pcb", "pcb")):
        r = c.get(f"/api/sessions/{sid}/preview/pcb/{f}")
        assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg")
        assert kind in r.text
    assert {cmd[1] for cmd in cli.calls} == {"sch", "pcb"}
    assert c.get(f"/api/sessions/{sid}/preview/pcb/other.kicad_sch").status_code == 404
    resume(c, sid, intr["id"], "approved")
    assert sorted(p.name for p in (d / "pcb").iterdir()) == ["blinky.kicad_pcb", "blinky.kicad_pro", "blinky.kicad_sch"]


def test_preview_degrades_without_kicad_cli(projects_root, make_client):
    project(projects_root)
    for cli, word in ((FakeKiCadCli(present=False), "kicad-cli not found"), (FakeKiCadCli(fail=True), "could not export")):
        c = make_client(llms=pcb_run({"path": "pcb", "name": "blinky"}), kicad=FakeKiCad(True), kicad_cli=cli)
        sid = start(c)
        intr = interrupt(send(c, sid, "make a board"))
        assert any(x.get("preview") == "kicad" for x in intr["metadata"]["changes"])
        r = c.get(f"/api/sessions/{sid}/preview/pcb/blinky.kicad_sch")
        assert r.status_code == 404 and word in r.json()["detail"]


def test_kicad_output_outside_staging_refused(projects_root, make_client):
    project(projects_root)
    kicad = FakeKiCad(True)
    for path in (str(projects_root / "escape"), "../../../escape"):
        llms = pcb_run({"path": path, "name": "x"})
        c = make_client(llms=llms, kicad=kicad)
        send(c, start(c), "make a board")
        observation = prompt_text(llms["PCB"].calls[1])
        assert "Refused" in observation or "blocked" in observation  # adapter or path guard
    assert not kicad.inner.log and not (projects_root / "escape").exists()
