#include <avr/io.h>
#include <util/delay.h>

#define LED_PINS (_BV(PB0) | _BV(PB1) | _BV(PB2) | _BV(PB3) | _BV(PB4))

int main(void) {
    PORTB |= _BV(PB3);
    while (PINB & _BV(PB3)) {}
    while (!(PINB & _BV(PB3))) {}

    PORTB &= (uint8_t)~LED_PINS;
    DDRB |= LED_PINS;

    for (;;) {
        PORTB |= LED_PINS;
        _delay_ms(1000);
        PORTB &= (uint8_t)~LED_PINS;
        _delay_ms(1000);
    }
}
