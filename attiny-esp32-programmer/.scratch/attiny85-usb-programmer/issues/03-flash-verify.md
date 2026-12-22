# 03: Programming and verifying the socketed target

**What to build:** A maker can use avrdude to erase, flash, and verify a physical ATtiny85 inserted in the Programmer's socket.

**Blocked by:** 01: Bringing up USB STK500v1 communication; 02: Documenting the socket circuit

**Status:** ready-for-human

- [ ] avrdude can identify the socketed ATtiny85 and erase it through the Programmer.
- [ ] A known flash image can be written and read back for verification at the fixed 125 kHz ISP clock.
- [ ] Transfer activity is visible on the activity LED, and programming failures are not reported as success.
- [x] The host command example documents the programmer selection, serial connection, and ArduinoISP-compatible 19200 baud setting.
- [ ] Hardware acceptance records a successful physical erase, flash, and verify cycle at 3.3 V.
