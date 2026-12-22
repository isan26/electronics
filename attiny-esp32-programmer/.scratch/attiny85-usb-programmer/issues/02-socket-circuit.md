# 02: Documenting the socket circuit

**What to build:** A buildable perfboard circuit specification lets a maker assemble the socketed ATtiny85 Programmer with the chosen SuperMini reference module.

**Blocked by:** None (can start immediately)

**Status:** ready-for-human

- [x] The schematic, parts list, and placement/wiring guide cover the standard DIP-8 socket, ISP signals, 3.3 V target supply, reset pull-up, decoupling, LEDs, and resettable PTC fuse.
- [x] The PTC is described only as general socket-supply overcurrent protection; it is not presented as reverse-insertion or GPIO protection.
- [x] The guide clearly marks socket pin 1 and documents the required target orientation.
- [x] A common 16-pin SuperMini reference is identified, with its pin labels and dimensions to be checked against the actual module before assembly.
- [x] The placement guide keeps the USB connector and target socket accessible and includes the agreed permanent header-pin mounting approach.
- [x] Electrical acceptance checks cover target supply voltage, ground continuity, reset pull-up, and shorts before inserting the target.
