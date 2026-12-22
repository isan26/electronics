# 05: Replaying the saved target image

**What to build:** A maker can program a second socketed ATtiny85 with the last eligible verified image by pressing a button, using USB power without a computer.

**Blocked by:** 01: Bringing up USB STK500v1 communication; 02: Documenting the socket circuit; 03: Programming and verifying the socketed target

**Status:** ready-for-human

- [x] Simulated STK500v1 tests exercise eligible image capture, incomplete uploads, target errors, and a failed storage update.
- [x] Simulated replay tests cover successful programming and reject missing images and wrong targets before erase.
- [ ] A physical verified avrdude upload replaces the saved image, while failed, no-erase, no-verify, and interrupted uploads preserve the previous image.
- [ ] The saved image survives a power cycle and an ordinary programmer firmware update; interrupted storage updates do not destroy the previous image.
- [ ] A physical button press identifies, erases, programs, and verifies a second ATtiny85 while powered by USB without a computer.
- [ ] The activity LED indicates progress and the specified success/failure patterns, and conflicting button/host requests are not queued.
- [ ] The GPIO1 button wiring and the behavior of the actual SuperMini have been checked.
