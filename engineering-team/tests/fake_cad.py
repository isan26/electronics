"""A fake CAD Adapter: no FreeCAD, no MCP. Its tools write files the way FreeCAD would,
wrapped by the real StagedCadTool so the staging confinement is exercised."""
from __future__ import annotations

import io
import os
import zipfile
from contextlib import contextmanager
from pathlib import Path

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from engineering_team.cad import NOT_CONNECTED, StagedCadTool


class _CodeArgs(BaseModel):
    code: str = Field(..., description="Python code to run in FreeCAD")


class FakeExecuteCode(BaseTool):
    """Runs the (already confined) code with plain Python; `save_fcstd` stands in for FreeCAD."""
    name: str = "execute_code"
    description: str = "Execute Python code in FreeCAD."
    args_schema: type[BaseModel] = _CodeArgs
    log: list = Field(default_factory=list)

    def _run(self, code: str) -> str:
        self.log.append(code)
        cwd = os.getcwd()
        try:
            exec(code, {"save_fcstd": save_fcstd})
        finally:
            os.chdir(cwd)
        return "ok"


def document_xml(body=True, features=True, params=True) -> str:
    objs = []
    if body:
        objs.append('<Object type="PartDesign::Body" name="Body"/>')
    if features:
        objs += ['<Object type="Sketcher::SketchObject" name="BaseSketch"/>',
                 '<Object type="PartDesign::Pad" name="BasePad"/>']
    if params:
        objs.append('<Object type="Spreadsheet::Sheet" name="Spreadsheet"/>')
    data = ('<Object name="Spreadsheet"><Properties><Property name="Label" type="App::PropertyString">'
            '<String value="Params"/></Property></Properties></Object>') if params else ""
    return (f'<?xml version="1.0"?><Document SchemaVersion="4"><Objects Count="{len(objs)}">{"".join(objs)}'
            f'</Objects><ObjectData>{data}</ObjectData></Document>')


def save_fcstd(path, **kw) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("Document.xml", document_xml(**kw))
    Path(path).write_bytes(buf.getvalue())


class FakeCad:
    def __init__(self, available: bool = True):
        self.available = available
        self.inner = FakeExecuteCode()
        self.opened = 0

    def status(self) -> dict:
        return ({"available": True, "message": "FreeCAD connected (fake)."} if self.available
                else {"available": False, "message": f"{NOT_CONNECTED} (fake)."})

    @contextmanager
    def tools(self, out_dir: Path):
        self.opened += 1
        yield [StagedCadTool(self.inner, out_dir)]
