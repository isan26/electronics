# 31: The Crew keeps the Inventory up to date

**What to build:** The summariser pass that runs after each reply in a Project Session also updates the Inventory:
- **Sees it.** It reads the current Inventory CSV (or the version already staged in this reply).
- **Routes by kind.** Owned things go to an `<inventory>` block holding the complete new CSV. Preferences go to `<workshop>`, and Project facts go to Memory.
- **Item rules.** The prompt asks for one row per name and value, merging matching Items, removing an Item the user has run out of, and putting package, quantity, location and specs in notes.
- **Safe parsing.** The block must appear exactly once, closed, non-empty and valid. Otherwise nothing changes. A CSV identical to the current one is not staged.
- **Standalone update.** An Inventory-only update comes as its own Change Set.

See the spec: `.scratch/engineering-team/spec-storekeeper-inventory.md`, stories 17–19, and the Implementation Decisions under "Crew context and summariser".

**Blocked by:** 30 (The Inventory CSV file).

**Status:** ready-for-agent

- [ ] "I just bought ten BC547s" in a Project Session stages `@engineering-team/inventory.csv`; approval writes it and rejection leaves it unchanged (tests).
- [ ] A preference goes to `workshop.md` and a Project fact goes to Memory, not the Inventory (tests).
- [ ] A malformed or invalid `<inventory>` block changes nothing (test).
- [ ] All tests pass.

## Comments
