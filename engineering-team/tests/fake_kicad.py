"""A fake KiCad Adapter (no KiCad, no MCP server) and a fake kicad-cli runner.
The fake tools are wrapped by the real StagedCadTool, so staging confinement is exercised."""
from __future__ import annotations

import json
import os
from contextlib import contextmanager
from pathlib import Path

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from engineering_team.cad import StagedCadTool
from engineering_team.kicad import KICAD_NOT_AVAILABLE, KiCadCli
from engineering_team.verify import Firmware


class _ProjectArgs(BaseModel):
    path: str = Field(..., description="Folder for the project")
    name: str = Field(..., description="Project name")


class FakeCreateProject(BaseTool):
    """Writes the files `create_project` would, relative to the server's working folder."""
    name: str = "create_project"
    description: str = "Create a new KiCAD project (.kicad_pro, .kicad_pcb, .kicad_sch)."
    args_schema: type[BaseModel] = _ProjectArgs
    cwd: str = ""
    log: list = Field(default_factory=list)

    def _run(self, path: str, name: str) -> str:
        self.log.append((path, name))
        d = Path(self.cwd) / path
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{name}.kicad_pro").write_text("{}\n")
        (d / f"{name}.kicad_sch").write_text("(kicad_sch (version 20250114) (generator eeschema))\n")
        (d / f"{name}.kicad_pcb").write_text("(kicad_pcb (version 20241229) (generator pcbnew))\n")
        return f"created {name}"


class FakeKiCad:
    def __init__(self, available: bool = True):
        self.available = available
        self.inner = FakeCreateProject()
        self.opened = 0

    def status(self) -> dict:
        return ({"available": True, "message": "KiCad available (fake)."} if self.available
                else {"available": False, "message": f"{KICAD_NOT_AVAILABLE}: KiCad 9 is not installed (fake)."})

    @contextmanager
    def tools(self, out_dir: Path):
        self.opened += 1
        self.inner.cwd = str(out_dir)  # the real adapter starts the server in staging
        yield [StagedCadTool(self.inner, out_dir)]


class FakeKiCadCli(KiCadCli):
    """The real KiCadCli with a fake subprocess runner that writes an SVG."""

    def __init__(self, present: bool = True, fail: bool = False, erc_errors=(), drc_errors=()):
        """`erc_errors` / `drc_errors`: violation descriptions the fake ERC / DRC reports."""
        self.calls: list[list[str]] = []

        def run(cmd, **kw):
            self.calls.append(cmd)
            if cmd[2] in ("erc", "drc"):
                errs = erc_errors if cmd[2] == "erc" else drc_errors
                report = {"violations": [{"description": e, "severity": "error"} for e in errs]}
                if cmd[2] == "erc":
                    report = {"sheets": [report]}
                Path(cmd[cmd.index("--output") + 1]).write_text(json.dumps(report))
                return type("R", (), {"returncode": 5 if errs else 0, "stderr": ""})()
            if cmd[2:4] == ["export", "gerbers"]:
                out = Path(cmd[cmd.index("--output") + 1])
                for layer in ("F_Cu", "B_Cu", "Edge_Cuts"):
                    (out / f"{Path(cmd[-1]).stem}-{layer}.gbr").write_text("G04 fake*\n")
                return type("R", (), {"returncode": 0, "stderr": ""})()
            if not fail:
                out = Path(cmd[cmd.index("--output") + 1])
                if cmd[1] == "sch":
                    out = out / (Path(cmd[-1]).stem + ".svg")
                out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg"><!-- {cmd[1]} --></svg>')
            return type("R", (), {"returncode": 1 if fail else 0})()

        super().__init__(path="/fake/kicad-cli" if present else None, run=run)
        if not present:
            self.binary = lambda: None


class FakeFirmware(Firmware):
    """The real Firmware toolchains with a fake compiler runner; never runs PlatformIO."""

    def __init__(self, pio: bool = True, arduino: bool = True, fail: bool = False):
        self.calls: list[list[str]] = []

        def run(cmd, **kw):
            self.calls.append(cmd)
            if fail:
                return type("R", (), {"returncode": 1, "stdout": "src/main.cpp:3:1: error: 'x' was not declared\n",
                                      "stderr": ""})()
            return type("R", (), {"returncode": 0, "stdout": "SUCCESS", "stderr": ""})()

        super().__init__(pio="/fake/pio" if pio else None, arduino_cli="/fake/arduino-cli" if arduino else None,
                         run=run, lookup=False)
