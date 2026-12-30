"""Attachments in a new-Project draft: kept in the draft's temporary area (also across a rejected
scaffold), moved into the Project when the scaffold is adopted, and dropped when the draft ends: the
user leaves it, the app stops, or (after a killed app) the next start sweeps them."""
import tempfile

import pytest
from stub_llm import StubLLM, prompt_text
from test_attachments import PNG, events, send, upload
from test_change_sets import interrupt, resume
from test_new_project import ROOT_README, SCAFFOLD, new_session
from test_session_chat import project

SKETCH = b"meter sketch: shunt on the low side\n"


@pytest.fixture
def temp_root(tmp_path, monkeypatch):
    """The system temp folder, moved into the test's own folder so it can be looked at."""
    d = tmp_path / "tmp"
    d.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(d))
    return d


def files_under(d, data):
    return [p for p in d.rglob("*") if p.is_file() and p.read_bytes() == data]


def draft_with_attachments(projects_root, make_client, extra=()):
    """A new-Project Session whose first message carries a text and an image Attachment and
    whose reply proposes the scaffold."""
    project(projects_root)
    (projects_root / "README.md").write_text(ROOT_README)
    llm = StubLLM(responses=[SCAFFOLD, "I proposed the scaffold.", *extra])
    c = make_client(llm)
    sid = new_session(c)
    recs = [upload(c, sid, "sketch.txt", SKETCH).json(), upload(c, sid, "board.png", PNG).json()]
    ev = events(send(c, sid, "a meter that sits inline on a USB-C cable", [r["id"] for r in recs]))
    return c, sid, recs, ev, llm


def test_draft_uploads_are_kept_in_a_temporary_area_and_served_from_it(projects_root, make_client, temp_root):
    project(projects_root)
    c = make_client(StubLLM())
    sid = new_session(c)
    r = upload(c, sid, "sketch.txt", SKETCH)
    assert r.status_code == 201, r.text
    assert files_under(temp_root, SKETCH)  # in the draft's temporary area
    assert not files_under(projects_root, SKETCH)  # no Project exists yet
    got = c.get(f"/api/sessions/{sid}/attachments/{r.json()['id']}")
    assert got.status_code == 200 and got.content == SKETCH


def test_adopting_the_scaffold_moves_them_into_the_project(projects_root, make_client, temp_root):
    c, sid, recs, ev, llm = draft_with_attachments(projects_root, make_client, extra=["Shunt noted."])
    r, ev2 = resume(c, sid, interrupt(ev)["id"], "approved")
    assert any(e["type"] == "CUSTOM" and e["name"] == "change_set_applied" for e in ev2)
    folder = projects_root / "power meter" / ".crew" / "attachments" / sid
    assert files_under(folder, SKETCH) and files_under(folder, PNG)
    assert not files_under(temp_root, SKETCH) and not files_under(temp_root, PNG)  # moved, not copied
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["messages"][0]["attachments"] == recs  # still shown with the message
    for rec, data in zip(recs, (SKETCH, PNG)):
        got = c.get(f"/api/sessions/{sid}/attachments/{rec['id']}")
        assert got.status_code == 200 and got.content == data  # and still openable
    events(send(c, sid, "go on", run="r5"))
    assert "meter sketch: shunt on the low side" in prompt_text(llm.calls[-1])  # the Lead still reads it


def test_adopted_attachments_survive_a_restart(projects_root, make_client, temp_root):
    c, sid, recs, ev, _ = draft_with_attachments(projects_root, make_client)
    resume(c, sid, interrupt(ev)["id"], "approved")
    c2 = make_client(StubLLM())
    got = c2.get(f"/api/sessions/{sid}/attachments/{recs[1]['id']}")
    assert got.status_code == 200 and got.content == PNG


def test_rejecting_the_scaffold_keeps_the_drafts_attachments(projects_root, make_client, temp_root):
    c, sid, recs, ev, llm = draft_with_attachments(projects_root, make_client,
                                                   extra=["QA: pass", "Understood.", SCAFFOLD,
                                                          "Proposed again.", "QA: pass"])
    r, ev2 = resume(c, sid, interrupt(ev)["id"], "rejected")
    assert any(e["type"] == "CUSTOM" and e["name"] == "change_set_rejected" for e in ev2)
    assert files_under(temp_root, SKETCH) and files_under(temp_root, PNG)  # the draft goes on, and keeps them
    assert not files_under(projects_root, SKETCH)
    assert c.get(f"/api/sessions/{sid}").json()["messages"][0]["attachments"] == recs  # chips still work
    for rec, data in zip(recs, (SKETCH, PNG)):
        assert c.get(f"/api/sessions/{sid}/attachments/{rec['id']}").content == data
    n = len(llm.calls)
    events(send(c, sid, "call it power meter after all", run="r5"))
    assert "meter sketch: shunt on the low side" in prompt_text(llm.calls[n])  # the Lead still reads it
    ev3 = events(send(c, sid, "propose it again", run="r6"))
    resume(c, sid, interrupt(ev3)["id"], "approved", run="r7")
    folder = projects_root / "power meter" / ".crew" / "attachments" / sid
    assert files_under(folder, SKETCH) and files_under(folder, PNG)  # the second scaffold takes them along


def test_leaving_a_draft_drops_it_with_its_attachments(projects_root, make_client, temp_root):
    project(projects_root)
    c = make_client(StubLLM())
    sid = new_session(c)
    rec = upload(c, sid, "sketch.txt", SKETCH).json()
    assert c.delete(f"/api/sessions/{sid}").status_code == 204
    assert not files_under(temp_root, SKETCH)
    assert not list(temp_root.glob("engineering-team-*"))  # its staging area too
    assert c.get(f"/api/sessions/{sid}").status_code == 404
    assert c.get(f"/api/sessions/{sid}/attachments/{rec['id']}").status_code == 404
    assert c.delete(f"/api/sessions/{sid}").status_code == 404


def test_a_project_session_is_not_dropped_by_leaving_it(projects_root, make_client, temp_root):
    c, sid, recs, ev, _ = draft_with_attachments(projects_root, make_client)
    resume(c, sid, interrupt(ev)["id"], "approved")  # the draft became the new Project's Session
    assert c.delete(f"/api/sessions/{sid}").status_code == 409
    assert c.get(f"/api/sessions/{sid}/attachments/{recs[0]['id']}").content == SKETCH


def test_an_abandoned_draft_is_dropped_with_its_attachments_when_the_app_stops(projects_root, make_client,
                                                                                temp_root):
    project(projects_root)
    with make_client(StubLLM()) as c:  # the app starts and, on leaving, shuts down
        sid = new_session(c)
        upload(c, sid, "sketch.txt", SKETCH)
        assert files_under(temp_root, SKETCH)
    assert not files_under(temp_root, SKETCH)
    assert not list(temp_root.glob("engineering-team-*"))  # nothing left behind


def test_leftover_draft_attachments_are_swept_when_the_app_starts(projects_root, make_client, temp_root):
    """A killed app never ran its shutdown: the next start removes its drafts' Attachments."""
    left = temp_root / "engineering-team-attach-x1y2z3" / ("0" * 32)
    left.mkdir(parents=True)
    (left / "sketch.txt").write_bytes(SKETCH)
    other = temp_root / "someone-else"
    other.mkdir()
    project(projects_root)
    with make_client(StubLLM()):
        assert not (temp_root / "engineering-team-attach-x1y2z3").exists()
    assert other.is_dir()  # other temp folders are left alone
