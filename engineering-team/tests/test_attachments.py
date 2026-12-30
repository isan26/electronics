"""Attachments: upload, storage, serving, sending with a message, and what the Lead receives."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, prompt_text  # noqa: E402
from test_session_chat import project, start, types  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PDF = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def upload(client, sid, name, data, media_type="application/octet-stream"):
    return client.post(f"/api/sessions/{sid}/attachments", files={"file": (name, data, media_type)})


def send(client, sid, text, ids=(), run="r1"):
    body = {"threadId": sid, "runId": run, "state": {}, "messages": [{"id": "m1", "role": "user", "content": text}],
            "tools": [], "context": [], "forwardedProps": {"attachments": list(ids)}}
    return client.post("/api/agent", json=body, headers={"accept": "text/event-stream"})


def events(r):
    assert r.status_code == 200, r.text
    return [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]


def test_upload_a_text_file_returns_its_record_and_stores_it_with_the_session(projects_root, make_client):
    d = project(projects_root)
    c = make_client(StubLLM())
    sid = start(c)
    r = upload(c, sid, "main.ino", b"void setup() {}\nvoid loop() {}\n", "text/plain")
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["name"] == "main.ino" and rec["kind"] == "text" and rec["size"] == 31
    assert rec["media_type"].startswith("text/")
    stored = [p for p in (d / ".crew" / "attachments" / sid).rglob("*") if p.is_file()]
    assert any(p.read_bytes() == b"void setup() {}\nvoid loop() {}\n" for p in stored)


def test_pdfs_images_and_kicad_text_are_accepted_with_their_kind(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM())
    sid = start(c)
    cases = {"tile-spec.pdf": (PDF, "pdf", "application/pdf"), "sketch.png": (PNG, "image", "image/png"),
             "photo.JPG": (b"\xff\xd8\xff\xe0" + b"\x00" * 32, "image", "image/jpeg"),
             "anim.gif": (b"GIF89a" + b"\x00" * 16, "image", "image/gif"),
             "pic.webp": (b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 16, "image", "image/webp"),
             "board.kicad_sch": (b"(kicad_sch (version 20231120))\n", "text", None),
             "parts.csv": (b"ref,value\nR1,330\n", "text", "text/csv")}
    for name, (data, kind, media) in cases.items():
        r = upload(c, sid, name, data)
        assert r.status_code == 201, (name, r.text)
        assert r.json()["kind"] == kind, name
        if media:
            assert r.json()["media_type"] == media, name


def test_other_types_and_fakes_are_refused_with_a_message_naming_the_file(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM())
    sid = start(c)
    for name, data in {"setup.exe": b"MZ\x90\x00", "model.stl": b"solid x\nendsolid x\n",
                       "fake.pdf": b"just text, not a pdf", "fake.png": b"GIF89a....",
                       "binary.txt": b"abc\x00\x01\x02"}.items():
        r = upload(c, sid, name, data)
        assert r.status_code == 415, (name, r.status_code)
        assert name in r.json()["detail"]
    assert not list((projects_root / "widget").glob(".crew/attachments/**/*.*"))  # nothing was stored


def test_files_over_20_mb_are_refused(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM())
    sid = start(c)
    r = upload(c, sid, "huge.txt", b"a" * (20 * 1024 * 1024 + 1))
    assert r.status_code == 413 and "huge.txt" in r.json()["detail"] and "20 MB" in r.json()["detail"]
    assert upload(c, sid, "just-fits.txt", b"a" * (20 * 1024 * 1024)).status_code == 201


def test_an_attachment_is_served_with_a_safe_type_and_only_to_its_session(projects_root, make_client):
    project(projects_root)
    project(projects_root, "other")
    c = make_client(StubLLM())
    sid = start(c)
    png = upload(c, sid, "sketch.png", PNG).json()
    pdf = upload(c, sid, "spec.pdf", PDF).json()
    html = upload(c, sid, "page.md", b"<script>alert(1)</script>\n").json()
    r = c.get(f"/api/sessions/{sid}/attachments/{png['id']}")
    assert r.status_code == 200 and r.content == PNG and r.headers["content-type"] == "image/png"
    assert r.headers["content-disposition"].startswith("inline")
    r = c.get(f"/api/sessions/{sid}/attachments/{pdf['id']}")
    assert r.headers["content-type"] == "application/pdf" and r.headers["content-disposition"].startswith("inline")
    r = c.get(f"/api/sessions/{sid}/attachments/{html['id']}")
    assert r.headers["content-type"].startswith("text/plain") and r.headers["x-content-type-options"] == "nosniff"
    other = start(c, "other")
    assert c.get(f"/api/sessions/{other}/attachments/{png['id']}").status_code == 404
    second = start(c)  # a newer Session of the same Project
    assert c.get(f"/api/sessions/{second}/attachments/{png['id']}").status_code == 404
    assert c.get(f"/api/sessions/{sid}/attachments/..%2F..%2Fsessions").status_code == 404


def test_attachments_folder_is_git_ignored_repository_wide():
    repo = Path(__file__).resolve().parents[2]
    probe = "some-project/.crew/attachments/0123/abcd/datasheet.pdf"
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", probe], cwd=repo)
    assert r.returncode == 0, ".crew/attachments/ is not ignored by the repository's .gitignore"


def test_a_message_is_saved_with_its_attachment_records_and_history_names_them(projects_root, make_client):
    d = project(projects_root)
    c = make_client(StubLLM(default_response="Got them."))
    sid = start(c)
    ino = upload(c, sid, "main.ino", b"void setup() {}\n").json()
    pdf = upload(c, sid, "ATtiny85-datasheet.pdf", PDF).json()
    ev = events(send(c, sid, "Check the reset pin", [ino["id"], pdf["id"]]))
    assert types(ev)[-1] == "RUN_FINISHED"
    view = c.get(f"/api/sessions/{sid}").json()
    user = view["messages"][0]
    assert user["role"] == "user" and user["content"] == "Check the reset pin"
    assert user["attachments"] == [ino, pdf]
    hist = (d / ".crew" / "history" / view["history_file"]).read_text()
    assert "Attachments: main.ino, ATtiny85-datasheet.pdf" in hist


def test_a_message_can_be_only_attachments(projects_root, make_client):
    d = project(projects_root)
    llm = StubLLM(default_response="Thanks for the sketch.")
    c = make_client(llm)
    sid = start(c)
    png = upload(c, sid, "breadboard.png", PNG).json()
    ev = events(send(c, sid, "", [png["id"]]))
    assert types(ev)[-1] == "RUN_FINISHED"
    view = c.get(f"/api/sessions/{sid}").json()
    assert view["messages"][0]["content"] == "" and view["messages"][0]["attachments"] == [png]
    assert view["title"] == "breadboard.png"
    assert "Attachments: breadboard.png" in (d / ".crew" / "history" / view["history_file"]).read_text()
    assert send(c, sid, "", []).status_code == 422  # still nothing to send


def test_only_an_empty_message_without_attachments_is_refused(projects_root, make_client):
    """Whitespace is still a message, as before Attachments: only no text and no Attachments is refused."""
    project(projects_root)
    c = make_client(StubLLM(default_response="Yes?"))
    sid = start(c)
    assert types(events(send(c, sid, "  \n", [])))[-1] == "RUN_FINISHED"
    assert c.get(f"/api/sessions/{sid}").json()["messages"][0]["content"] == "  \n"


def test_unknown_foreign_and_too_many_attachments_are_refused(projects_root, make_client):
    project(projects_root)
    project(projects_root, "other")
    c = make_client(StubLLM(default_response="ok"))
    other = start(c, "other")
    foreign = upload(c, other, "notes.txt", b"theirs\n").json()
    sid = start(c)
    r = send(c, sid, "hi", ["0" * 32])
    assert r.status_code == 422 and "Unknown Attachment" in r.json()["detail"]
    r = send(c, sid, "hi", [foreign["id"]])
    assert r.status_code == 422
    r = send(c, sid, "hi", "not-a-list")
    assert r.status_code == 422
    ids = [upload(c, sid, f"f{i}.txt", b"x\n").json()["id"] for i in range(11)]
    r = send(c, sid, "hi", ids)
    assert r.status_code == 422 and "at most 10" in r.json()["detail"]
    assert c.get(f"/api/sessions/{sid}").json()["messages"] == []  # nothing was sent
    assert types(events(send(c, sid, "hi", ids[:10])))[-1] == "RUN_FINISHED"


def test_the_lead_prompt_lists_session_attachments_and_includes_text_ones(projects_root, make_client):
    project(projects_root)
    lead = StubLLM(default_response="Noted.")
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    ino = upload(c, sid, "main.ino", b"#define RESET_PIN 5\nvoid setup() {}\n").json()
    events(send(c, sid, "Here is my sketch", [ino["id"]]))
    first = prompt_text(lead.calls[0])
    assert "main.ino" in first and "#define RESET_PIN 5" in first
    assert "```ino\n#define RESET_PIN 5" in first

    pdf = upload(c, sid, "datasheet.pdf", PDF).json()
    big = upload(c, sid, "big.csv", b"x," * 40_000).json()
    lead.reset()
    events(send(c, sid, "And the datasheet", [pdf["id"], big["id"]], run="r2"))
    second = prompt_text(lead.calls[0])
    # every Attachment of the Session, by name and kind; the earlier text one is still included
    assert "main.ino (text" in second and "datasheet.pdf (pdf" in second and "big.csv (text" in second
    assert "#define RESET_PIN 5" in second
    assert "x," * 15_000 in second and "x," * 40_000 not in second
    assert "Truncated" in second
    # History in the prompt notes which earlier message carried which Attachments
    assert "[Attachments: main.ino]" in second


def test_attachments_stay_shown_and_openable_after_a_restart_and_in_a_read_only_session(projects_root, make_client):
    project(projects_root)
    c = make_client(StubLLM(default_response="ok"))
    sid = start(c)
    png = upload(c, sid, "sketch.png", PNG).json()
    events(send(c, sid, "My sketch", [png["id"]]))
    start(c)  # a newer Session: this one is read-only now
    c2 = make_client(StubLLM())  # as after a restart
    view = c2.get(f"/api/sessions/{sid}").json()
    assert view["read_only"] and view["messages"][0]["attachments"] == [png]
    r = c2.get(f"/api/sessions/{sid}/attachments/{png['id']}")
    assert r.status_code == 200 and r.content == PNG
    assert upload(c2, sid, "late.txt", b"x\n").status_code == 409  # no new uploads to a read-only Session


def test_the_crew_cannot_propose_changes_inside_the_attachments_folder(projects_root, make_client):
    from stub_llm import tool_call
    project(projects_root)
    lead = StubLLM(responses=[tool_call("propose_change", {"path": ".crew/attachments/x/evil.txt", "content": "x"}),
                              "Done."])
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    ev = events(send(c, sid, "try it"))
    assert any("cannot be changed" in e["content"] for e in ev if e["type"] == "TOOL_CALL_RESULT")


# --- ticket 28: copying an Attachment into the Project ----------------------------------

def _copy_run(projects_root, make_client, path="docs/datasheets/A3144.pdf", name="A3144.pdf"):
    from stub_llm import tool_call
    from test_change_sets import interrupt
    d = project(projects_root)
    lead = StubLLM(responses=[tool_call("copy_attachment", {"attachment": name, "path": path}),
                              "Copied the datasheet."])
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    pdf = upload(c, sid, "A3144.pdf", PDF).json()
    ev = events(send(c, sid, "Keep the datasheet", [pdf["id"]]))
    return d, c, sid, ev, interrupt(ev)


def test_the_lead_copies_a_pdf_attachment_into_the_change_set_and_approve_writes_it(projects_root, make_client):
    from test_change_sets import resume
    d, c, sid, ev, intr = _copy_run(projects_root, make_client)
    assert intr and intr["reason"] == "human_approval"
    assert not (d / "docs").exists()  # staged only
    (row,) = intr["metadata"]["changes"]
    assert (row["path"], row["action"]) == ("docs/datasheets/A3144.pdf", "add")
    assert row["diff"] is None and row["added"] is None and row["removed"] is None
    assert row["from_attachment"] == "A3144.pdf"
    reopened = c.get(f"/api/sessions/{sid}").json()["pending_approval"]["changes"]
    assert reopened[0]["from_attachment"] == "A3144.pdf"
    r, ev2 = resume(c, sid, intr["id"], "approved")
    assert r.status_code == 200 and ev2[-1]["type"] == "RUN_FINISHED"
    assert (d / "docs" / "datasheets" / "A3144.pdf").read_bytes() == PDF


def test_reject_leaves_the_project_without_the_copy(projects_root, make_client):
    from test_change_sets import resume
    d, c, sid, ev, intr = _copy_run(projects_root, make_client)
    r, _ = resume(c, sid, intr["id"], "rejected", reason="not needed")
    assert r.status_code == 200
    assert not (d / "docs").exists() and not (d / ".crew" / "staging").exists()


def test_unknown_attachment_names_and_guarded_paths_are_refused(projects_root, make_client):
    from stub_llm import tool_call
    from test_change_sets import interrupt
    d = project(projects_root)
    tries = [("missing.pdf", "docs/missing.pdf"), ("A3144.pdf", "../outside.pdf"),
             ("A3144.pdf", ".crew/history/x.pdf"), ("A3144.pdf", ".crew/attachments/x.pdf"),
             ("A3144.pdf", "AGENTS.md"), ("A3144.pdf", ".git/config")]
    lead = StubLLM(responses=[tool_call("copy_attachment", {"attachment": n, "path": p}) for n, p in tries]
                   + ["Could not copy it."])
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    pdf = upload(c, sid, "A3144.pdf", PDF).json()
    ev = events(send(c, sid, "Keep the datasheet", [pdf["id"]]))
    results = [e["content"] for e in ev if e["type"] == "TOOL_CALL_RESULT"]
    # paths outside the Project (../, .git) are blocked by the path guard before the tool runs
    assert "no Attachment named 'missing.pdf'" in results[0] and "A3144.pdf" in results[0]
    assert any(".crew/history/x.pdf' cannot be changed" in r for r in results)
    assert any(".crew/attachments/x.pdf' cannot be changed" in r for r in results)
    assert any("AGENTS.md is the user's Project Instructions" in r for r in results)
    assert all(not r.startswith("Staged") for r in results), results
    assert interrupt(ev) is None  # nothing was staged
    assert not (projects_root / "outside.pdf").exists()
    assert (d / "AGENTS.md").read_text() == "Always use metric units.\n"


def test_a_specialist_can_copy_an_attachment_sent_in_an_earlier_message(projects_root, make_client):
    from stub_llm import tool_call
    from test_change_sets import interrupt, resume
    from test_crew import crew
    d = project(projects_root)
    llms = crew(Lead=["Nice photo.",
                      tool_call("delegate_to_specialist", {"specialist": "pcb", "task": "Keep the photo"}), "Done."],
                PCB=[tool_call("copy_attachment", {"attachment": "board.png", "path": "notes.txt"}), "Copied."],
                QA=["QA: pass"])
    c = make_client(llms=llms)
    sid = start(c)
    png = upload(c, sid, "board.png", PNG).json()
    events(send(c, sid, "My board", [png["id"]]))
    ev = events(send(c, sid, "Keep that photo as notes.txt", run="r2"))
    (row,) = interrupt(ev)["metadata"]["changes"]
    assert (row["path"], row["action"], row["from_attachment"]) == ("notes.txt", "change", "board.png")
    assert row["added"] is None  # not text: no line counts
    resume(c, sid, interrupt(ev)["id"], "approved")
    assert (d / "notes.txt").read_bytes() == PNG


def test_new_content_proposed_over_a_copy_is_no_longer_from_the_attachment(projects_root, make_client):
    from stub_llm import tool_call
    from test_change_sets import interrupt
    project(projects_root)
    lead = StubLLM(responses=[tool_call("copy_attachment", {"attachment": "pins.txt", "path": "docs/pins.txt"}),
                              tool_call("propose_change", {"path": "docs/pins.txt", "content": "PB0 LED\n"}),
                              "Rewrote it."])
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    txt = upload(c, sid, "pins.txt", b"PB0 led\n").json()
    (row,) = interrupt(events(send(c, sid, "keep it", [txt["id"]])))["metadata"]["changes"]
    assert "from_attachment" not in row and row["added"] == 1


def test_a_copied_pdf_has_no_text_diff_even_when_its_bytes_are_ascii(projects_root, make_client):
    from stub_llm import tool_call
    from test_change_sets import interrupt
    project(projects_root)
    ascii_pdf = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"
    lead = StubLLM(responses=[tool_call("copy_attachment", {"attachment": "spec.pdf", "path": "docs/spec.pdf"}),
                              "Copied."])
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    pdf = upload(c, sid, "spec.pdf", ascii_pdf).json()
    (row,) = interrupt(events(send(c, sid, "keep it", [pdf["id"]])))["metadata"]["changes"]
    assert row["diff"] is None and row["added"] is None and row["from_attachment"] == "spec.pdf"


def test_the_frontend_accepts_the_same_extensions_and_limits_as_the_server():
    """frontend/src/attachments.ts checks files before they are sent; its lists must match the server's."""
    import re

    from engineering_team.attachments import EXTENSIONS, MAX_PER_MESSAGE

    ts = (Path(__file__).parents[1] / "frontend" / "src" / "attachments.ts").read_text()
    lists = {name: set(re.findall(r'"(\.[a-z_]+)"', body))
             for name, body in re.findall(r"const (TEXT|IMAGE) = \[(.*?)\];", ts, re.S)}
    assert lists["TEXT"] == {e for e, (k, _) in EXTENSIONS.items() if k == "text"}
    assert lists["IMAGE"] == {e for e, (k, _) in EXTENSIONS.items() if k == "image"}
    assert '".pdf"' in ts and {e for e, (k, _) in EXTENSIONS.items() if k == "pdf"} == {".pdf"}
    assert f"MAX_PER_MESSAGE = {MAX_PER_MESSAGE};" in ts and "MAX_BYTES = 20 * 1024 * 1024;" in ts
