# Fume Extractor Firmware

ATtiny85 firmware that sets the fan speed from the Speed Dial (a potentiometer). See [GLOSSARY.md](../GLOSSARY.md) for terms.

## Behaviour

| Speed Dial travel | Duty |
| --- | --- |
| Off Zone: below 3 % (once running) | 0 %, fan off |
| Above 5 % (to start) | Minimum Running Duty, 50 % |
| 5 % – 97 % | linear 50 % → 100 % |
| Full Zone: 97 % and up | 100 % (pin held high) |

- The fan turns on above 5 % and off below 3 %. The 2 % hysteresis stops it chattering at the edge.
- Speed changes ramp at about 0.5 s for a full 0 → 100 % sweep. This limits inrush on USB and smooths out dial jitter.
- Turning the dial into the Off Zone cuts the motor instantly.
- PWM is about 31.25 kHz (Timer0 fast PWM on OC0B), which is above hearing range.

## Wiring

```
USB-C 5V ──┬──────────────┬───────────────┬──────────────┐
           │              │               │              │
         100nF       ATtiny85 pin 8     Speed Dial    LED + (5mm)
           │           (VCC)           10k pot end       │
GND ───────┤                              │            330Ω
           │                           wiper ──► pin 3   │
           │                           (PB4/ADC2)       GND
           │                           other end ──► GND
           │
           │         ┌──────────────┬────────┐
USB-C 5V ──┼─────────┤ Motor +      │        │
           │         │   (M)     1N5819    100nF
           │         │ Motor −      │ (cathode to +5V)
           │         └──────┬───────┴────────┘
           │                │
           │             Drain
           │  pin 6 ─100Ω─ Gate   IRF3708
           │  (PB1)    │
           │          10k
           │           │
GND ───────┴───────────┴── Source
                  ATtiny85 pin 4 (GND) to GND
```

| ATtiny85 pin | Signal | Connection |
| --- | --- | --- |
| 1 (PB5/RESET) | RESET | unconnected (or 10 kΩ pull-up to 5 V) |
| 3 (PB4/ADC2) | Speed Dial | pot wiper |
| 4 | GND | ground |
| 6 (PB1/OC0B) | PWM | 100 Ω to IRF3708 gate |
| 8 | VCC | 5 V, 100 nF to GND close to the pin |
| 2, 5, 7 | — | unconnected (pins 5 and 7 are ISP lines) |

### Parts

| Part | Value | Purpose |
| --- | --- | --- |
| U1 | ATtiny85 | controller |
| Q1 | IRF3708 N-MOSFET | low-side motor switch (logic level) |
| R1 | 100 Ω | gate resistor, limits ringing |
| R2 | 10 kΩ | gate pull-down, keeps motor off during reset/programming |
| D1 | 1N5819 Schottky | flyback diode across motor, cathode to +5 V |
| C1 | 100 nF | across motor terminals, brush noise |
| C2 | 100 nF | ATtiny85 decoupling |
| RV1 | 10 kΩ linear pot | Speed Dial |
| R3, LED1 | 330 Ω, 5 mm LED | power indicator, wired straight to 5 V |

A bulk capacitor (for example 100 µF) across 5 V/GND near the motor is also recommended.

## Build, test and flash

Run all commands from this `firmware/` directory.

```sh
./tests/run-native.sh   # host unit tests for the speed logic
pio run                 # builds .pio/build/attiny85/firmware.hex
```

Flash with the [ESP32 ATtiny programmer](../../attiny-esp32-programmer/docs/USER_GUIDE.md). Replace the port with yours. Set the fuses once per chip (8 MHz internal clock, CKDIV8 cleared):

```sh
avrdude -c stk500v1 -p t85 -P /dev/ttyACM1 -b 19200 \
  -U lfuse:w:0xE2:m -U hfuse:w:0xDD:m -U efuse:w:0xFF:m
avrdude -c stk500v1 -p t85 -P /dev/ttyACM1 -b 19200 \
  -U flash:w:.pio/build/attiny85/firmware.hex:i
```

If the fuses are not set, the chip runs at 1 MHz. The ramp then becomes about 8× slower, and PWM drops to about 3.9 kHz, which is audible.
