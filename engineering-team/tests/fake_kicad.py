"""A fake KiCad Adapter (no KiCad, no MCP server) and a fake kicad-cli runner.
The fake tools are wrapped by the real StagedCadTool, so staging confinement is exercised."""
from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from engineering_team.cad import StagedCadTool
from engineering_team.kicad import KICAD_NOT_AVAILABLE, KiCadCli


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

    def __init__(self, present: bool = True, fail: bool = False):
        self.calls: list[list[str]] = []

        def run(cmd, **kw):
            self.calls.append(cmd)
            if not fail:
                out = Path(cmd[cmd.index("--output") + 1])
                if cmd[1] == "sch":
                    out = out / (Path(cmd[-1]).stem + ".svg")
                out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg"><!-- {cmd[1]} --></svg>')
            return type("R", (), {"returncode": 1 if fail else 0})()

        super().__init__(path="/fake/kicad-cli" if present else None, run=run)
        if not present:
            self.binary = lambda: None
