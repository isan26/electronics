# Spec: The Storekeeper and the Inventory

**Status:** ready-for-agent

Vocabulary: `engineering-team/GLOSSARY.md` (**Inventory**, **Item**, **Storekeeper**, **Workshop Session**, **Workshop Profile**, **Change Set**, **Attachment**, **Question**). Decisions: `engineering-team/docs/adr/0001-agents-propose-changes-never-write.md`, `engineering-team/docs/adr/0002-inventory-is-a-csv-file.md`.

## Problem Statement

The Crew already knows what I own through the Workshop Profile. But that list is a handful of free-form bullets, and I can only grow it as a side effect of working on a Project. I own drawers of parts I can't name: unmarked ICs, SMD parts with three-letter codes, resistors whose bands I can't read, salvaged boards. Nothing helps me work out what they are, and nothing gives me a place to sit down and catalogue them without inventing a Project first. The free-form bullets also have no room for how many I have, where I keep them, or what package they are. Once two writers (me and the Crew) rewrite the whole file, entries get garbled.

## Solution

There is a new agent, the **Storekeeper**, outside the Crew. I talk to it directly in a **Workshop Session**, which belongs to no Project. I start one from the wrench dialog or the home page. I show it photos and type markings. It identifies each part, looking markings up on the web when it needs to, and tells me how sure it is. If it can't tell, it asks me a Question, such as "what's printed on the underside?" or "can you measure it?".

What it learns goes into the **Inventory**, a CSV file with one row per **Item** and three columns: `name`, `value` and `notes`. Quantity, package, location and specs all go into `notes` as free text. Every Inventory edit is a Change Set I approve. Matching Items are merged, and an Item I've run out of is removed.

The Inventory is part of the Workshop Profile, so the Crew still reads all of it in every Session and still proposes additions it learns about during Projects. The Workshop Profile's markdown keeps only my preferences and other facts that aren't things I own. The wrench dialog shows the Inventory as a searchable read-only table.

The list is deliberately approximate. It records what I have now, not how or when it changed, and when two pending edits overlap, the last one approved wins.

## User Stories

**The Inventory**

1. As the user, I want everything I own (components, boards, modules, tools, printers, filament and other materials) in one Inventory, so that there is one place that answers "do I have this?".
2. As the user, I want the Inventory kept as a CSV file, so that I can open it in a spreadsheet and edit it by hand.
3. As the user, I want only three columns (`name`, `value`, `notes`), so that neither I nor the agents have to fill in fields.
4. As the user, I want quantity, package, location, specs and anything else written into `notes` as free text, so that approximate facts such as "~20", "a handful" or "blue drawer 3" fit without rules.
5. As the user, I want `value` left blank when it doesn't apply, for example for a multimeter or a printer, so that rows stay honest.
6. As the user, I want one row per name and value, so that the same part kept in two places shows as one Item with both places in its notes.
7. As the user, I want the Storekeeper to put a difference that matters into the name, such as `LM358 (SOIC-8)` next to `LM358 (DIP-8)`, so that parts I can't swap stay apart.
8. As the user, I want an Item removed when I say I have none left, so that the Inventory only lists what I have now.
9. As the user, I want no history of Inventory edits kept, so that the list stays simple; I care what I have, not how I got it.
10. As the user, I want the Inventory file git-ignored, like `workshop.md`, so that my personal stock isn't committed.
11. As the user, I want a tracked template holding only the header row, copied into place on first start and never overwriting my file, so that a fresh checkout works.
12. As the user, I want the Workshop Profile's markdown to keep only my preferences and other facts that aren't things I own, so that owned things live in exactly one place.
13. As the user, I want the Printers, Tools, Stock and Filament entries of my current `workshop.md` moved into the Inventory once, and the result shown to me to check, so that I don't lose what the Crew already knows.
14. As the user, I want printer facts the Crew relies on, such as bed size, kept in that printer's notes, so that Mechanical still sizes parts against my bed.

**The Crew and the Inventory**

15. As the user, I want the Lead and every Specialist to keep receiving the whole Inventory in their context, in a readable form, so that they still design around what I have.
16. As the user, I want the Lead to keep checking the Workshop Profile, Inventory included, before asking me anything, so that it never asks for something I've already recorded.
17. As the user, I want the Crew to keep proposing Inventory changes it learns about during a Project ("I just bought ten BC547s"), so that the Inventory grows even when I'm not in a Workshop Session.
18. As the user, I want owned-thing facts from a Project Session to go to the Inventory and preference facts to the Workshop Profile's markdown, so that each lands in the right place.
19. As the user, I want a Crew Inventory update with nothing else staged to come as its own small Change Set, as Workshop Profile updates do today, so that I can approve it on its own.
20. As the user, I want the agents' file-reading tools to keep refusing to read the Inventory directly ("it is in your context"), so that its contents always come from one place.

**Workshop Sessions with the Storekeeper**

21. As the user, I want to start a Workshop Session from a "Talk to the Storekeeper" button in the wrench dialog, so that I can catalogue parts right where I look at them.
22. As the user, I want to start a Workshop Session from the home page, next to New Project, so that I don't need a Project to do it.
23. As the user, I want my messages in a Workshop Session to go to the Storekeeper directly, not through the Lead, so that it's a conversation with the one agent that does this.
24. As the user, I want the Workshop Session page to look and behave like a Project Session (message box, streaming reply, Attachments, Question card, Change Set card, Stop button), so that there's nothing new to learn.
25. As the user, I want the page to show it is a Workshop Session with the Storekeeper instead of a Project name and Crew panel, so that I know who I'm talking to.
26. As the user, I want to attach photos and paste images of parts, so that the Storekeeper can see markings, color bands and boards.
27. As the user, I want to type markings I can read ("SOT-23, marked 1AM"), so that it can identify parts I can't photograph well.
28. As the user, I want the Storekeeper to identify each part and say how sure it is, so that I know when to double-check.
29. As the user, I want it to look markings and part numbers up on the web, so that SMD codes and obscure parts get identified properly.
30. As the user, I want it to ask me a Question only when a part's identity is in doubt (for example "what's printed on the underside?" or "measure the resistance"), so that it doesn't quiz me about quantities and drawers.
31. As the user, I want it to record whatever I mention (quantity, package, location, condition) in notes without asking me to supply anything else, so that cataloguing stays fast.
32. As the user, I want it to merge a part into an existing Item when it's the same thing, and ask when it can't tell, so that the Inventory doesn't fill with duplicates.
33. As the user, I want it to propose its Inventory edits as a Change Set I approve or reject as a whole, so that a misread photo never lands silently.
34. As the user, I want the Change Set to show a plain diff of the Inventory, so that I can see the rows it adds, changes and removes.
35. As the user, I want to approve several batches of parts in one Workshop Session, so that I can work through a drawer in rounds.
36. As the user, I want it to remove an Item when I say I've used them all up, so that the Inventory stays current.
37. As the user, I want it to change a quantity only when I say so, so that it never guesses what I've used.
38. As the user, I want it to propose a change to my preferences when I state one ("I only want through-hole from now on"), so that I don't have to switch to a Project to record it.
39. As the user, I want it to answer questions about my Inventory ("do I have any 100nF caps?", "what op-amps do I have?"), so that the Inventory is useful, not just a log.
40. As the user, I want it to have no access to my Projects and no CAD or PCB tools, so that it stays focused and can't touch my designs.
41. As the user, I want it to run on a strong vision model (Opus by default, configurable like the other agents), so that it can read worn markings from photos.
42. As the user, I want to stop a Storekeeper reply with the Stop button, so that I can cut off a wrong turn.

**Keeping and resuming Workshop Sessions**

43. As the user, I want Workshop Sessions kept and resumable, so that I can carry on cataloguing a drawer another day.
44. As the user, I want them listed under their own "Workshop" heading among Past Sessions, so that I can find them apart from Project Sessions.
45. As the user, I want a Workshop Session's messages, Attachments and pending Change Set to survive a page reload, as Project Sessions do, so that nothing is lost.
46. As the user, I want Workshop Sessions to have no Memory, so that the Inventory itself is what carries over between them.
47. As the user, I want Workshop Sessions and their Attachments stored outside every Project and git-ignored, so that they never end up in a Project's repository.
48. As the user, I want to delete a Workshop Session as I can a Project Session, so that I can clear out old ones.
49. As the user, I want photos to stay Attachments of the Workshop Session, not copied into the Inventory, so that the Inventory stays a plain list.

**Looking at the Inventory**

50. As the user, I want the wrench dialog to show the Inventory as a read-only table (name, value, notes), so that I can see what I have at a glance.
51. As the user, I want to search the table across all three columns, so that I can find "100nF" or "drawer 3" quickly.
52. As the user, I want the Workshop Profile's preferences markdown shown below the table, so that the whole Workshop Profile is in one dialog.
53. As the user, I want the dialog to say it is read-only and changes only through a Change Set or by editing the files myself, so that I know how it changes.
54. As the user, I want an empty Inventory to show a short hint to talk to the Storekeeper, so that I know where to start.

## Implementation Decisions

**Inventory file**
- `inventory.csv` lives in the app directory next to `workshop.md`. It is git-ignored, and a tracked `inventory.example.csv` holding only the header `name,value,notes` is copied into place on first start if the file is missing. Copying never overwrites, the same rule `ensure_workshop_profile` follows.
- The workspace module gains an Inventory path alias (`@engineering-team/inventory.csv`), next to `@engineering-team/workshop.md`. It works like the profile's: read tools refuse it, only `propose_change` may stage it, it can't be deleted or replaced by an Attachment, and the Change Set maps it to the app directory on approval.
- A small Inventory module owns reading and writing the CSV with Python's `csv` module (quoting, embedded commas and newlines in `notes`). It renders rows as readable text for agent context and validates a proposed CSV: the header must be exactly `name,value,notes`, every row must have a non-empty `name`, and a missing file counts as empty. A proposed Inventory that fails validation is refused by `propose_change` with a message the agent can act on.
- A Change Set replaces the whole file, last approved wins (ADR 0002). There is no row-level merging or conflict detection.
- The `workshop.example.md` template loses its Printers, Tools, Stock and Filament sections and keeps Preferences, with a line pointing to the Inventory for owned things.

**Crew context and summariser**
- `workshop_context()` now carries the Workshop Profile markdown plus the rendered Inventory under its own heading. Every Crew agent and New-Project Drafts get it, as today.
- The Memory/Workshop summariser (`propose_memory`) also sees the current Inventory CSV and may return an `<inventory>…</inventory>` block holding the complete new CSV. Its prompt routes owned things to the Inventory and preferences to `<workshop>`. It also states the Item rules: one row per name and value, merge matching Items, remove an Item the user has run out of, and put package, quantity, location and specs in notes. Parsing follows today's rules: the block must appear exactly once, closed, non-empty and valid, and a CSV identical to the current one is not staged. If the CSV is already staged in this reply, the pass builds on the staged version.
- The Lead's and Mechanical's instructions keep pointing at the Workshop Profile and mention that owned things, printers and bed sizes included, are in the Inventory.

**The Storekeeper**
- `AgentSpec("Storekeeper", "STOREKEEPER", OPUS, goal, backstory)` is defined in the crew module but is **not** in `SPECIALISTS`. The Lead can't delegate to it, it doesn't appear in the Lead's team list, and it isn't a Crew member in the UI. Its model comes from `ENGINEERING_TEAM_MODEL_STOREKEEPER`. Tests key its stub language model by the role `"Storekeeper"`.
- Its backstory covers:
  - identifying from photos and markings, stating confidence;
  - looking things up on the web;
  - raising a Question only when identity is in doubt;
  - recording whatever is mentioned in notes;
  - the Item rules;
  - proposing Inventory edits (and any stated preference change to `workshop.md`) with `propose_change`;
  - answering questions about the Inventory.
- Tools: `WebSearch` and `FetchPage` (as Research has), `ProposeChange` limited to the two Workshop Profile paths, and `RaiseQuestion`. It has no Project read tools, no `CopyAttachment`, and no FreeCAD or KiCad.
- It receives the Workshop Profile context (markdown plus rendered Inventory) and the current raw Inventory CSV, so it can propose a complete edited file.
- QA does not run after a Storekeeper reply, and no Memory pass runs in a Workshop Session.

**Workshop Sessions**
- A Workshop Session is a third kind of Session record, next to Project Sessions and Drafts, flagged as `workshop` with no `project_id`. It is created by `POST /api/workshop/sessions`, which returns `201 {id}`, and is chatted with over the existing `POST /api/agent`. The session flow routes a Workshop Session's turns to the Storekeeper instead of the Lead.
- Workshop Sessions are listed by `GET /api/workshop/sessions` and opened, deleted and resumed through the existing `/api/sessions/{id}` endpoints.
- Their records, Attachments and staging live under a git-ignored workshop folder in the app directory, never in a Project. The record keeps messages, a pending Change Set and Questions as Project Sessions do, so a reload restores them.
- Attachments use the existing upload, storage and native image/PDF path. Photos are passed natively to the Storekeeper's kickoff.
- Approving a Workshop Session's Change Set writes only Workshop Profile files.
- `GET /api/workshop` returns `{markdown, inventory: [{name, value, notes}, …], inventory_error}`. `inventory_error` is null, or, when `inventory.csv` exists but does not parse, the reason (and `inventory` is empty); the wrench dialog shows "inventory.csv could not be read: …" instead of the empty-Inventory hint.

**Frontend**
- The wrench dialog shows a searchable read-only Inventory table (a case-insensitive filter over name, value and notes), the preferences markdown below it, an empty-Inventory hint, and a "Talk to the Storekeeper" button that creates a Workshop Session and opens it.
- The home page (project picker) gets a Workshop Session entry next to New Project, and a "Workshop" group of past Workshop Sessions.
- The Session page handles a Workshop Session: the title reads as a Workshop Session with the Storekeeper, and there is no Crew panel or Project git status. Message box, Attachments, Question card, Change Set card and Stop all work as they do for Project Sessions.

**Live data**
- Moving the user's current `workshop.md` Printers, Tools, Stock and Filament entries into `inventory.csv` is a one-time manual step done once the feature is merged. It is not a startup migration. The user reviews the result.

## Testing Decisions

- **The seam is the HTTP app**, as everywhere else in the suite: a `TestClient` over `create_app` from the `make_client` fixture, with `StubLLM`s keyed by role. `"Storekeeper"` is a new role, and the summariser stays the `"Memory"` role. Tests check what's observable at that seam: response bodies, AG-UI events, Change Set interrupts and their diffs, files on disk after approval or rejection, and prompt text the stubs received. They don't test internal functions. The frontend isn't tested (no frontend tests exist), but it must build.
- **Inventory file tests** (prior art: `test_workshop_profile.py`):
  - the template is copied when missing and an existing file is never overwritten;
  - `GET /api/workshop` returns markdown and rows, including notes with commas and quotes;
  - Crew agents' prompts contain the rendered Inventory;
  - read tools refuse the Inventory path;
  - an invalid proposed CSV is refused;
  - deleting the Inventory, or replacing it with an Attachment, is refused.
- **Crew summariser tests** (prior art: `test_workshop_profile_updates.py`):
  - an `<inventory>` block is staged for `@engineering-team/inventory.csv` and written on approval, and leaves the file untouched on rejection;
  - an inventory-only update comes as its own Change Set;
  - owned things go to the Inventory, preferences to `workshop.md`, and Project facts to Memory;
  - a malformed or invalid block changes nothing.
- **Workshop Session tests** (prior art: `test_session_chat.py`, `test_change_sets.py`, `test_questions.py`, `test_native_files.py`, `test_reload_mid_reply.py`, `test_stop.py`):
  - creating a Workshop Session, and finding it in `GET /api/workshop/sessions` but in no Project's list;
  - a turn reaches the Storekeeper, never the Lead or any Specialist;
  - the Storekeeper's prompt has the Workshop Profile and the raw Inventory CSV;
  - an image Attachment reaches its kickoff;
  - `propose_change` on the Inventory opens a Change Set, approval writes the CSV and rejection leaves it unchanged;
  - `propose_change` on a Project-relative path is refused;
  - a Question card ends the reply and the answer resumes it;
  - the Session reloads with messages and pending Change Set intact;
  - delete works;
  - no Memory pass and no QA run.

## Out of Scope

- Tracking parts used up by Projects, or any notion of "built" versus "designed".
- Edit history of the Inventory, timestamps, or row-level conflict detection between overlapping Change Sets.
- Reference photos stored with Items.
- Editing the Inventory or the Workshop Profile in the UI; the files stay hand-editable.
- More columns, categories or filtering beyond text search.
- Restocking or shopping lists, prices and suppliers.
- The Lead delegating to the Storekeeper during a Project; the Crew reads the Inventory from context instead.
- Several Inventories or per-machine profiles.

## Further Notes

- ADR 0001 still holds: the Storekeeper only proposes, and application code writes on approval. The Workshop Profile, now including the Inventory, stays the one Change Set target outside a Project.
- Tickets: issues 30–33 in `.scratch/engineering-team/issues/`.
