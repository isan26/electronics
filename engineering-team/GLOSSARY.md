# Engineering Team

A local assistant in which a team of AI agents helps the user create new electronics **Projects** and update existing ones.

## Language

**Project**:
A top-level folder of the electronics repository holding one device's hardware, firmware and docs; the **Engineering Team** itself is not a **Project**.
_Avoid_: Repo, workspace, folder

**Crew**:
The **Lead** together with the **Specialists** that work on a **Project**.
_Avoid_: Team, agents

**Lead**:
The agent that plans a request and hands parts of it to **Specialists**.
_Avoid_: Manager, orchestrator

**Specialist**:
An agent with one discipline: electronics, firmware, research, mechanical, PCB or QA.
_Avoid_: Worker, sub-agent

**Change Set**:
A group of proposed file changes to a **Project** that the user approves or rejects as a whole before any file is written.
_Avoid_: Patch, diff, edit

**Parametric Model**:
A 3D part kept as an editable history of named steps (sketches, then features built on them) driven by named dimensions, so a later change edits a step rather than rebuilding the part.
_Avoid_: Mesh, 3D object, STL

**Session**:
One conversation between the user and the **Crew** about a single **Project**.
_Avoid_: Chat, run, thread

**History**:
The record of past **Sessions**, kept inside the **Project**.
_Avoid_: Log, transcript

**Memory**:
Facts about a **Project** distilled from its **History** and carried into every new **Session**.
_Avoid_: Context, notes

**Project Instructions**:
The user-editable guidance in a **Project's** `AGENTS.md` that the **Crew** follows.
_Avoid_: Prompt, config
