import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import flash_attiny


class PortSelectionTests(unittest.TestCase):
    def select(self, devices, answer=None):
        with (mock.patch("flash_attiny.run_command", return_value=json.dumps(devices)),
              mock.patch("builtins.input", return_value=answer) as prompt,
              contextlib.redirect_stdout(io.StringIO()) as output):
            port = flash_attiny.select_port()
            return port, prompt.call_count, output.getvalue()

    def test_no_matching_device(self):
        devices = [{"port": "/dev/ttyACM0", "description": "keyboard",
                    "hwid": "USB VID:PID=29EA:0362 SER=1"}]
        with self.assertRaisesRegex(flash_attiny.FlashError, "programmer not found"):
            self.select(devices)

    def test_one_match_is_selected_without_prompt(self):
        devices = [{"port": "/dev/ttyS0", "description": "n/a", "hwid": "n/a"},
                   {"port": "/dev/ttyACM1", "description": "USB JTAG/serial debug unit",
                    "hwid": "USB VID:PID=303a:1001 SER=abc LOCATION=1-2"},
                   {"port": "/dev/ttyACM2", "description": "other",
                    "hwid": "USB VID:PID=303A:10010 SER=other"}]
        port, prompts, output = self.select(devices)
        self.assertEqual(port, "/dev/ttyACM1")
        self.assertEqual(prompts, 0)
        self.assertNotIn("/dev/ttyACM2", output)

    def test_multiple_matches_only_list_matching_devices(self):
        devices = [{"port": "/dev/ttyACM0", "description": "keyboard",
                    "hwid": "USB VID:PID=29EA:0362"},
                   {"port": "/dev/ttyACM1", "description": "ESP32 one",
                    "hwid": "USB VID:PID=303A:1001 SER=one"},
                   {"port": "/dev/ttyACM2", "description": "ESP32 two",
                    "hwid": "USB VID:PID=303A:1001 SER=two"}]
        port, prompts, output = self.select(devices, "2")
        self.assertEqual(port, "/dev/ttyACM2")
        self.assertEqual(prompts, 1)
        self.assertIn("/dev/ttyACM1", output)
        self.assertIn("/dev/ttyACM2", output)
        self.assertNotIn("/dev/ttyACM0", output)


class ReadinessTests(unittest.TestCase):
    @mock.patch("flash_attiny.run_command")
    def test_signature_is_checked(self, run):
        run.return_value = "0x1e,0x93,0xb\n"
        flash_attiny.check_ready("/dev/ttyACM1")
        run.return_value = "0x1e,0x93,0x0c\n"
        with self.assertRaisesRegex(flash_attiny.FlashError, "Unexpected"):
            flash_attiny.check_ready("/dev/ttyACM1")
        run.return_value = "not a signature"
        with self.assertRaisesRegex(flash_attiny.FlashError, "parse"):
            flash_attiny.check_ready("/dev/ttyACM1")

    @mock.patch("flash_attiny.run_command")
    def test_only_attiny_environments_are_offered(self, run):
        run.return_value = (
            '[["env:wrong", [["board", "esp32-c3-devkitm-1"]]],'
            ' ["env:wrong_mcu", [["board", "attiny85"], ["board_build.mcu", "attiny13"]]],'
            ' ["env:target", [["board", "attiny85"]]]]'
        )
        self.assertEqual(flash_attiny.select_environment(Path("/project")), "target")


class WorkflowTests(unittest.TestCase):
    def run_workflow(self, *, write_image=True, answer="", flash_failure=False,
                     readiness_failure=False):
        calls = []

        def command(args, **kwargs):
            calls.append(args)
            if args[:2] == ["pio", "run"] and write_image:
                output = Path(kwargs["env"]["PLATFORMIO_BUILD_DIR"]) / "attiny85"
                output.mkdir(parents=True)
                (output / "firmware.hex").write_text(":00000001FF\n")
            elif args[0] == "avrdude":
                self.assertEqual(kwargs["cwd"], os.fspath(Path(kwargs["cwd"])))
                self.assertTrue((Path(kwargs["cwd"]) / "firmware.hex").is_file())
                self.assertIn("flash:w:firmware.hex:i", args)
                self.assertNotIn("-V", args)
                if flash_failure:
                    raise flash_attiny.FlashError("verification failed")
            return ""

        with tempfile.TemporaryDirectory() as directory:
            with (mock.patch("flash_attiny.shutil.which", return_value="/usr/bin/tool"),
                  mock.patch("flash_attiny.select_port", return_value="/dev/ttyACM1"),
                  mock.patch("flash_attiny.check_ready") as ready,
                  mock.patch("flash_attiny.select_project", return_value=Path(directory)),
                  mock.patch("flash_attiny.select_environment", return_value="attiny85"),
                  mock.patch("flash_attiny.run_command", side_effect=command),
                  mock.patch("builtins.input", side_effect=answer if isinstance(answer, list)
                             else None, return_value=answer),
                  contextlib.redirect_stdout(io.StringIO()) as output):
                if readiness_failure:
                    ready.side_effect = [None, flash_attiny.FlashError("target disconnected")]
                try:
                    flash_attiny.main()
                except flash_attiny.FlashError as exc:
                    error = str(exc)
                else:
                    error = None
                return calls, ready.call_count, output.getvalue(), error

    def test_build_rechecks_then_flashes_with_verification(self):
        calls, ready, output, error = self.run_workflow()
        self.assertIsNone(error)
        self.assertEqual(ready, 2)
        self.assertEqual([call[0] for call in calls], ["pio", "avrdude"])
        self.assertIn("wrote and verified", output)

    def test_yes_answers_and_invalid_input(self):
        for answer in ("y", "YES", ["invalid", "y"]):
            with self.subTest(answer=answer):
                calls, _, _, error = self.run_workflow(answer=answer)
                self.assertIsNone(error)
                self.assertEqual([call[0] for call in calls], ["pio", "avrdude"])

    def test_missing_image_or_cancel_never_flashes(self):
        for kwargs in ({"write_image": False}, {"answer": "no"}, {"answer": "N"},
                       {"answer": ["invalid", "n"]}, {"readiness_failure": True}):
            with self.subTest(kwargs=kwargs):
                calls, _, output, error = self.run_workflow(**kwargs)
                self.assertIsNotNone(error)
                self.assertEqual([call[0] for call in calls], ["pio"])
                self.assertNotIn("Success", output)

    def test_verification_failure_never_reports_success(self):
        _, _, output, error = self.run_workflow(flash_failure=True)
        self.assertEqual(error, "verification failed")
        self.assertNotIn("Success", output)


class DependencyTests(unittest.TestCase):
    def test_missing_tools_are_listed_with_install_hints(self):
        with (mock.patch("flash_attiny.shutil.which", return_value=None),
              mock.patch("flash_attiny.EXTRA_TOOL_DIRS", [])):
            with self.assertRaises(flash_attiny.FlashError) as caught:
                flash_attiny.check_dependencies()
        message = str(caught.exception)
        self.assertIn("pio: " + flash_attiny.INSTALL_HINTS["pio"], message)
        self.assertIn("avrdude: " + flash_attiny.INSTALL_HINTS["avrdude"], message)

    def test_tool_outside_path_is_added_to_path(self):
        with tempfile.TemporaryDirectory() as directory:
            tool = Path(directory) / "pio"
            tool.write_text("#!/bin/sh\n")
            tool.chmod(0o755)
            with (mock.patch("flash_attiny.shutil.which", return_value=None),
                  mock.patch("flash_attiny.EXTRA_TOOL_DIRS", [Path(directory)]),
                  mock.patch.dict(os.environ, {"PATH": "/usr/bin"}),
                  contextlib.redirect_stdout(io.StringIO())):
                self.assertTrue(flash_attiny.find_tool("pio"))
                self.assertTrue(os.environ["PATH"].startswith(directory))

    def test_without_picker_the_path_is_typed(self):
        with (mock.patch("flash_attiny.folder_picker_command", return_value=None),
              mock.patch("builtins.input", return_value="'~/proj'"),
              contextlib.redirect_stdout(io.StringIO())):
            self.assertEqual(flash_attiny.pick_folder(), os.path.expanduser("~/proj"))


if __name__ == "__main__":
    unittest.main()
