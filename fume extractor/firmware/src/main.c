/*
 * Fume extractor fan speed control for ATtiny85 @ 8 MHz internal.
 *
 * PB4 (ADC2, pin 3): Speed Dial wiper
 * PB1 (OC0B, pin 6): PWM to IRF3708 gate, ~31.25 kHz
 */
#include <avr/io.h>
#include <util/delay.h>

#include "fan_control.h"

#define SAMPLES 16u

static void pwm_init(void)
{
    DDRB |= _BV(PB1);
    PORTB &= ~_BV(PB1);
    /* Fast PWM, TOP=0xFF, no prescaler: 8 MHz / 256 = 31.25 kHz */
    TCCR0A = _BV(WGM01) | _BV(WGM00);
    TCCR0B = _BV(CS00);
}

static void pwm_write(uint8_t duty)
{
    /* Fast PWM can't reach a true 0 % or 100 %, so drive the pin directly. */
    if (duty == 0) {
        TCCR0A &= ~_BV(COM0B1);
        PORTB &= ~_BV(PB1);
    } else if (duty == FAN_DUTY_FULL) {
        TCCR0A &= ~_BV(COM0B1);
        PORTB |= _BV(PB1);
    } else {
        OCR0B = duty;
        TCCR0A |= _BV(COM0B1);
    }
}

static void adc_init(void)
{
    ADMUX = _BV(MUX1);                           /* VCC reference, ADC2 (PB4) */
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1); /* 8 MHz / 64 = 125 kHz */
    DIDR0 = _BV(ADC2D);
}

static uint16_t adc_read_averaged(void)
{
    uint16_t sum = 0;
    for (uint8_t i = 0; i < SAMPLES; i++) {
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {
        }
        sum += ADC;
    }
    return sum / SAMPLES;
}

int main(void)
{
    bool running = false;
    uint8_t duty = 0;

    pwm_init();
    adc_init();

    for (;;) {
        /* 16 conversions take ~1.7 ms; with the delay each ramp step is ~2 ms,
         * so a full 0 -> 100 % sweep takes ~0.5 s. */
        uint8_t target = fan_target_duty(adc_read_averaged(), &running);
        duty = fan_ramp_step(duty, target);
        pwm_write(duty);
        _delay_us(300);
    }
}
