# ATtiny ISP Programmer

This context covers the small programmer device, its socketed microcontroller target, and the interface used to program that target.

## Language

**Programmer**:
The ESP32-C3-based device that communicates with a host computer and programs an AVR target.
_Avoid_: Adapter

**Target**:
The ATtiny85 device being programmed by the **Programmer**.
_Avoid_: Host, programmer chip

**Socketed target**:
The **Target** inserted into the programmer's removable 8-pin DIP socket.
_Avoid_: Onboard MCU

**Saved image**:
The verified ATtiny85 flash contents retained by the **Programmer** for programming another **Target** without a computer.
_Avoid_: Backup firmware, ESP32 firmware

**AVR ISP**:
The serial programming interface used by classic AVR devices, with RESET, MOSI, MISO, and SCK signals.
_Avoid_: UPDI

**STK500v1**:
The serial command protocol used by avrdude to control an ISP programmer.
_Avoid_: Custom serial protocol

**SuperMini**:
The ESP32-C3 development module permanently mounted on the programmer. The term refers to the chosen common 16-pin reference layout, not a guaranteed mechanical standard across all clones.
_Avoid_: Target
