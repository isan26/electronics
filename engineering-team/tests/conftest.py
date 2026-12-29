import os

os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import pytest

for _k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
    os.environ.pop(_k, None)
from fastapi.testclient import TestClient

from engineering_team.app import create_app
from engineering_team.config import Settings


@pytest.fixture
def projects_root(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    return root


@pytest.fixture
def make_client(projects_root):
    def _make(llm=None):
        app_dir = projects_root / "engineering-team"
        app_dir.mkdir(exist_ok=True)
        factory = (lambda role: llm) if llm is not None else None
        return TestClient(create_app(Settings(projects_root=projects_root, app_dir=app_dir), llm_factory=factory))
    return _make
