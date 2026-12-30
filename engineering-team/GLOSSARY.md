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

**Storekeeper**:
The agent, outside the **Crew**, that keeps the **Inventory** and helps the user identify the things they own.
_Avoid_: Inventory agent, Specialist

**Assignment**:
One piece of work the **Lead** hands to one **Specialist** during a reply, together with what the **Specialist** did and what it reported back.
_Avoid_: Task, sub-agent run, delegation

**Attachment**:
A file the user adds to a message as context for the **Crew** or the **Storekeeper**, such as a datasheet, photo or sketch; it is not part of the **Project** unless a **Change Set** adds it.
_Avoid_: Upload, file, document

**Change Set**:
A group of proposed file changes to a **Project** or to the **Workshop Profile** that the user approves or rejects as a whole before any file is written.
_Avoid_: Patch, diff, edit

**Question**:
Something the **Lead**, a **Specialist** or the **Storekeeper** needs from the user before it can continue, because it would change whether the work fits, works or is safe; asking it ends the reply until the user answers.
_Avoid_: Clarification, prompt, open question

**Assumption**:
A stated default the **Crew** uses in place of a missing fact too minor to be a **Question**, listed so the user can correct it.
_Avoid_: Guess

**Parametric Model**:
A 3D part kept as an editable history of named steps (sketches, then features built on them) driven by named dimensions, so a later change edits a step rather than rebuilding the part.
_Avoid_: Mesh, 3D object, STL

**Session**:
One conversation between the user and either the **Crew**, about a single **Project**, or the **Storekeeper**. A **Draft** and a **Workshop Session** are the only kinds of Session without a Project.
_Avoid_: Chat, run, thread

**Draft**:
A **Session** that starts without a **Project** and becomes the new Project's Session once the user approves its scaffold **Change Set**.
_Avoid_: New-Project Session, scratch Session

**Workshop Session**:
A **Session** between the user and the **Storekeeper** about the **Workshop Profile**, belonging to no **Project**.
_Avoid_: Inventory chat, stocktake

**History**:
The record of past **Sessions**, kept inside the **Project**.
_Avoid_: Log, transcript

**Memory**:
Facts about a **Project** distilled from its **History** and carried into every new **Session**.
_Avoid_: Context, notes

**Workshop Profile**:
Facts about the user's equipment, materials and standing preferences that hold across every **Project**, such as their printers and bed sizes, carried into every **Session** and kept up to date as **Projects** reveal more.
_Avoid_: User profile, settings, global memory

**Inventory**:
The part of the **Workshop Profile** that lists everything the user owns (components, boards, tools, printers and materials), as opposed to their standing preferences.
_Avoid_: Stock, parts list, BOM

**Item**:
One kind of thing the user has in the **Inventory**, such as 10k resistors, with whatever is known about how many they have and where they keep them; it leaves the Inventory once none are left.
_Avoid_: Entry, part, row

**Project Instructions**:
The user-editable guidance in a **Project's** `AGENTS.md` that the **Crew** follows.
_Avoid_: Prompt, config
