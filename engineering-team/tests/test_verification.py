"""QA verification gate through the Web API: fake kicad-cli and compiler runners."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from fake_kicad import FakeFirmware, FakeKiCad, FakeKiCadCli  # noqa: E402
from stub_llm import prompt_text, tool_call  # noqa: E402
from test_change_sets import interrupt, resume  # noqa: E402
from test_crew import crew  # noqa: E402
from test_kicad import pcb_run  # noqa: E402
from test_session_chat import project, send, start  # noqa: E402

from engineering_team.verify import CommandRefused, guard_command  # noqa: E402


def checks(v):
    return {c["name"]: c for c in v["checks"]}


def board(c):
    sid = start(c)
    return sid, interrupt(send(c, sid, "make a board"))


def test_erc_drc_pass_exports_gerbers_into_staging(projects_root, make_client):
    d = project(projects_root)
    (d / "pcb").mkdir()
    (d / "pcb" / "old.kicad_sch").write_text("(kicad_sch)\n")  # unchanged: not checked
    cli = FakeKiCadCli()
    llms = pcb_run({"path": "pcb", "name": "blinky"})
    c = make_client(llms=llms, kicad=FakeKiCad(True), kicad_cli=cli)
    sid, intr = board(c)
    v = intr["metadata"]["verification"]
    assert v["ok"] is True
    cs = checks(v)
    assert set(cs) == {"ERC pcb/blinky.kicad_sch", "DRC pcb/blinky.kicad_pcb", "Gerbers pcb/blinky.kicad_pcb"}
    assert all(x["status"] == "pass" for x in cs.values())
    ran = [x[-1] for x in cli.calls if x[2] in ("erc", "drc")]
    assert all("old.kicad_sch" not in r for r in ran)
    assert all(str(d) not in r for r in ran)  # checked in a merged temp copy, not the Project
    gerbers = cs["Gerbers pcb/blinky.kicad_pcb"]["files"]
    staging = d / ".crew" / "staging"
    assert gerbers and all((staging / g).is_file() for g in gerbers)
    assert "Verification: PASS" in prompt_text(llms["QA"].calls[0])
    assert c.get(f"/api/sessions/{sid}").json()["pending_approval"]["verification"]["ok"] is True
    assert all(not p.endswith(".gbr") for p in (x["path"] for x in intr["metadata"]["changes"]))


def test_erc_drc_errors_fail_but_can_still_approve(projects_root, make_client):
    d = project(projects_root)
    cli = FakeKiCadCli(erc_errors=["Pin not connected"], drc_errors=["Clearance violation"])
    c = make_client(llms=pcb_run({"path": "pcb", "name": "blinky"}), kicad=FakeKiCad(True), kicad_cli=cli)
    sid, intr = board(c)
    v = intr["metadata"]["verification"]
    assert v["ok"] is False
    cs = checks(v)
    assert cs["ERC pcb/blinky.kicad_sch"]["messages"] == ["Pin not connected"]
    assert cs["DRC pcb/blinky.kicad_pcb"]["status"] == "fail"
    resume(c, sid, intr["id"], "approved")
    assert (d / "pcb" / "blinky.kicad_pcb").is_file()


def test_missing_kicad_cli_is_not_checked(projects_root, make_client):
    project(projects_root)
    c = make_client(llms=pcb_run({"path": "pcb", "name": "blinky"}), kicad=FakeKiCad(True),
                    kicad_cli=FakeKiCadCli(present=False))
    v = board(c)[1]["metadata"]["verification"]
    assert v["ok"] is True and v["checks"]
    assert all(x["status"] == "not_checked" and "tool missing" in x["messages"][0] for x in v["checks"])


def fw_project(root):
    d = project(root)
    (d / "firmware" / "src").mkdir(parents=True)
    (d / "firmware" / "platformio.ini").write_text("[env:x]\nplatform = espressif32\n")
    (d / "sketch").mkdir()
    (d / "sketch" / "sketch.ino").write_text("void setup(){}\nvoid loop(){}\n")
    return d


def fw_run(path):
    return crew(Lead=[tool_call("delegate_to_specialist", {"specialist": "Firmware", "task": "blink"}), "Done."],
                Firmware=[tool_call("propose_change", {"path": path, "content": "int main(){}\n"}), "Changed."],
                QA=["QA: pass"])


@pytest.mark.parametrize("path,tool", [("firmware/src/main.cpp", "PlatformIO"), ("sketch/sketch.ino", "arduino-cli")])
def test_firmware_toolchain_detected_and_compiled(projects_root, make_client, path, tool):
    d = fw_project(projects_root)
    fw = FakeFirmware()
    c = make_client(llms=fw_run(path), firmware=fw)
    v = interrupt(send(c, start(c), "blink"))["metadata"]["verification"]
    (check,) = v["checks"]
    assert tool in check["name"] and check["status"] == "pass" and v["ok"]
    (cmd,) = fw.calls
    assert cmd[1] in ("run", "compile") and str(d) not in " ".join(cmd)
    assert not any(a in ("upload", "-t", "--target", "monitor") for a in cmd)


def test_failed_compile_fails_and_missing_compiler_not_checked(projects_root, make_client):
    fw_project(projects_root)
    c = make_client(llms=fw_run("firmware/src/main.cpp"), firmware=FakeFirmware(fail=True))
    v = interrupt(send(c, start(c), "blink"))["metadata"]["verification"]
    assert v["ok"] is False and "error" in v["checks"][0]["messages"][0]
    c = make_client(llms=fw_run("firmware/src/main.cpp"), firmware=FakeFirmware(pio=False))
    v = interrupt(send(c, start(c), "blink"))["metadata"]["verification"]
    assert v["ok"] and v["checks"][0]["status"] == "not_checked"
    assert "tool missing" in v["checks"][0]["messages"][0]


def test_plain_changes_have_no_checks(projects_root, make_client):
    project(projects_root)
    c = make_client(llms=fw_run("notes.txt"), firmware=FakeFirmware())
    assert interrupt(send(c, start(c), "x"))["metadata"]["verification"] == {"ok": True, "checks": []}


@pytest.mark.parametrize("cmd", [["pio", "run", "-t", "upload"], ["pio", "run", "--target=upload"],
                                 ["arduino-cli", "upload", "-p", "/dev/ttyUSB0"], ["pio", "device", "monitor"]])
def test_upload_and_flash_commands_refused(cmd):
    with pytest.raises(CommandRefused):
        guard_command(cmd)
