"""PDFs and images reach the Lead natively (crewai input_files), with a pypdf/name-only fallback."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, prompt_text  # noqa: E402
from test_attachments import PNG, PDF, events, send, upload  # noqa: E402
from test_session_chat import project, start  # noqa: E402


class VisionStub(StubLLM):
    """A stub that, like Claude, takes images and PDFs natively."""

    def supports_multimodal(self) -> bool:
        return True


def vision_lead(**kw):
    return VisionStub(provider="anthropic", **kw)


def files_of(call) -> dict:
    return call["messages"][-1].get("files") or {}


def test_the_current_messages_pdfs_and_images_are_passed_to_the_lead_as_files(projects_root, make_client):
    project(projects_root)
    lead = vision_lead(default_response="Got them.")
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", PDF).json()
    png = upload(c, sid, "tray-sketch.png", PNG).json()
    ino = upload(c, sid, "main.ino", b"void setup() {}\n").json()
    events(send(c, sid, "Here they are", [pdf["id"], png["id"], ino["id"]]))
    files = files_of(lead.calls[0])
    assert set(files) == {"A3144-datasheet.pdf", "tray-sketch.png"}  # text goes in the prompt instead
    assert files["A3144-datasheet.pdf"].content_type == "application/pdf"
    assert files["tray-sketch.png"].content_type == "image/png"
    assert files["tray-sketch.png"].read() == PNG
    prompt = prompt_text(lead.calls[0])
    assert "can't see" not in prompt
    assert "void setup() {}" in prompt


def test_earlier_pdfs_and_images_are_not_attached_again_but_stay_listed_by_name(projects_root, make_client):
    project(projects_root)
    lead = vision_lead(default_response="Noted.")
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", PDF).json()
    events(send(c, sid, "The datasheet", [pdf["id"]]))
    lead.reset()
    png = upload(c, sid, "tray-sketch.png", PNG).json()
    events(send(c, sid, "And the sketch", [png["id"]], run="r2"))
    assert set(files_of(lead.calls[0])) == {"tray-sketch.png"}
    prompt = prompt_text(lead.calls[0])
    assert "A3144-datasheet.pdf (pdf" in prompt and "from an earlier message" in prompt
    lead.reset()
    events(send(c, sid, "What pin is the output?", run="r3"))
    assert files_of(lead.calls[0]) == {}
    assert "A3144-datasheet.pdf" in prompt_text(lead.calls[0])


def text_pdf(line: str) -> bytes:
    """A one-page PDF whose page shows `line` (Helvetica), so pypdf can extract it."""
    text = b"BT /F1 12 Tf 72 720 Td (" + line.encode() + b") Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(text) + text + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for n, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % off for off in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def without_file_processing(monkeypatch):
    """As if the crewai[file-processing] extra weren't installed: `import crewai_files` fails."""
    monkeypatch.setitem(sys.modules, "crewai_files", None)


def test_without_file_processing_pdfs_become_pypdf_text_and_images_get_a_note(projects_root, make_client, monkeypatch):
    without_file_processing(monkeypatch)
    project(projects_root)
    lead = vision_lead(default_response="Noted.")
    c = make_client(llms={"Lead": lead})
    sid = start(c)
    pdf = upload(c, sid, "A3144-datasheet.pdf", text_pdf("Pin 3 is the open-collector output")).json()
    png = upload(c, sid, "tray-sketch.png", PNG).json()
    assert types_of(send(c, sid, "Here they are", [pdf["id"], png["id"]]))[-1] == "RUN_FINISHED"
    assert files_of(lead.calls[0]) == {}  # nothing is passed as a file
    prompt = prompt_text(lead.calls[0])
    assert "Pin 3 is the open-collector output" in prompt
    assert "tray-sketch.png (image" in prompt and "can't see" in prompt


def test_the_file_processing_status_says_whether_the_crew_sees_pdfs_and_images(make_client, monkeypatch):
    c = make_client(StubLLM())
    assert c.get("/api/attachments/status").json()["available"] is True
    without_file_processing(monkeypatch)
    status = c.get("/api/attachments/status").json()
    assert status["available"] is False and status["message"]


def types_of(r):
    return [e["type"] for e in events(r)]
