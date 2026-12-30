"""Rebuild the frontend on startup, so the served UI always matches the code.

Like the FreeCAD and KiCad checks, a problem is reported and the app keeps running: without npm, or
when the build fails, the previous `frontend/dist` keeps being served."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

SKIP_ENV = "ENGINEERING_TEAM_SKIP_FRONTEND_BUILD"


def _tail(text: str, lines: int = 15) -> str:
    return "\n".join(text.strip().splitlines()[-lines:])


def build_frontend(app_dir: Path) -> str:
    """Run `npm install` (only when `node_modules` is missing) and `npm run build` in
    `<app_dir>/frontend`; return a one-paragraph status message for the console."""
    if os.environ.get(SKIP_ENV):
        return f"Frontend build skipped ({SKIP_ENV} is set); serving the existing build."
    frontend = app_dir / "frontend"
    npm = shutil.which("npm")
    if npm is None:
        return "Frontend not rebuilt: npm not found on PATH; serving the previous build, if any."
    steps = ([[npm, "install"]] if not (frontend / "node_modules").is_dir() else []) + [[npm, "run", "build"]]
    for cmd in steps:
        r = subprocess.run(cmd, cwd=frontend, capture_output=True, text=True)
        if r.returncode != 0:
            return (f"Frontend build failed (`{' '.join(cmd[1:])}`); serving the previous build, if any.\n"
                    + _tail(r.stdout + "\n" + r.stderr))
    return "Frontend built."
