"""CAD Adapter: KiCad 9 through `mixelpixx/KiCAD-MCP-Server`, confined to staging.

The server is a Node program built into `vendor/KiCAD-MCP-Server` by
`scripts/setup-kicad-mcp.sh` and launched over stdio (`node dist/index.js`).
It drives KiCad through its Python bindings (pcbnew), so it needs KiCad 9.
The process runs with its working folder set to staging, and every MCP tool
is wrapped by `StagedCadTool`, so path arguments outside staging are refused.

`KiCadCli` renders preview SVGs of staged `.kicad_sch` / `.kicad_pcb` files with
`kicad-cli`; when kicad-cli is missing previews are simply unavailable.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from crewai.tools import BaseTool

from .cad import StagedCadTool
from .config import APP_DIR

KICAD_NOT_AVAILABLE = "KiCad not available"
SERVER_DIR = APP_DIR / "vendor" / "KiCAD-MCP-Server"
SETUP = "scripts/setup-kicad-mcp.sh"


def find_kicad_cli() -> str | None:
    return os.environ.get("KICAD_CLI") or shutil.which("kicad-cli")


class KiCadAdapter:
    def __init__(self, server_dir: Path | None = None, connect_timeout: int = 60):
        self.server_dir = Path(server_dir or SERVER_DIR)
        self.connect_timeout = connect_timeout

    def _missing(self) -> list[str]:
        missing = []
        if not shutil.which("node"):
            missing.append("Node.js (18+) is not installed")
        if not (self.server_dir / "dist" / "index.js").is_file():
            missing.append(f"the KiCad MCP server is not built (run {SETUP})")
        if not find_kicad_cli():
            missing.append("KiCad 9 is not installed (kicad-cli not found; set KICAD_CLI if it is elsewhere)")
        return missing

    def status(self) -> dict:
        missing = self._missing()
        if missing:
            return {"available": False, "message": f"{KICAD_NOT_AVAILABLE}: " + "; ".join(missing) + "."}
        return {"available": True, "message": "KiCad and the KiCad MCP server are available."}

    @contextmanager
    def tools(self, out_dir: Path) -> Iterator[list[BaseTool]]:
        from crewai_tools import MCPServerAdapter
        from mcp import StdioServerParameters
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        params = StdioServerParameters(
            command="node", args=[str(self.server_dir / "dist" / "index.js")], cwd=str(out_dir),
            env={**os.environ, "NODE_ENV": "production", "KICAD_AUTO_LAUNCH": "false"})
        with MCPServerAdapter(params, connect_timeout=self.connect_timeout) as tools:
            yield [StagedCadTool(t, out_dir) for t in tools]


# -- previews ---------------------------------------------------------------------

PREVIEW_KINDS = {".kicad_sch": "sch", ".kicad_pcb": "pcb"}
PCB_LAYERS = "F.Cu,B.Cu,F.SilkS,B.SilkS,Edge.Cuts"


class KiCadCli:
    """Runs `kicad-cli <sch|pcb> export svg`. `run` is the subprocess seam."""

    def __init__(self, path: str | None = None, run=subprocess.run):
        self.path = path
        self.run = run

    def binary(self) -> str | None:
        return self.path or find_kicad_cli()

    def export_svg(self, src: Path, out_dir: Path) -> Path | None:
        """The SVG preview of `src`, or None when kicad-cli is missing or fails."""
        exe, kind = self.binary(), PREVIEW_KINDS.get(Path(src).suffix.lower())
        if not exe or not kind:
            return None
        out_dir.mkdir(parents=True, exist_ok=True)
        if kind == "sch":  # writes <out_dir>/<name>.svg
            cmd = [exe, "sch", "export", "svg", "--output", str(out_dir), str(src)]
            out = out_dir / (Path(src).stem + ".svg")
        else:
            out = out_dir / (Path(src).stem + ".svg")
            cmd = [exe, "pcb", "export", "svg", "--layers", PCB_LAYERS, "--page-size-mode", "2",
                   "--exclude-drawing-sheet", "--output", str(out), str(src)]
        try:
            r = self.run(cmd, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return None
        return out if r.returncode == 0 and out.is_file() else None
