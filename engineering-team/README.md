# Engineering Team

A local web app where a Crew of AI Specialists helps with the Projects in this repository.

## Run

```sh
cp .env.example .env               # then fill in ANTHROPIC_API_KEY
(cd frontend && npm install && npm run build)
uv run engineering-team            # serves http://127.0.0.1:8765 and opens the browser
```

Frontend development: `cd frontend && npm run dev` (proxies `/api` to the running server).

## FreeCAD (mechanical parts)

The Mechanical Specialist drives FreeCAD through [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp),
started by the app over stdio with `uvx freecad-mcp` (needs `uv`). Install the add-on once:

```sh
git clone https://github.com/neka-nat/freecad-mcp.git /tmp/freecad-mcp
cp -r /tmp/freecad-mcp/addon/FreeCADMCP ~/.local/share/FreeCAD/Mod/   # FreeCAD 1.x: maybe ~/.local/share/FreeCAD/v1-x/Mod/
```

To find the right folder, run `print(App.getUserAppDataDir())` in FreeCAD's Python console and use its `Mod/`.
Restart FreeCAD (e.g. `~/AppImages/freecad.appimage`), select the **MCP Addon** workbench and click
**Start RPC Server** (it listens on `localhost:9875`). Until then the app prints and shows
"FreeCAD not connected", and the Mechanical Specialist works without CAD tools.

FreeCAD writes only into the Project's staging folder (`.crew/staging/files/`): paths outside it are
refused and Python runs with staging as its working folder. Saved `.FCStd`, STL and STEP files join
the Change Set; STL files preview in a 3D viewer. Each `.FCStd` is checked for being a Parametric
Model (a PartDesign Body, sketches with Pad/Pocket features, a `Params` spreadsheet); a failing part
is marked in the Change Set card and reported to QA.

## Test

```sh
uv run pytest
```
