"""CAD Adapter: FreeCAD through the `neka-nat/freecad-mcp` server, confined to staging.

The MCP server runs over stdio (`uvx freecad-mcp`) and talks XML-RPC to the
FreeCAD add-on (port 9875, fixed by the add-on). Every MCP tool is wrapped:
string arguments that name a path outside the Project's staging files are
refused, and Python code runs with its working folder set to staging, so
relative output paths land there and join the Change Set.

`check_parametric` inspects a saved `.FCStd` (a zip with Document.xml) offline.
"""
from __future__ import annotations

import ast
import os
import re
import socket
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Protocol
from xml.etree import ElementTree

from crewai.tools import BaseTool
from pydantic import BaseModel, PrivateAttr, create_model

RPC_PORT = 9875  # the add-on's XML-RPC port; freecad-mcp does not let it be changed
NOT_CONNECTED = "FreeCAD not connected"
CODE_TOOLS = {"execute_code", "execute_code_async", "execute_code_headless"}
_PATHLIKE = re.compile(r"^(/|~|\.\.?/|[A-Za-z]:[\\/])|\.(fcstd|stl|step|stp|brep|iges|igs|obj|dxf|svg|py|kicad_sch|kicad_pcb|kicad_pro|kicad_sym|kicad_mod|kicad_dru|net|gbr|drl|pdf|csv|dsn|ses|zip)$", re.I)


class CadAdapter(Protocol):
    def status(self) -> dict:
        """{"available": bool, "message": str}"""

    def tools(self, out_dir: Path) -> Any:
        """Context manager yielding the CAD tools, with output confined to `out_dir`."""


class FreeCADAdapter:
    def __init__(self, host: str | None = None, connect_timeout: int = 60):
        self.host = host or os.environ.get("FREECAD_RPC_HOST") or "127.0.0.1"
        self.connect_timeout = connect_timeout

    def status(self) -> dict:
        try:
            with socket.create_connection((self.host, RPC_PORT), timeout=1):
                pass
        except OSError:
            return {"available": False, "message": f"{NOT_CONNECTED}: start FreeCAD and click "
                    f"'Start RPC Server' in the MCP Addon workbench ({self.host}:{RPC_PORT})."}
        return {"available": True, "message": f"FreeCAD connected ({self.host}:{RPC_PORT})."}

    @contextmanager
    def tools(self, out_dir: Path) -> Iterator[list[BaseTool]]:
        from crewai_tools import MCPServerAdapter
        from mcp import StdioServerParameters
        params = StdioServerParameters(command="uvx", args=["freecad-mcp", "--host", self.host],
                                       env={**os.environ})
        with MCPServerAdapter(params, connect_timeout=self.connect_timeout) as tools:
            yield [StagedCadTool(t, out_dir) for t in tools]


# -- path confinement -----------------------------------------------------------

class OutsideStaging(ValueError):
    pass


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _strings(v)


def _code_strings(code: str) -> Iterator[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.value


def check_paths(out_dir: Path, values: Any, code: str | None = None) -> None:
    """Raise OutsideStaging if any path-like string leaves `out_dir`."""
    out_dir = Path(out_dir).resolve()
    found = list(_strings(values)) + (list(_code_strings(code)) if code else [])
    for s in found:
        s = s.strip()
        if not s or "\n" in s or len(s) > 500 or not _PATHLIKE.search(s):
            continue
        p = Path(os.path.expanduser(s))
        target = (p if p.is_absolute() else out_dir / p).resolve()
        if target != out_dir and out_dir not in target.parents:
            raise OutsideStaging(f"{s!r} is outside the staging folder {out_dir}")


def confine_code(out_dir: Path, code: str) -> str:
    check_paths(out_dir, None, code)
    return f"import os as _os\n_os.makedirs({str(out_dir)!r}, exist_ok=True)\n_os.chdir({str(out_dir)!r})\n{code}"


class StagedCadTool(BaseTool):
    """Wraps one MCP tool so its file output stays in staging."""
    _inner: BaseTool = PrivateAttr()
    _out: Path = PrivateAttr()

    def __init__(self, inner: BaseTool, out_dir: Path, **kw: Any):
        schema = getattr(inner, "args_schema", None) or create_model(f"{inner.name}_args")
        super().__init__(name=inner.name, description=inner.description, args_schema=schema, **kw)
        self._inner = inner
        self._out = Path(out_dir)

    def _run(self, **kwargs: Any) -> Any:
        try:
            if self.name in CODE_TOOLS and isinstance(kwargs.get("code"), str):
                kwargs = {**kwargs, "code": confine_code(self._out, kwargs["code"])}
                check_paths(self._out, {k: v for k, v in kwargs.items() if k != "code"})
            else:
                check_paths(self._out, kwargs)
        except OutsideStaging as e:
            return f"Refused: {e}. Write CAD files only under {self._out}."
        self._out.mkdir(parents=True, exist_ok=True)
        return self._inner.run(**kwargs)


# -- Parametric Model check -------------------------------------------------------

FEATURES = {"PartDesign::Pad", "PartDesign::Pocket", "PartDesign::Revolution", "PartDesign::Groove",
            "PartDesign::AdditiveLoft", "PartDesign::SubtractiveLoft", "PartDesign::AdditivePipe",
            "PartDesign::SubtractivePipe", "PartDesign::Hole", "PartDesign::Fillet", "PartDesign::Chamfer"}


def check_parametric(path: Path) -> dict:
    """{"ok": bool, "problems": [...]}: a Parametric Model has a PartDesign Body with
    sketch-based features and a spreadsheet named or labelled `Params`."""
    try:
        with zipfile.ZipFile(path) as z:
            root = ElementTree.fromstring(z.read("Document.xml"))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, OSError) as e:
        return {"ok": False, "problems": [f"not a readable FreeCAD document ({type(e).__name__})"]}
    types: dict[str, str] = {o.get("name", ""): o.get("type", "") for o in root.iter("Object") if o.get("type")}
    labels: dict[str, str] = {}
    for od in root.iter("Object"):
        if od.get("type"):
            continue
        for prop in od.iter("Property"):
            if prop.get("name") == "Label":
                s = prop.find("String")
                if s is not None:
                    labels[od.get("name", "")] = s.get("value", "")
    problems = []
    if not any(t == "PartDesign::Body" for t in types.values()):
        problems.append("no PartDesign Body")
    if not any(t in FEATURES for t in types.values()) or not any(t == "Sketcher::SketchObject" for t in types.values()):
        problems.append("no feature history (sketches with Pad/Pocket features)")
    if not any(t == "Spreadsheet::Sheet" and "Params" in (n, labels.get(n)) for n, t in types.items()):
        problems.append("no 'Params' spreadsheet")
    return {"ok": not problems, "problems": problems}
