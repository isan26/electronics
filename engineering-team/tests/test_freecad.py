"""FreeCAD and Parametric Models, through the Web API with a fake CAD Adapter."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fake_cad import FakeCad  # noqa: E402
from stub_llm import prompt_text, tool_call  # noqa: E402
from test_change_sets import interrupt, resume  # noqa: E402
from test_crew import crew, ran  # noqa: E402
from test_session_chat import project, results, send, start  # noqa: E402

CODE = ("save_fcstd('mechanical/box.FCStd'{kw})\n"
        "open('mechanical/box.stl', 'w').write('solid box\\nendsolid box\\n')\n"
        "open('mechanical/box.step', 'w').write('ISO-10303-21;\\n')\n")


def mech_run(code, qa="QA: pass"):
    return crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Mechanical", "task": "Make a box"}),
                      "Box made."],
                Mechanical=[tool_call("execute_code", {"code": code}), "Saved the box."],
                QA=[qa])


def test_cad_status_reports_available_and_not_connected(projects_root, make_client):
    assert make_client(cad=FakeCad(True)).get("/api/cad/status").json()["available"] is True
    s = make_client(cad=FakeCad(False)).get("/api/cad/status").json()
    assert s["available"] is False and "FreeCAD not connected" in s["message"]


def test_unavailable_freecad_mechanical_runs_without_cad_tools(projects_root, make_client):
    project(projects_root)
    cad = FakeCad(False)
    llms = crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Mechanical", "task": "Make a box"}),
                      "No FreeCAD."])
    c = make_client(llms=llms, cad=cad)
    send(c, start(c), "make a box")
    assert cad.opened == 0
    assert "FreeCAD not connected" in prompt_text(llms["Mechanical"].calls[0])


def test_mechanical_instructions_require_parametric_models(projects_root, make_client):
    project(projects_root)
    llms = mech_run("x = 1")
    c = make_client(llms=llms, cad=FakeCad(True))
    send(c, start(c), "make a box")
    p = prompt_text(llms["Mechanical"].calls[0])
    for rule in ("PartDesign", "Params", "one Body per printed part", "Pad/Pocket", "STL and STEP"):
        assert rule in p


def test_staged_exports_join_change_set_and_apply(projects_root, make_client):
    d = project(projects_root)
    llms = mech_run(CODE.format(kw=""))
    c = make_client(llms=llms, cad=FakeCad(True))
    sid = start(c)
    ev = send(c, sid, "make a box")
    assert ran(llms) == {"Lead", "Mechanical", "QA"}
    intr = interrupt(ev)
    changes = {x["path"]: x for x in intr["metadata"]["changes"]}
    assert set(changes) == {"mechanical/box.FCStd", "mechanical/box.stl", "mechanical/box.step"}
    assert changes["mechanical/box.stl"]["preview"] == "stl"
    assert changes["mechanical/box.FCStd"]["check"] == {"ok": True, "problems": []}
    assert not (d / "mechanical").exists()  # only staged
    r = c.get(f"/api/sessions/{sid}/staged/mechanical/box.stl")
    assert r.status_code == 200 and r.text.startswith("solid box")
    assert c.get(f"/api/sessions/{sid}/staged/notes.txt").status_code == 404
    r, _ = resume(c, sid, intr["id"], "approved")
    assert (d / "mechanical" / "box.stl").read_text().startswith("solid box")
    assert (d / "mechanical" / "box.FCStd").is_file()


def test_output_outside_staging_refused(projects_root, make_client):
    project(projects_root)
    outside = projects_root / "escape.stl"
    llms = mech_run(f"open({str(outside)!r}, 'w').write('x')")
    cad = FakeCad(True)
    c = make_client(llms=llms, cad=cad)
    ev = send(c, start(c), "make a box")
    assert not outside.exists() and not cad.inner.log
    assert any("Refused" in r and "outside the staging folder" in r for r in results(ev))
    llms = mech_run("open('../../../escape.stl', 'w').write('x')")
    c = make_client(llms=llms, cad=cad)
    send(c, start(c), "make a box")
    assert not cad.inner.log


def test_part_without_params_or_history_is_marked_failing(projects_root, make_client):
    project(projects_root)
    llms = mech_run(CODE.format(kw=", features=False, params=False"), qa="QA: fail")
    c = make_client(llms=llms, cad=FakeCad(True))
    intr = interrupt(send(c, start(c), "make a box"))
    chk = next(x for x in intr["metadata"]["changes"] if x["path"].endswith(".FCStd"))["check"]
    assert chk["ok"] is False
    assert any("feature history" in p for p in chk["problems"]) and any("Params" in p for p in chk["problems"])
    assert "Parametric check: FAIL" in prompt_text(llms["QA"].calls[0])
