# ATtiny85 USB ISP Programmer

Status: ready-for-agent

## Problem Statement

Programming an ATtiny85 currently requires a separate AVR programmer and a reliable way to connect it to the target. The target should remain removable rather than being soldered to the programmer, while the programmer itself should be a compact device that connects to a computer over USB.

## Solution

Build a USB-powered, socket-only ATtiny85 ISP programmer around an ESP32-C3 SuperMini. The ESP32-C3 communicates with existing AVR command-line tooling over native USB serial using the ArduinoISP-compatible STK500v1 protocol, and programs one ATtiny85 in a standard DIP-8 socket at 3.3 V.

After a successful verified host upload, the Programmer retains a saved image in the ESP32's nonvolatile flash. A push button programs and verifies that image on subsequent ATtiny85 targets without a computer; USB still supplies power.

The first version uses 2.54 mm isolated-pad perfboard and includes a circuit schematic, parts list, and placement/wiring guide. A 3D enclosure is a later phase.

## User Stories

1. As a maker, I want to connect the programmer to my computer with the SuperMini's USB port, so that one cable provides both communication and device power.
2. As a maker, I want to insert and remove an ATtiny85 DIP-8 target, so that I can program chips without soldering them to the programmer.
3. As a maker, I want the socket's pin-1 end clearly marked, so that I can orient the target correctly before inserting it.
4. As a maker, I want the programmer to power the socketed target from a 3.3 V rail, so that the circuit and target logic use compatible voltage levels.
5. As a maker, I want socket power to be present whenever USB powers the programmer, so that the target is ready without a separate power control.
6. As a maker, I want general overcurrent protection on the socket supply, so that a sustained short on that supply is less likely to damage the SuperMini.
7. As a maker, I want a power LED to show that the socket supply is present, so that I can see when the target rail is powered.
8. As a maker, I want an activity LED during ISP operations, so that I can see when a programming transfer is in progress.
9. As a maker, I want avrdude to control the programmer using the ArduinoISP-compatible STK500v1 protocol over USB serial, so that I can use existing AVR command-line tools.
10. As a maker, I want a conservative fixed 125 kHz ISP clock, so that targets using their factory clock can communicate reliably.
11. As a maker, I want to write and verify ATtiny85 flash through avrdude, so that I can confirm the requested firmware was programmed correctly.
12. As a maker, I want chip erase to be available through the normal AVR tooling workflow, so that I can prepare the target for a new program when required.
13. As a maker, I want fuse and lock-bit operations to require an explicit request, so that routine flash programming does not accidentally change recovery-sensitive settings.
14. As a maker, I want the programmer firmware to use PlatformIO with the Arduino framework, so that the firmware can be built and uploaded with the selected development toolchain.
15. As a maker, I want the ESP32-C3 SuperMini permanently soldered to the perfboard using header pins, so that the module has robust through-hole connections without becoming a socketed component.
16. As a maker, I want a parts list and perfboard placement/wiring guide in addition to the circuit schematic, so that I can assemble the circuit without designing a PCB.
17. As a maker, I want the USB connector at a perfboard edge and the target socket accessible, so that the cable and chip remain usable during programming.
18. As a maker, I want the hardware guide to identify the SuperMini reference layout as provisional, so that I verify the actual module's pin labels and dimensions before soldering.
19. As a maker, I want the programmer to use the native USB serial interface without consuming its USB data pins for ISP, so that the computer connection remains available during programming.
20. As a maker, I want the first version to remain limited to the socketed ATtiny85, so that its circuit and firmware stay focused on one classic AVR ISP target.
21. As a maker, I want the enclosure deferred until after the electronics are assembled and verified, so that its dimensions can be based on the real hardware.
22. As a maker, I want a normal erased and verified avrdude flash upload to replace the saved image, so that I can repeat the most recent successful programming operation.
23. As a maker, I want failed or incomplete uploads and interrupted storage updates to leave the previous saved image usable.
24. As a maker, I want a button to identify, erase, program and verify the saved image on a socketed ATtiny85, without a computer.
25. As a maker, I want the activity LED to indicate replay progress and its final outcome.

## Implementation Decisions

- The target is one classic ATtiny85 in a standard 8-pin DIP socket. Newer UPDI-only devices and other targets are not part of this version.
- The programmer uses classic AVR ISP. ESP32-C3 GPIO4 drives MOSI to target pin 5; GPIO5 reads MISO from pin 6; GPIO6 drives SCK to pin 7; and GPIO7 controls RESET on pin 1. Target VCC is pin 8 and ground is pin 4.
- The ESP32-C3 SuperMini is permanently mounted using soldered header pins. A common 16-pin layout is the reference, but module dimensions and pin labels must be checked against the actual board before assembly.
- The target is powered from the SuperMini's 3.3 V rail whenever USB is connected. A resettable PTC fuse is in series with socket VCC for general overcurrent protection.
- The fuse is not reverse-insertion protection and does not protect the signal GPIOs. Pin-1 marking and correct insertion remain the orientation safeguard. There is no reverse-orientation detector or warning indication.
- A 100 nF capacitor decouples target VCC at the socket, and a 10 kΩ resistor pulls RESET up to the fused target rail.
- The power LED indicates the fused socket supply. The activity LED is driven by ESP32-C3 GPIO3 during ISP activity.
- The firmware uses PlatformIO with the Arduino framework and exposes ArduinoISP-compatible STK500v1 over native USB serial. The host workflow uses avrdude's `stk500v1` programmer selection and the ArduinoISP-compatible 19200 baud setting.
- The ISP clock is fixed at 125 kHz. Routine operation supports flash programming, verification, and chip erase. Chip erase clears lock bits; separate fuse and lock-bit programming is only performed when explicitly requested.
- The circuit is documented for 2.54 mm isolated-pad perfboard. The enclosure, external-target header, custom host application, and Wi-Fi functionality are excluded.
- The saved image contains the entire 8 KiB target flash, including erased `0xFF` bytes; EEPROM and fuse settings are excluded. Only an erased upload whose non-erased written bytes were read back, with an orderly session end and full target comparison, is eligible to replace it. Erase-only and unverified operations do not replace it; trailing erased page padding need not be read back by the host.
- The Programmer stores redundant checked copies in a dedicated nonvolatile ESP32 flash partition, retaining the previous valid image if an update is interrupted. Ordinary firmware updates preserve that partition; a full flash erase or incompatible partition-layout change can remove it.
- A normally open momentary push button connects GPIO1 to ground with the internal pull-up enabled. A single press triggers one replay; a held button does not repeat. A replay checks the target signature, chip-erases, writes, and verifies the entire image. It does not separately program fuse or lock bits. Chip erase clears lock bits and may erase EEPROM unless EESAVE preserves it.
- The existing activity LED is on during replay, then gives three slow blinks on success or five fast blinks on failure. Missing or invalid image and missing or wrong target result in failure without erase or write.
- Ignore button presses during host programming or replay; reject conflicting host operations during replay rather than executing them later.

## Testing Decisions

- **Primary automated seam:** exercise the host-facing STK500v1-over-USB-serial behavior with avrdude-compatible command exchanges and a simulated ISP target. Tests should assert protocol responses and target-visible effects, not internal parser structure.
- The simulated target should cover synchronization, device identification, programming-mode entry and exit, chip erase, flash page writes, reads used for verification, and explicit fuse operations.
- Protocol error cases should include malformed or truncated frames, unsupported commands, and target-operation failures. These must be reported as failures rather than success-shaped responses.
- **Hardware acceptance:** connect a real ATtiny85 in the socket and use avrdude to erase, program, and verify a known image at the configured 125 kHz ISP clock. Confirm that the USB connection remains available and that the activity LED indicates transfers.
- **Electrical acceptance:** before inserting a target, inspect continuity and verify socket VCC is 3.3 V, RESET has its pull-up, the PTC is in series with VCC, and the SuperMini and target share ground. Check the actual module pinout and physical fit before soldering.
- **Saved-image acceptance:** test host upload and replay through the host protocol and simulated target/storage seams, including incomplete upload, corruption, interruption, wrong target, verification failure, and concurrent requests. Physical acceptance must verify persistence after USB power cycling and replay using USB power without a computer.
- There was no firmware or test-suite prior art. The first automated tests now exercise the USB serial/STK500v1 protocol boundary with a simulated ISP target; physical USB enumeration and a real target programming cycle remain hardware acceptance.

## Out of Scope

- Programming targets other than a socketed ATtiny85 DIP-8.
- UPDI or other non-ISP programming protocols.
- A header for programming targets on external boards.
- A custom desktop, browser, or command-line host application.
- Wi-Fi or other wireless functionality.
- Reverse-insertion sensing, an electrical power interlock, or a dedicated reverse-orientation warning LED.
- A fabricated PCB; version one is assembled on perfboard.
- A 3D enclosure in this phase.

## Further Notes

- The selected SuperMini layout is a reference, not a standardized mechanical footprint. Confirm the purchased module's pin labels, spacing, dimensions, and USB orientation before building.
- The PTC only provides general socket-supply overcurrent protection. It must not be described as protecting against a reversed ATtiny85 or signal-pin damage.
- The firmware now implements STK500v1 synchronization, sign-on, programmer parameters, programming-mode control, ATtiny85 signature reads, chip erase, and flash page reads/writes. Native protocol tests exercise these operations with a simulated target. Physical USB enumeration and a real erase/write/verify cycle remain hardware acceptance; explicit fuse/lock-bit operations remain future work.
