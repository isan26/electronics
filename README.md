# Electronics

**Engineering Team** is a local AI assistant for designing electronics projects and updating them.
You chat in a web UI with a Lead, who delegates to a Crew of Specialists: Electronics, Firmware,
Research, Mechanical (FreeCAD), PCB (KiCad) and QA. They create new Projects in this repository or
update existing ones. The Specialists cannot write files directly. Each change comes to you as a
Change Set, with diffs, 3D/PCB previews and verification results, and nothing is written until you
approve it.

The app is in [engineering-team/](engineering-team/). The Projects it works on are the other folders
in this repository and are listed [below](#projects).

## Run the assistant

### Prerequisites

- [uv](https://docs.astral.sh/uv/)
- Node.js 18+ and npm
- An Anthropic API key
- Optional:
  - FreeCAD with the [freecad-mcp](https://github.com/neka-nat/freecad-mcp) add-on, for 3D-printable parts
  - KiCad 9, for schematics and PCBs
  - PlatformIO or `arduino-cli`, for firmware compile checks

The external tools are optional. When one is missing, the app reports it and runs without it.

### First-time setup

```sh
cd engineering-team
cp .env.example .env                       # then set ANTHROPIC_API_KEY in .env
(cd frontend && npm install && npm run build)
```

### Start

```sh
cd engineering-team
uv run engineering-team
```

This serves the UI at <http://127.0.0.1:8765> and opens the browser. Stop it with `Ctrl+C`. To
start it without opening a browser:

```sh
uv run uvicorn --factory engineering_team.app:create_app --port 8765
```

In the UI, pick a Project card or **Create new project**, then chat. When the Crew proposes a Change
Set, review it and click approve or reject. If you reject it, give a reason and the Crew uses it on
its next try.

### FreeCAD (optional)

Install the add-on once:

```sh
git clone https://github.com/neka-nat/freecad-mcp.git /tmp/freecad-mcp
cp -r /tmp/freecad-mcp/addon/FreeCADMCP ~/.local/share/FreeCAD/Mod/
```

The `Mod/` folder can differ between FreeCAD versions. To find it, run
`print(App.getUserAppDataDir())` in FreeCAD's Python console and use the `Mod/` folder inside it.

Each time you use the assistant, open FreeCAD, select the **MCP Addon** workbench and click
**Start RPC Server**. The Mechanical Specialist then builds parts as Parametric Models: sketches,
Pads and Pockets driven by a `Params` spreadsheet, so you can edit them later. It also exports
STL and STEP files for printing.

### KiCad (optional)

Install KiCad 9, then build the KiCad MCP server once:

```sh
cd engineering-team
scripts/setup-kicad-mcp.sh
```

### Tests

```sh
cd engineering-team
uv run pytest                              # offline, no API key needed
```

For model overrides, the per-Project `.crew/` folder (Sessions, History, Memory) and the
verification gate, see [engineering-team/README.md](engineering-team/README.md).

## Projects

| Project | Description |
| --- | --- |
| [ATtiny85 USB ISP Programmer](#attiny85-usb-isp-programmer) | ESP32-C3-based programmer for ATtiny85 DIP-8 chips |
| [Fume Extractor (Drift X)](#fume-extractor-drift-x) | 3D-printed, tilting bench fan for moving soldering fumes |
| [Domino Stand](#domino-stand) | 3D-printable stand that holds up to 10 domino tiles (25 x 50 x 10 mm each) |
| [Toy Synth](#toy-synth) | USB-powered toy synthesizer for a kid, with knobs, buttons, LEDs and a multicolor 3D-printed case, based on an ESP32-C3 Super Mini. |

## [ATtiny85 USB ISP Programmer](attiny-esp32-programmer/)

An ESP32-C3-based programmer for ATtiny85 DIP-8 chips.

![Finished device](<attiny-esp32-programmer/Finished Device.jpg>)

## [Fume Extractor (Drift X)](<fume extractor/Drift10/>)

A 3D-printed bench fan for moving soldering fumes away from your work. The
housing tilts on a stand and has front and rear grilles, a front speed-control
dial, a status LED, and USB-C power at the rear. A drawer in the base holds
small parts. It is designed in FreeCAD, and the print-ready parts are sliced
for a Bambu Lab P1S. See the [build guide](<fume extractor/Drift10/Guide.md>)
for print settings, assembly, and safety notes.

![Drift X fume extractor](<fume extractor/Drift10/Preview.png>)

## [Domino Stand](domino-stand/)

3D-printable stand that holds up to 10 domino tiles (25 x 50 x 10 mm each)

## [Toy Synth](toy-synth/)

USB-powered toy synthesizer for a kid, with knobs, buttons, LEDs and a multicolor 3D-printed case, based on an ESP32-C3 Super Mini.
