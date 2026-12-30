# 30: The Inventory CSV file

**What to build:** The Inventory exists as its own CSV file and the Crew sees it:
- **The file.** `inventory.csv` in the app directory, next to `workshop.md`, is git-ignored and has the columns `name,value,notes`. A tracked `inventory.example.csv` holding only the header is copied into place when the file is missing; an existing file is never overwritten.
- **The template.** `workshop.example.md` keeps only Preferences, and points to the Inventory for owned things.
- **Path rules.** `@engineering-team/inventory.csv` works like `@engineering-team/workshop.md`:
  - read tools refuse it;
  - only `propose_change` stages it;
  - deleting it, or replacing it with an Attachment, is refused;
  - approval writes it to the app directory.
- **Validation.** A proposed CSV with the wrong header or an empty `name` is refused, with a message the agent can act on.
- **Context.** Every Crew agent, and New-Project Drafts, receive the rendered Inventory along with the Workshop Profile. The Lead's and Mechanical's instructions mention that owned things, including printers and bed sizes, are in the Inventory.
- **API.** `GET /api/workshop` returns `{markdown, inventory: [{name, value, notes}, …]}`.

See the spec: `.scratch/engineering-team/spec-storekeeper-inventory.md`, stories 1–12, 14–16, 20, and the Implementation Decisions under "Inventory file" and "Crew context".

**Blocked by:** none.

**Status:** resolved

- [x] The template is copied when the file is missing and never overwrites an existing file. Both files exist and the live one is git-ignored.
- [x] Path guards and validation are in place, with tests.
- [x] Crew prompts contain the rendered Inventory (test).
- [x] `GET /api/workshop` returns the rows, including notes with commas and quotes (test).
- [x] All tests pass.

## Comments

- **Implemented** (tests in `engineering-team/tests/test_inventory.py`, at the HTTP-app seam).
  - New `inventory.py` owns the CSV: `ensure_inventory`, `parse` (header exactly `name,value,notes`, non-empty `name`, right field count, blank lines skipped, missing/empty file = no Items), `read_inventory` and `render` (`- name (value) — notes`, `value` left out when blank, newlines in notes collapsed).
  - `workspace.PROFILE_FILES` maps both aliases (`@engineering-team/workshop.md`, `@engineering-team/inventory.csv`) to their app-dir files. Read guards, `allowed()`, and the Change Set's target/delete/Attachment refusals all go through it, so the two files follow one rule.
  - Validation sits in `ChangeSet.propose`, so it also covers the summariser in ticket 31. The refusal message says what is wrong (header, row number with an empty name, or a field count with a hint to quote commas) and asks for the complete corrected CSV.
  - `workshop_context()` now always has a Workshop Profile section and an `## Inventory (@engineering-team/inventory.csv)` section, using `(empty)` placeholders where needed. A hand-edited file that won't parse is shown raw in context; `GET /api/workshop` returns `inventory: []` for it.
  - The Lead's backstory says owned things, including printers and their bed sizes, are in the Inventory. Mechanical's says the bed size is in that printer's notes in the Inventory.
  - The README's Workshop Profile paragraph now describes the Inventory. The demo server's temporary app dir gets a header-only Inventory from the fallback; ticket 33 can seed rows.

