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

**Status:** ready-for-agent

- [ ] The template is copied when the file is missing and never overwrites an existing file. Both files exist and the live one is git-ignored.
- [ ] Path guards and validation are in place, with tests.
- [ ] Crew prompts contain the rendered Inventory (test).
- [ ] `GET /api/workshop` returns the rows, including notes with commas and quotes (test).
- [ ] All tests pass.

## Comments
