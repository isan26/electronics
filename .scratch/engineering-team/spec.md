# Spec: Engineering Team

Status: ready-for-agent

Vocabulary follows `engineering-team/GLOSSARY.md`. Respects `engineering-team/docs/adr/0001-agents-propose-changes-never-write.md`.

## Problem Statement

I design small electronics devices in this repository. Each device is a **Project** folder holding schematics, PCB layouts, firmware, FreeCAD enclosures and build docs. Starting a new Project, or changing an existing one, means switching between disciplines (circuit design, firmware, PCB layout, mechanical design, research, testing) and between tools (KiCad, FreeCAD, a firmware toolchain). Context gets lost between sittings. I want a team of AI specialists that I can talk to in my browser. They should understand a Project, propose coordinated changes across every discipline, and drive KiCad and FreeCAD for me. Nothing should reach my real files until I've reviewed and approved it.

## Solution

**Engineering Team** is a local web app that lives in the repository and runs only on my computer, with no login. I open it in the browser and pick a Project from a grid of cards, or start a new one. That opens a **Session**: a chat with a **Crew**, made up of a **Lead** and six **Specialists** (electronics, firmware, research, mechanical, PCB and QA).

The Lead decides which Specialists a request needs. The Specialists can read the Project, research online, generate schematics and PCBs through KiCad, and build **Parametric Models** through FreeCAD. They never write files themselves. Every result arrives as a **Change Set**: text diffs plus previews of the CAD files, which I approve or reject as a whole.

Each Project keeps its own **Project Instructions** (`AGENTS.md`), **History** and **Memory** as markdown, so the Crew picks up where we left off.

## User Stories

### Choosing a Project

1. As the user, I want to start the app with one command, so that I can get to work quickly.
2. As the user, I want the app to open my browser automatically, so that I don't have to remember the address.
3. As the user, I want the start screen to show my Projects as cards with a title and a short description, so that I can recognise them at a glance.
4. As the user, I want the first card to always be "Create new project", so that starting something new is one click.
5. As the user, I want simple pagination when my Projects don't fit on one screen, so that the picker stays tidy as the repository grows.
6. As the user, I want each card to show when I last had a Session on that Project, so that I can see what I've been working on.
7. As the user, I want card titles and descriptions to come from the repository's README index, or else from the Project's own README, so that I don't have to maintain them twice.
8. As the user, I want the Engineering Team folder, hidden folders and `docs/` left out of the picker, so that only real Projects appear.
9. As the user, I want a Project that lives in a folder with spaces in its name (like `fume extractor`) to work normally, so that I don't have to rename my folders.

### Creating a Project

10. As the user, I want to describe a new device in plain words and have the Crew propose a Project scaffold, so that every Project starts with the same structure.
11. As the user, I want the scaffold to include a README, Project Instructions, a glossary, and hardware, firmware and docs folders, so that the Project matches my existing ones.
12. As the user, I want the scaffold to add a row to the repository's README index, so that the new Project is listed alongside the others.
13. As the user, I want the scaffold to arrive as a Change Set I can reject, so that nothing is created until I agree.

### Talking to the Crew

14. As the user, I want a chat where every message I send runs the Crew with the Session so far, so that I can refine a design over several turns.
15. As the user, I want to watch the Crew's replies stream in as they're written, so that I'm not staring at a spinner.
16. As the user, I want to see which Specialist is working and which tools it's calling, so that I understand what's happening and can spot it going wrong.
17. As the user, I want the Lead to involve only the Specialists a request needs, so that a firmware tweak doesn't trigger a mechanical redesign.
18. As the user, I want the Crew to read the Project's Project Instructions, glossary, README and Memory at the start of every Session, so that it respects my conventions and past decisions.
19. As the user, I want the Crew to read any other file in the Project when it needs to, so that it works from the real state of the files, not guesses.
20. As the user, I want the Crew to use the terms from my Project's glossary, so that its output matches the way I talk about the device.
21. As the user, I want to reopen a past Session and see what was said, so that I can review earlier reasoning.
22. As the user, I want a Session to survive restarting the app, so that I can lose nothing mid-design.

### Specialists

23. As the user, I want an electronics Specialist that designs circuits, picks components and calculates values (resistors, decoupling, current budgets), so that the hardware is sound.
24. As the user, I want a firmware Specialist that writes and edits firmware in the Project's existing toolchain, so that code changes match the hardware.
25. As the user, I want a research Specialist that can search the web and read datasheets, so that part choices and pinouts rest on real sources.
26. As the user, I want a PCB Specialist that creates and edits KiCad schematics and PCB layouts, so that I get real design files rather than just descriptions.
27. As the user, I want a mechanical Specialist that builds 3D-printable enclosures and parts in FreeCAD, so that the device has a body that fits the PCB.
28. As the user, I want a QA Specialist that checks the other Specialists' work before it reaches me, so that I review fewer broken Change Sets.

### Parametric Models

29. As the user, I want every FreeCAD part built as a Parametric Model with a history of named steps (sketches, then pads and pockets), so that I can change a dimension later instead of rebuilding the part.
30. As the user, I want the key dimensions (wall thickness, PCB size, clearances, screw positions) in a single named-parameter spreadsheet in the model, so that one edit updates every feature that depends on it.
31. As the user, I want one body per printed part, so that each part can be exported and printed on its own.
32. As the user, I want STL and STEP files exported from the Parametric Model, so that I can slice and print, or share the geometry.
33. As the user, I want QA to reject a FreeCAD part that is a single solid with no feature history, so that I never end up with a part I can't edit.

### Checking hardware and firmware

34. As the user, I want QA to run KiCad's ERC on every changed schematic, so that wiring mistakes are caught.
35. As the user, I want QA to run KiCad's DRC on every changed PCB, so that layout violations are caught.
36. As the user, I want a Change Set with ERC or DRC errors marked as failing, with the errors listed, so that I don't approve a broken design by accident.
37. As the user, I want QA to export Gerbers for a changed PCB, so that the board is ready to manufacture when I approve.
38. As the user, I want QA to compile changed firmware, so that I know it builds.
39. As the user, I want the Crew to never flash a device, so that nothing happens to hardware connected to my computer without me.

### Change Sets and approval

40. As the user, I want every proposed change gathered into one Change Set per Crew run, so that related changes across disciplines are reviewed together.
41. As the user, I want to see text changes as diffs, so that I can see exactly what changes.
42. As the user, I want to see new and changed CAD files as names with a preview (a 3D viewer for STL, an image for schematics and PCBs), so that I can review files that don't diff.
43. As the user, I want to approve or reject a Change Set as a whole, so that the Project never ends up half-changed.
44. As the user, I want to give a reason when I reject, and have the Crew continue from it, so that rejecting is the start of a revision rather than a dead end.
45. As the user, I want approved changes copied into the Project only after I approve, so that my real files are safe until then.
46. As the user, I want the staging area cleared after I approve or reject, so that old proposals don't leak into the next one.
47. As the user, I want the app to never commit to git, so that I decide what goes into my history.
48. As the user, I want to see which files in the Project are uncommitted after applying a Change Set, so that I know what to commit.

### Safety

49. As the user, I want agents unable to read or change anything outside the selected Project, so that one Session can't touch another Project or the Engineering Team itself.
50. As the user, I want the `.git` folder off-limits to agents, so that my history can't be damaged.
51. As the user, I want the app to listen only on my own machine, so that nobody else on my network can reach it, since there is no login.
52. As the user, I want only one active Session per Project, with others opening read-only, so that two Change Sets can't fight over the same files.

### History, Memory and Project Instructions

53. As the user, I want every Session recorded as a markdown file inside the Project's History, so that I can read past conversations in any editor and keep them in git.
54. As the user, I want History appended automatically without asking me, so that the record is complete.
55. As the user, I want the Crew to propose updates to the Project's Memory at the end of each run, so that lasting facts and decisions carry over.
56. As the user, I want Memory updates included in the Change Set, so that nothing gets "remembered" without my agreement.
57. As the user, I want to edit Project Instructions in `AGENTS.md` myself, so that I can steer how the Crew works on that Project.
58. As the user, I want an existing `AGENTS.md` used as-is, so that the instructions I already wrote keep working.
59. As the user, I want the Crew to propose a starter `AGENTS.md` for a Project that lacks one, so that every Project ends up with instructions.

### Setup and tools

60. As the user, I want to put my Anthropic API key in a `.env` file based on a provided example, so that I know what to configure and the key stays out of git.
61. As the user, I want to override the model used by each agent in config, so that I can trade cost against quality.
62. As the user, I want the app to check at startup whether FreeCAD and KiCad are available and say clearly what's missing, so that I'm not left debugging a silent failure.
63. As the user, I want a "FreeCAD not connected" banner until FreeCAD is running with its MCP add-on started, so that I know why mechanical work isn't happening.
64. As the user, I want a setup script that installs and builds the KiCad MCP server, so that I don't have to do it by hand.
65. As the user, I want to swap an MCP server later without changing the agents, so that I'm not locked into today's community projects.

## Implementation Decisions

### Stack and placement

- A new top-level folder, `engineering-team/`, holds a Python app managed by uv, pinned to crewai 1.15.x, plus a React and TypeScript frontend built with Vite. The Engineering Team is never treated as a Project.
- One console command starts FastAPI on `127.0.0.1` port 8765, serves the built frontend, and opens the browser. Frontend development uses the Vite dev server separately.
- No authentication. The server binds to localhost only.
- Configuration comes from `.env`. A committed `.env.example` documents the variables: `ANTHROPIC_API_KEY`, optional per-agent model overrides, FreeCAD RPC host and port, an optional `kicad-cli` path, an optional Projects root, and CrewAI tracing and telemetry turned off. The repository's `.gitignore` already ignores `.env`.

### Modules

- **Project Catalog**: discovers Projects (every top-level folder except the Engineering Team, `docs/` and hidden folders). It provides each Project's title and description (from the root README index row, falling back to the first paragraph of the Project's README) and its last Session date (from History). It also creates the root README index row for a new Project as a proposed change. Interface: list Projects, paginated, and get one Project.
- **Project Workspace**: the only code that touches a Project's files. It resolves paths and refuses anything outside the Project root, including symlink escapes, `.git/` and the Engineering Team folder. It provides read, list and search, and manages `.crew/` (`staging/`, `history/`, `memory.md`). Its interface separates reading (available to agents) from applying (application code only).
- **Change Set**: the proposed changes from one Crew run. Each entry is a text file with its full new content (or a deletion), or a binary file sitting in staging. It produces text diffs and preview artefacts (STL passed to the 3D viewer, schematic or PCB images exported with `kicad-cli`). It records QA's verdict (pass or fail, with ERC/DRC/compile messages). Applying is all-or-nothing: copy into the Project, then clear staging. Rejecting clears staging.
- **Agent Tools**: read-only tools (list, read, search the Project), `propose_change`, web search through Anthropic's server-side tool, and a page and datasheet fetcher. A before-tool-call hook enforces the Workspace path rules on every tool call, including MCP tool calls whose arguments carry paths, and redirects or refuses CAD output paths that aren't under staging.
- **CAD Adapters**: a thin wrapper per MCP server, so the Crew depends on our interface, not the vendor's.
  - FreeCAD uses `neka-nat/freecad-mcp` (stdio, run with uvx; needs the FreeCAD GUI running with the RPC add-on started). Its Python execution is allowed, for output into staging.
  - KiCad uses `mixelpixx/KiCAD-MCP-Server`, a Node server built into a vendor folder by a setup script, for KiCad 9.
  - Each adapter reports whether it's available. That drives the startup check and the UI banner.
- **Verification**: deterministic checks QA runs, without MCP: `kicad-cli sch erc`, `kicad-cli pcb drc`, Gerber export, and firmware compile with the Project's toolchain (PlatformIO or `arduino-cli`, detected from the Project). It never flashes. It also checks that FreeCAD files have a feature history and a parameter spreadsheet. ERC/DRC errors or a compile failure mark the Change Set as failing.
- **Crew**: a hierarchical CrewAI crew. The Lead is the manager. The six Specialists are electronics, firmware, research, mechanical, PCB and QA. Default models are Opus for the Lead, electronics, firmware and PCB, and Sonnet for research, mechanical and QA, each overridable from config. Mechanical's instructions require PartDesign with a parameter spreadsheet, one body per printed part, named sketch and Pad/Pocket steps, and STL and STEP exported from the model. QA always runs last on any run that produced changes.
- **Session Flow**: a conversational CrewAI Flow with persisted state, so it survives restarts. For each user message it:
  1. loads the Project context (Project Instructions, glossary, README, Memory);
  2. runs the Crew;
  3. runs a short summarising step that proposes Memory updates into the Change Set;
  4. appends the turn to History;
  5. if the Change Set is not empty, pauses with `@human_feedback` until the user approves or rejects (with an optional reason). Approval applies the Change Set. Rejection feeds the reason into the next turn.

  It enforces one active Session per Project; other Sessions open read-only.
- **Web API**: FastAPI routes for the Project Catalog (paginated list), Sessions (create, list per Project, open read-only or active, history), and an AG-UI endpoint that takes `RunAgentInput` and streams AG-UI events over SSE. Events include streamed text, tool-call start and end, which Specialist is active, and a Change Set approval as an AG-UI interrupt that the client resumes with approve or reject. Further routes report CAD-adapter status and git working-tree status for a Project, read-only.
- **Frontend**: React with our own components on `@ag-ui/client`; CopilotKit is not used.
  - **Project picker:** a card grid; the first card is always "Create new project"; 12 cards per page counting that card, with Previous and Next.
  - **Session view:** a streaming chat; a strip showing the active Specialist and tool calls; a Change Set card with text diffs, an STL viewer (three.js), schematic and PCB images, the QA verdict, and Approve / Reject (with reason); a CAD-status banner; uncommitted files after applying.

### On-disk layout per Project

- `AGENTS.md` (Project Instructions) at the Project root. The user edits it; it is used as-is when present, and proposed when missing.
- `.crew/history/<date>-<slug>.md`, one per Session, appended automatically.
- `.crew/memory.md`, the distilled facts. Changes to it come only through approved Change Sets.
- `.crew/staging/`, which is temporary and should be git-ignored. The scaffold or first Change Set adds an ignore rule.

### New Project scaffold

"Create new project" opens a Session with no Project yet. Its first Change Set creates the folder with `README.md`, `AGENTS.md`, `GLOSSARY.md`, `hardware/`, `firmware/` and `docs/`, and adds a row to the root README index.

## Testing Decisions

- **One seam: the Web API.** Tests drive FastAPI in-process: list Projects, create and open a Session, send a message over the AG-UI endpoint, and resume with approve or reject. They assert only on what is visible from outside: streamed AG-UI events (including the approval interrupt and QA verdict), files on disk in a temporary Projects root and its `.crew/` folder, picker cards and pages, and the read-only and active state of Sessions.
- **LLM:** the offline stub `BaseLLM` from the `test-crewai-project` CrewAI skill. It plays the Lead and Specialists with scripted text and tool calls, so tests need no API key or network. Tracing and telemetry are turned off in tests.
- **CAD Adapters:** replaced by fakes behind the adapter interface, which write dummy files into staging and report available or unavailable. Verification's `kicad-cli` and compiler calls get fakes at the same level, giving scripted pass and fail results.
- **Scenarios to cover:**
  - The picker excludes the Engineering Team, `docs/` and hidden folders.
  - Titles and descriptions come from the README index, falling back to the Project's README.
  - Pagination puts 12 cards per page, the first card always being New Project.
  - A read stays inside the Project. Reads outside it, symlink escapes, `.git/` and the Engineering Team folder are blocked.
  - `propose_change` adds to the Change Set without touching the Project.
  - Approve applies everything and clears staging. Reject changes nothing, clears staging, and passes the reason to the next turn.
  - A failing ERC/DRC/compile marks the Change Set as failing.
  - History is appended without approval. Memory changes only on approval.
  - An existing `AGENTS.md` is used as-is, and a missing one is proposed.
  - A new Project scaffold includes the root README index row.
  - Only one active Session per Project; a second Session opens read-only.
  - A Session resumes after the app restarts.
  - A CAD adapter that's unavailable is reported, not crashed on.
- **What makes a good test:** it checks behaviour a user could observe through the API and on disk, never internal classes or prompt wording, so the agents' prompts and the Crew's structure can change without breaking tests.
- **Prior art:** this repository has no Python test suite to follow yet. Follow the patterns in the `test-crewai-project` and `build-chat-frontend` CrewAI skills (stub LLM, offline AG-UI bridge tests).
- **Manual smoke test** (not automated): real Claude models, FreeCAD with the RPC add-on running, KiCad 9 with the built MCP server. Generate a small enclosure and a simple schematic on a throwaway Project.

## Out of Scope

- Authentication, multiple users and network access beyond localhost.
- Deploying to CrewAI AMP or any hosted environment.
- Flashing firmware or talking to connected hardware.
- Git commits, branches or pushes made by the app.
- Writing our own FreeCAD or KiCad MCP servers.
- Editing CAD files in the browser. The UI previews them; editing happens in FreeCAD and KiCad.
- Slicing for a specific printer.
- Automated tests against the real LLM, FreeCAD or KiCad.

## Further Notes

- **Prerequisites the user installs:** KiCad 9 (not currently installed); FreeCAD, which is installed as an AppImage under `~/AppImages/`; the `neka-nat/freecad-mcp` add-on copied into FreeCAD's Mod folder; Node 18+ (Node 24 is present) to build the KiCad MCP server.
- **Unverified details:** the FreeCAD RPC default port in `.env.example` (9875) is unverified, so check it against the add-on's docs. Before relying on the KiCad server, check which of its tools work reliably on KiCad 9. Its pcbnew SWIG backend is deprecated on KiCad's roadmap, which is another reason to keep it behind the adapter.
- **Expect fragility:** AI-driven schematic and routing edits will be unreliable on anything but small boards. The ERC/DRC gate is the safety net.
- **CrewAI skills:** the CrewAI skills installed under `.agents/skills/` were verified on crewai 1.15. Use `build-flow`, `build-chat-frontend`, `connect-tools-and-mcp`, `govern-agent-actions` and `test-crewai-project` while implementing.
