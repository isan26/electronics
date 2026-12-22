# 01: Bringing up USB STK500v1 communication

**What to build:** The Programmer connects to avrdude over native USB serial and responds to synchronization and ATtiny85 identification requests, providing the first working host-to-target path.

**Blocked by:** None (can start immediately)

**Status:** ready-for-human

- [x] PlatformIO firmware builds for the ESP32-C3 SuperMini with native USB CDC configured.
- [ ] Native USB CDC enumerates and accepts serial communication on the actual SuperMini.
- [x] avrdude-compatible STK500v1 synchronization and sign-on requests receive valid responses.
- [x] ATtiny85 identification is returned through a simulated ISP target, with tests at the USB serial/STK500v1 boundary.
- [x] The ISP backend uses the agreed GPIO mapping and fixed 125 kHz clock.
- [x] Unsupported, malformed, or failed protocol operations are reported as failures.
