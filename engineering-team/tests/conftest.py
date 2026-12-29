import os

os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

for _k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
    os.environ.pop(_k, None)
from fastapi.testclient import TestClient

from engineering_team.app import create_app
from engineering_team.config import Settings
from fake_cad import FakeCad
from fake_kicad import FakeFirmware, FakeKiCad, FakeKiCadCli


@pytest.fixture
def projects_root(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    return root


@pytest.fixture
def make_client(projects_root):
    def _make(llm=None, memory_llm=None, llms=None, cad=None, kicad=None, kicad_cli=None, firmware=None):
        """`llm` plays every agent not in `llms` (role -> LLM, e.g. {"Lead": ..., "QA": ...});
        `memory_llm` the Memory summariser (default: no change)."""
        from stub_llm import StubLLM
        app_dir = projects_root / "engineering-team"
        app_dir.mkdir(exist_ok=True)
        memory_llm = memory_llm or StubLLM(default_response="NO_CHANGE")
        llms = llms or {}
        factory = None
        if llm is not None or llms:
            fallback = llm or StubLLM()
            factory = lambda role: memory_llm if role == "Memory" else llms.get(role, fallback)
        return TestClient(create_app(Settings(projects_root=projects_root, app_dir=app_dir), llm_factory=factory,
                                     cad=cad or FakeCad(available=False),
                                     kicad=kicad or FakeKiCad(available=False),
                                     kicad_cli=kicad_cli or FakeKiCadCli(present=False),
                                     firmware=firmware or FakeFirmware(pio=False, arduino=False)))
    return _make
