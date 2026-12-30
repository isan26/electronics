# Engineering Team

A local web app where a Crew of AI Specialists helps with the Projects in this repository.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (runs the app and `uvx freecad-mcp`)
- Node.js 18+ and npm (frontend build and the KiCad MCP server)
- git
- KiCad 9 with `kicad-cli` and its Python module `pcbnew` (PCB Specialist, previews, ERC/DRC)
- FreeCAD (e.g. the AppImage) with the [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp) add-on (Mechanical Specialist)
- Optional: PlatformIO (`pio`) or `arduino-cli` for the firmware compile check
- An Anthropic API key

Every external tool is optional at startup: a missing one is reported, and the app keeps running without it.

## Setup and run

```sh
cd engineering-team
cp .env.example .env               # then fill in ANTHROPIC_API_KEY (see .env.example for the optional settings)
scripts/setup-kicad-mcp.sh         # once, after installing KiCad 9 (see below)
uv run engineering-team            # builds the frontend, serves http://127.0.0.1:8765, opens the browser
```

At startup it rebuilds the frontend (`npm install` first if `frontend/node_modules` is missing, then
`npm run build`), so a reload after restarting always shows the current UI. If npm is missing or the
build fails, it prints why and serves the previous build. Set `ENGINEERING_TEAM_SKIP_FRONTEND_BUILD=1`
to skip it. It also prints whether FreeCAD and KiCad are available. To serve without opening a browser (and without rebuilding the frontend):
`uv run uvicorn --factory engineering_team.app:create_app --port 8765`.
Frontend development: `cd frontend && npm run dev` (proxies `/api` to the running server).

## How it works

Pick a Project (any folder next to `engineering-team/`, titled from the root README index), or
**Create new project**, and chat with the Lead in a Session. The Crew panel beside the chat shows
who is working on the current reply and, for each Assignment, the task the Lead handed over, the
Specialist's tool calls and its answer. The Lead delegates to Specialists:

| Specialist | Does |
| --- | --- |
| Electronics | circuits, component choice, BOMs, KiCad schematics |
| Firmware | PlatformIO / Arduino firmware |
| Research | web search, datasheets, prices (cites URLs) |
| Mechanical | enclosures and printable parts in FreeCAD, as Parametric Models |
| PCB | schematics and board layouts in KiCad 9 |
| QA | reviews every Change Set and replies `QA: pass` / `QA: fail` |

Models default to Opus (Lead, Electronics, Firmware, PCB) and Sonnet (Research, Mechanical, QA);
override them with `ENGINEERING_TEAM_MODEL_<ROLE>` in `.env`.

**Agents never write to a Project** ([ADR 0001](docs/adr/0001-agents-propose-changes-never-write.md)).
They propose a Change Set, staged in `<Project>/.crew/staging/`. After the verification gate and QA,
the UI shows the Change Set card (diffs, STL/KiCad previews, verification); you approve or reject it.
Only approval applies it to the Project. A new Project's first Change Set is its scaffold, including
its row in the root README.

**Workshop Profile** — `engineering-team/workshop.md` holds facts about your workshop that hold in
every Project that are not things you own (preferences such as units or through-hole parts). The things
you own (components, boards, modules, tools, printers with their bed sizes, filament) are in the
**Inventory**, `engineering-team/inventory.csv`, one Item per row with the columns `name,value,notes`
(quantity, package, location and specs go into `notes` as free text). Both files are git-ignored; on
first start the app copies the tracked templates `workshop.example.md` and `inventory.example.csv` to
them (never overwriting). Their contents are given to the Lead and every Specialist, read fresh each run,
so edits in your own editor are picked up. The Crew may change them only through a Change Set you
approve (shown as `@engineering-team/workshop.md` and `@engineering-team/inventory.csv`); they are the
only Engineering Team files a Change Set may touch, neither can be deleted, and a proposed Inventory
whose header isn't `name,value,notes` or with a row without a name is refused. After
each reply, the same pass that proposes Memory updates also proposes Workshop Profile updates: workshop
facts (answers to the Crew's Questions about your equipment, or things you mention in passing such as
"I just got a P1S") go to the profile, not Memory, and a contradicting fact replaces the old line. If
nothing else was staged, the profile update comes as a Change Set of its own. The Lead checks the
profile first before asking you anything. The **Workshop Profile** button (wrench icon) in the top bar
shows it read-only.

**The Storekeeper** — an agent outside the Crew that keeps the Inventory. You talk to it directly in a
**Workshop Session**, which belongs to no Project (`POST /api/workshop/sessions`; past ones are listed by
`GET /api/workshop/sessions`). Show it photos of the things you own or type their markings: it identifies each
one, says how sure it is, looks markings up on the web, and asks a Question only when what something is
is in doubt. It records whatever you mention (quantity, package, location) in `notes`, merges matching Items,
removes Items you have run out of, records stated preferences in `workshop.md`, and answers questions
about your Inventory. Its only tools are web search, page fetch, `propose_change` for the two Workshop
Profile files and `raise_question`: it has no access to your Projects and no CAD or PCB tools. Every edit
is a Change Set you approve. Workshop Sessions have no Memory pass and no QA run; their records,
Attachments and staging live in the git-ignored `engineering-team/.workshop/`. The Storekeeper runs on
Opus by default; override it with `ENGINEERING_TEAM_MODEL_STOREKEEPER`.

**Attachments** — attach files to a message with the paperclip, by dragging them onto the chat or by
pasting an image into the message box:
text and code (`.md`, `.txt`, `.csv`, `.ino`, `.c`, `.h`, `.cpp`, `.py`, `.json`, `.yaml`, KiCad and
netlist text), PDFs and images (PNG, JPEG, WebP, GIF), up to 20 MB each and 10 per message. The
Lead's prompt lists every Attachment sent in the Session, by name, and includes text ones as fenced
text (capped, with a truncation note). The PDFs and images of the message being answered are given
to Claude natively (CrewAI's `input_files`, from the `crewai[file-processing]` extra), so it reads
datasheet tables and sees photos and sketches; earlier ones stay listed by name but aren't attached
again. Image chips show a thumbnail: click it to see the image full size; PDFs open in a new tab.

In a new-Project draft (before its scaffold is approved) Attachments live in a temp folder
(`engineering-team-attach-*`). They stay across a rejected scaffold and move into the Project when one
is approved; leaving the draft, stopping the app or (after a killed app) the next start drops them.
A refresh keeps the draft (the page's address names the open Session); going back to the picker
ends it.

<a id="native-files"></a>If the file-processing extra (`crewai-files`) can't be imported, the app
falls back: PDFs are included as text extracted with pypdf (tables and drawings may be lost), images
are listed by name with a note that the Crew can't see them, and a banner says so. `uv sync`
installs the extra; `python-magic` uses the system libmagic when present.

Per Project, in `<Project>/.crew/`:

- `sessions/<id>.json` — Sessions; `sessions/active` names the active one (earlier ones are read-only)
- `history/<YYYY-MM-DD>-<slug>.md` — History, written without approval (as are Attachments, see ADR 0001)
- `memory.md` — Memory; updates are proposed in the Change Set like any other file
- `staging/` — the pending Change Set, previews and verification outputs
- `attachments/<session id>/` — the Session's Attachments; git-ignored by the repository's
  `.gitignore` (`**/.crew/attachments/`)

Terms are defined in [GLOSSARY.md](GLOSSARY.md).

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

## KiCad (schematics and PCBs)

The PCB Specialist drives KiCad 9 through [mixelpixx/KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server).
Install KiCad 9 (with its Python module `pcbnew`; on Linux set
`PYTHONPATH=/usr/lib/kicad/lib/python3/dist-packages`), then build the server, pinned to a tested
commit, into `vendor/` (git-ignored):

```sh
scripts/setup-kicad-mcp.sh          # fails clearly if Node 18+ or KiCad 9 is missing
```

The app starts it over stdio (`node vendor/KiCAD-MCP-Server/dist/index.js`) with staging as its
working folder; path arguments outside staging are refused. Until KiCad, Node and the built server are
all present, the startup check and a UI banner say "KiCad not available" and the PCB Specialist works
without KiCad tools. Staged `.kicad_sch` / `.kicad_pcb` files show SVG previews in the Change Set card,
rendered with `kicad-cli` (set `KICAD_CLI` if it is not on PATH); without kicad-cli the card says
the preview is unavailable.

## Verification gate

Before QA reviews a Change Set, the app checks it on a temp copy of the Project with the Change Set
laid over it: kicad-cli ERC/DRC on changed schematics/PCBs (plus Gerbers into
`.crew/staging/outputs/gerbers/`), and a firmware compile with PlatformIO (`platformio.ini`) or
arduino-cli (`<dir>/<dir>.ino`; set the board in `sketch.yaml`). Set `PLATFORMIO` / `ARDUINO_CLI`
if they are not on PATH. A missing tool shows as "not checked". Upload/flash/monitor commands are refused.

## Test

```sh
uv run pytest                      # offline: stub LLM, fake FreeCAD/KiCad, no API key needed
(cd frontend && npm run e2e)       # browser tests (Playwright, Chromium): builds, then runs scripts/e2e_server.py
```

The browser tests run the app on port 8793 with a scripted stub Crew in a new temporary
repository, never your Projects. First time: `cd frontend && npx playwright install chromium`.

## Demo server

To look at the UI (or screenshot it) without an API key, run the demo server. It starts the app
with the stub LLM, fake FreeCAD/KiCad (reported missing, so their banners show) and scripted
replies, on a throwaway repository:

```sh
(cd frontend && npm run build)
uv run python scripts/demo_server.py        # http://127.0.0.1:8766/; --port, --root <empty folder>
```

- **Domino Stand**: a new-Project Session whose scaffold was approved, then Mechanical waiting on
  the bed-size Question.
- **Fume Extractor**: a Session with a pending Change Set (QA pass).
- **Tile Counter**: a message with three Attachments (sketch image, PDF datasheet, `.ino` file)
  and the Lead's reply.
- **Bench Power Supply**: a plain Project for the picker; "New project" or New Session gives an
  empty Session.

Any new message gets a short scripted reply. `--no-file-processing` starts it as if the
file-processing extra were missing, so the fallback banner shows. Nothing is saved outside the demo folder (a temp
folder by default), and your own `workshop.md` is not touched. Scenes are set up in `build_demo()`
in `scripts/demo_server.py`.

## Known limitations

- Needs an Anthropic API key; nothing in the chat works without one.
- KiCad tools come from a third-party MCP server pinned to one commit; on KiCad 9 `get_board_info`
  fails (use `get_project_info`) and zone refill may crash. Which tools work reliably is still to be
  confirmed by the manual smoke test (ticket 10).
- FreeCAD must be running with the add-on's RPC server started; the app does not launch it.
- Verification runs only the tools found on PATH; missing ones show "not checked", not a failure.
- Single user, local only: no authentication; bind it to `127.0.0.1`.
