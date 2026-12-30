# 31: The Crew keeps the Inventory up to date

**What to build:** The summariser pass that runs after each reply in a Project Session also updates the Inventory:
- **Sees it.** It reads the current Inventory CSV (or the version already staged in this reply).
- **Routes by kind.** Owned things go to an `<inventory>` block holding the complete new CSV. Preferences go to `<workshop>`, and Project facts go to Memory.
- **Item rules.** The prompt asks for one row per name and value, merging matching Items, removing an Item the user has run out of, and putting package, quantity, location and specs in notes.
- **Safe parsing.** The block must appear exactly once, closed, non-empty and valid. Otherwise nothing changes. A CSV identical to the current one is not staged.
- **Standalone update.** An Inventory-only update comes as its own Change Set.

See the spec: `.scratch/engineering-team/spec-storekeeper-inventory.md`, stories 17–19, and the Implementation Decisions under "Crew context and summariser".

**Blocked by:** 30 (The Inventory CSV file).

**Status:** resolved

- [x] "I just bought ten BC547s" in a Project Session stages `@engineering-team/inventory.csv`; approval writes it and rejection leaves it unchanged (tests).
- [x] A preference goes to `workshop.md` and a Project fact goes to Memory, not the Inventory (tests).
- [x] A malformed or invalid `<inventory>` block changes nothing (test).
- [x] All tests pass.

## Comments

- **Implemented** (tests in `engineering-team/tests/test_inventory_updates.py`, at the HTTP-app seam).
  - `propose_memory` now shows the summariser `Current Inventory (CSV):` after the Workshop Profile, building on the version already staged in this reply when there is one (same `_current` rule as Memory and the profile). An empty Inventory is shown as its header row.
  - `MEMORY_PROMPT` now describes three files. Owned things, printers and their bed sizes included, go to `<inventory>`. Other workshop facts and preferences go to `<workshop>`, and Project facts go to `<memory>`. The prompt also states the Item rules: one row per name and value, merge, a difference that matters goes in the name, remove what has run out, free text in notes, value blank when it doesn't apply, and quote commas.
  - `<inventory>` is parsed like the other blocks: exactly once, closed, non-empty. If it's identical (after stripping) to the current CSV, nothing is staged. Validation is left to `ChangeSet.propose`, and its `PathRefused` is caught so an invalid CSV counts as "no change". The Inventory is staged last, so an invalid block never drops a valid Memory or profile update from the same pass. The app already swallows summariser errors, so this guard can't be seen at the HTTP seam; it is defence in depth.
  - An Inventory-only update comes as its own one-file Change Set through the existing path (no new code needed).
