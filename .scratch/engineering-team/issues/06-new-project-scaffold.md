# 06: New Project scaffold

**What to build:** Clicking "Create new project" opens a **Session** with no Project yet. I describe the device, and the Crew proposes a **Change Set** that creates the Project folder with `README.md`, `AGENTS.md` (**Project Instructions**), `GLOSSARY.md`, `hardware/`, `firmware/` and `docs/`. It also adds a new row to the repository's root README index and an ignore rule for the Project's staging area. Once I approve, the Project appears in the picker and the Session continues on it. Separately, when an existing Project has no `AGENTS.md`, the Crew proposes a starter one in its first Change Set; an existing `AGENTS.md` is always used as-is.

**Blocked by:** 03 (Change Sets and approval)

**Status:** ready-for-agent

- [ ] "Create new project" starts a Session whose first Change Set is the scaffold
- [ ] The scaffold includes the standard files and folders, the root README index row, and the staging ignore rule
- [ ] Rejecting the scaffold creates nothing
- [ ] After approval, the new Project shows in the picker with its title and description
- [ ] A Project without `AGENTS.md` gets a starter proposed; one with an `AGENTS.md` keeps it untouched
- [ ] API tests cover the scaffold, rejecting it, and the `AGENTS.md` cases
