"""Configuration read from environment / .env (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parents[2]  # engineering-team/


@dataclass(frozen=True)
class Settings:
    projects_root: Path
    app_dir: Path
    host: str = "127.0.0.1"
    port: int = 8765


def load_settings() -> Settings:
    load_dotenv(APP_DIR / ".env", override=False)
    root = os.environ.get("ENGINEERING_TEAM_PROJECTS_ROOT") or str(APP_DIR.parent)
    return Settings(projects_root=Path(root).resolve(), app_dir=APP_DIR)
