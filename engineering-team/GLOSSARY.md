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

**Assignment**:
One piece of work the **Lead** hands to one **Specialist** during a reply, together with what the **Specialist** did and what it reported back.
_Avoid_: Task, sub-agent run, delegation

**Attachment**:
A file the user adds to a message as context for the **Crew**, such as a datasheet, photo or sketch; it is not part of the **Project** unless a **Change Set** adds it.
_Avoid_: Upload, file, document

**Change Set**:
A group of proposed file changes to a **Project** that the user approves or rejects as a whole before any file is written.
_Avoid_: Patch, diff, edit

**Question**:
Something the **Lead** or a **Specialist** needs from the user before it can continue, because it would change whether the work fits, works or is safe; asking it ends the **Crew's** reply until the user answers.
_Avoid_: Clarification, prompt, open question

**Assumption**:
A stated default the **Crew** uses in place of a missing fact too minor to be a **Question**, listed so the user can correct it.
_Avoid_: Guess

**Parametric Model**:
A 3D part kept as an editable history of named steps (sketches, then features built on them) driven by named dimensions, so a later change edits a step rather than rebuilding the part.
_Avoid_: Mesh, 3D object, STL

**Session**:
One conversation between the user and the **Crew** about a single **Project**. A **Draft** is the one kind of Session without a Project.
_Avoid_: Chat, run, thread

**Draft**:
A **Session** that starts without a **Project** and becomes the new Project's Session once the user approves its scaffold **Change Set**.
_Avoid_: New-Project Session, scratch Session

**History**:
The record of past **Sessions**, kept inside the **Project**.
_Avoid_: Log, transcript

**Memory**:
Facts about a **Project** distilled from its **History** and carried into every new **Session**.
_Avoid_: Context, notes

**Workshop Profile**:
Facts about the user's equipment, materials and standing preferences that hold across every **Project**, such as their printers and bed sizes, carried into every **Session** and kept up to date as **Projects** reveal more.
_Avoid_: User profile, settings, global memory

**Project Instructions**:
The user-editable guidance in a **Project's** `AGENTS.md` that the **Crew** follows.
_Avoid_: Prompt, config
