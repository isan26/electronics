# 06: New Project scaffold

**What to build:** Clicking "Create new project" opens a **Session** with no Project yet. I describe the device, and the Crew proposes a **Change Set** that creates the Project folder with `README.md`, `AGENTS.md` (**Project Instructions**), `GLOSSARY.md`, `hardware/`, `firmware/` and `docs/`. It also adds a new row to the repository's root README index and an ignore rule for the Project's staging area. Once I approve, the Project appears in the picker and the Session continues on it. Separately, when an existing Project has no `AGENTS.md`, the Crew proposes a starter one in its first Change Set; an existing `AGENTS.md` is always used as-is.

**Blocked by:** 03 (Change Sets and approval)

**Status:** resolved

- [x] "Create new project" starts a Session whose first Change Set is the scaffold
- [x] The scaffold includes the standard files and folders, the root README index row, and the staging ignore rule
- [x] Rejecting the scaffold creates nothing
- [x] After approval, the new Project shows in the picker with its title and description
- [x] A Project without `AGENTS.md` gets a starter proposed; one with an `AGENTS.md` keeps it untouched
- [x] API tests cover the scaffold, rejecting it, and the `AGENTS.md` cases

## Comments

Implemented. `POST /api/sessions` opens a Session with no Project (in memory only until approval). The Lead gets a `propose_new_project` tool; app code builds the scaffold (`README.md`, `AGENTS.md`, `GLOSSARY.md`, `hardware/`, `firmware/`, `docs/` via `.gitkeep`, and a Project-level `.gitignore` with `.crew/staging/` as the staging ignore rule) plus the root README index row and section (`catalog.with_index_row`). The scaffold is staged in a temp folder outside the repo, so rejecting creates nothing; the path guard (`ScaffoldWorkspace`) allows only the root `README.md` and the new folder. On approval the Session moves onto the new Project (record and History written there, same Session id) and `change_set_applied` carries `project`. A Project without `AGENTS.md` gets a note asking the Lead for a starter; proposing over an existing `AGENTS.md` is refused. Also added `pypdf` so `fetch_page` reads PDFs.
