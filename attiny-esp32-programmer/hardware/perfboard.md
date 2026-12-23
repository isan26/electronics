# Perfboard circuit

This guide describes a 2.54 mm isolated-pad perfboard build. Use a 50 x 70 mm board as a starting size, then dry-fit the actual SuperMini and socket before cutting or soldering. SuperMini boards are third-party clones, not a standardized mechanical footprint.

The editable [KiCad schematic](attiny85-programmer.kicad_sch) and [KiCad project](attiny85-programmer.kicad_pro) document this circuit. Keep the project symbol library and symbol table alongside the project. The schematic is for the perfboard build, not a verified PCB layout; its SuperMini pin numbers are schematic references and must be checked against the actual module.

## SuperMini reference

The reference is the common 16-pin Nologo ESP32-C3 Super Mini layout used by Espressif's Arduino core variant. With the USB-C connector at the top and the module viewed from above, the headers are:

| Position from USB edge | Left header (H1) | Right header (H2) |
| --- | --- | --- |
| 1 | GPIO5 | 5V |
| 2 | GPIO6 | GND |
| 3 | GPIO7 | 3V3 |
| 4 | GPIO8 | GPIO4 |
| 5 | GPIO9 | GPIO3 |
| 6 | GPIO10 | GPIO2 |
| 7 | GPIO20 | GPIO1 |
| 8 | GPIO21 | GPIO0 |

This reference layout is approximately 22.5 x 18 mm, with 2.54 mm pin pitch and 15.24 mm between header rows. These are reference dimensions only. Confirm the silkscreen, header order, row spacing, board outline, USB connector position, and 3V3 pin on the actual module before soldering. GPIO18/19 are used by native USB; GPIO2/8/9 are boot-strapping pins. The selected ISP and LED pins avoid them.

References: [Espressif Arduino core pin mapping](https://github.com/espressif/arduino-esp32/blob/master/variants/nologo_esp32c3_super_mini/pins_arduino.h), [Super Mini pinout and approximate dimensions](https://deepbluembedded.com/esp32-c3-pinout-super-mini-datasheet-schematic/).

## Electrical design

```text
U1 = ESP32-C3 SuperMini                 U2 = ATtiny85 DIP-8 socket

U1.3V3 ── F1 ── V_TARGET ─────────────── U2.8 VCC
                   ├── C1 100 nF ─────── GND
                   ├── R1 10 kΩ ──────── U2.1 RESET ── U1.GPIO7
                   └── R2 1 kΩ ── D1 ─── GND

U1.GPIO4 ─────────────────────────────── U2.5 MOSI/PB0
U1.GPIO5 ─────────────────────────────── U2.6 MISO/PB1
U1.GPIO6 ─────────────────────────────── U2.7 SCK/PB2
U1.GPIO3 ── R3 1 kΩ ── D2 ───────────── GND
U1.GPIO1 ── SW1 normally open button ───── GND
U1.GND ───────────────────────────────── U2.4 GND
```

D1 and D2 are LEDs: connect each anode toward its resistor and cathode toward GND. D1 indicates the fused target supply; D2 is the ISP activity indicator. C1 must sit close to U2 pins 8 and 4. The firmware bit-bangs the ISP signals using the project-specific GPIO mapping above; do not substitute the SuperMini's default Arduino SPI aliases.

Top view of the socket, notch at the top:

```text
            notch
       ┌───────────┐
 pin 1 │ RESET  VCC│ pin 8
 pin 2 │ PB3    PB2│ pin 7 (SCK)
 pin 3 │ PB4    PB1│ pin 6 (MISO)
 pin 4 │ GND    PB0│ pin 5 (MOSI)
       └───────────┘
```

Mark the pin-1 end on the perfboard. Pins 2 and 3 are not connected in version one.

F1 provides general overcurrent protection for the target VCC supply. It does not prevent reverse insertion or protect the signal GPIOs. Check the chip's notch against the board's pin-1 mark every time.

## Parts list

| Ref. | Part | Notes |
| --- | --- | --- |
| U1 | ESP32-C3 SuperMini, common 16-pin layout | Permanent mount using 2 x 8 straight header pins; verify the actual board first. |
| U2 | 8-pin DIP socket | Standard low-profile, 7.62 mm row spacing; target remains removable. |
| U3 | ATtiny85, DIP-8 | Socketed target; not soldered to the board. |
| F1 | Bourns MF-R010 or equivalent radial PTC | 100 mA hold, 200 mA trip, rated above 3.3 V; in series with target VCC. |
| R1 | 10 kΩ, 1/4 W resistor | RESET pull-up to V_TARGET. |
| R2, R3 | 1 kΩ, 1/4 W resistors | LED current limiters; about 1–1.5 mA for common red LEDs. |
| D1, D2 | Low-current LEDs | D1 power; D2 activity. |
| SW1 | Normally open momentary push button | GPIO1 to GND; firmware enables GPIO1's internal pull-up. |
| C1 | 100 nF ceramic, X7R, 10 V or higher | Target supply decoupling at the socket. |
| — | 2.54 mm isolated-pad perfboard, hookup wire | Use insulated wire links for signal and ground connections. |
| — | 2 × 8 straight male header pins | Solder through U1 and the perfboard for a permanent module mount. |

The PTC current rating is intentionally modest for the low-current target; confirm the selected part's data sheet and the SuperMini's 3V3 regulator before assembly. See the [Bourns MF-R series data sheet](https://www.bourns.com/docs/product-datasheets/mf-r.pdf).

## Placement and wiring

Orient the perfboard with the USB-C connector at the north edge. Put U1 near that edge with the connector facing outward. Put U2 south of U1, with its notch and pin-1 mark visible. Place F1 between U1's 3V3 pin and U2 pin 8, C1 beside U2 pins 8 and 4, and R1 near U2 pin 1. Place SW1 where it is accessible, and D1 and D2 where they remain visible after the later enclosure is designed. The layout below is conceptual, not to scale:

```text
             NORTH / USB-C EDGE
┌───────────────────────────────────────────┐
│       [ USB-C ]                            │
│       ┌───────────────┐       D1   D2      │
│       │ U1 SuperMini  │                    │
│       └───────────────┘                    │
│                 F1  C1  R1                 │
│                    pin-1 mark ▼            │
│                 ┌── notch ──┐              │
│                 │ U2 DIP-8  │              │
│                 └───────────┘              │
└───────────────────────────────────────────┘
             SOUTH
```

| SuperMini connection | Socket/component connection |
| --- | --- |
| H2 GPIO4 | U2 pin 5, MOSI/PB0 |
| H1 GPIO5 | U2 pin 6, MISO/PB1 |
| H1 GPIO6 | U2 pin 7, SCK/PB2 |
| H1 GPIO7 | U2 pin 1, RESET/PB5 |
| H2 GPIO3 | R3, then D2 anode |
| H2 GPIO1 | SW1, then H2 GND |
| H2 3V3 | F1 input |
| F1 output / V_TARGET | U2 pin 8, R1, C1, and R2 |
| R1 other end | U2 pin 1, RESET |
| R2 other end | D1 anode |
| H2 GND | U2 pin 4, C1 ground, D1 cathode, and D2 cathode |

Do not connect the SuperMini's USB data pins to the target. Use header pins soldered to both U1 and the perfboard; do not use a socket or female headers for U1.

## Pre-power and assembly checks

1. With USB disconnected and U3 removed, confirm there is no short between V_TARGET and GND and that F1 is in series with U2 pin 8.
2. Verify continuity from H2 GND to U2 pin 4, from U1 GPIO4/5/6/7 to the listed U2 pins, and about 10 kΩ from U2 pin 1 (RESET) to V_TARGET through R1.
3. Power U1 over USB with no target inserted and measure V_TARGET at U2 pin 8; it should be approximately 3.3 V. Confirm the power LED lights.
4. Confirm the actual SuperMini's header labels, pin order, dimensions, and USB orientation against the reference before soldering.
5. Disconnect USB before inserting U3, with its notch facing the marked pin-1 end. Disconnect USB again before removing it.

## Firmware interface

The firmware presents STK500v1 over native USB serial and supports ATtiny85
flash reads and writes. The GPIO1 button replays a saved verified image, with
the activity LED indicating progress and outcome; see the [user
guide](../docs/USER_GUIDE.md). The assembled prototype has connected over USB,
read the ATtiny85 signature, and written and verified a 124-byte test image.
Physical button replay and saved-image persistence still need validation.

The ISP backend uses a nominal 125 kHz clock for factory-clocked ATtiny85
targets. Chip erase clears lock bits and may erase EEPROM; the programmer does
not separately program fuses or lock bits.
