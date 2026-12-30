"""Console entry point: `uv run engineering-team`."""
from __future__ import annotations

import threading
import webbrowser

import uvicorn

from .app import create_app
from .cad import FreeCADAdapter
from .kicad import KiCadAdapter
from .config import load_settings
from .frontend_build import build_frontend


def main() -> None:
    settings = load_settings()
    print(build_frontend(settings.app_dir))  # the served UI always matches the code
    print(FreeCADAdapter().status()["message"])  # startup check; the UI shows a banner too
    print(KiCadAdapter().status()["message"])
    url = f"http://{settings.host}:{settings.port}/"
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
