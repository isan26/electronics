# 04: Enabling explicit fuse and lock-bit operations

**What to build:** A maker can intentionally read or change ATtiny85 fuse and lock-bit settings through avrdude without ordinary flash programming changing them implicitly.

**Blocked by:** 03: Programming and verifying the socketed target

**Status:** ready-for-agent

- [ ] Explicit avrdude requests can read and write supported ATtiny85 fuse and lock-bit values.
- [ ] The normal erase, flash, and verify workflow does not modify fuse or lock-bit values unless explicitly requested.
- [ ] Simulated-target tests verify the requested values and confirm routine flash operations leave them unchanged.
- [ ] Invalid or failed fuse and lock-bit operations are surfaced as failures.
