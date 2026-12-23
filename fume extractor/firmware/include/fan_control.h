#ifndef FAN_CONTROL_H
#define FAN_CONTROL_H

#include <stdbool.h>
#include <stdint.h>

/* Speed Dial readings are 10-bit ADC counts (0..1023). Duty is 0..255. */
#define FAN_ADC_OFF_BELOW   31u  /* < ~3 %: Off Zone once running */
#define FAN_ADC_ON_ABOVE    51u  /* > ~5 %: leaves Off Zone */
#define FAN_ADC_FULL_FROM  993u  /* >= ~97 %: Full Zone */
#define FAN_DUTY_MIN       128u  /* Minimum Running Duty (50 %) */
#define FAN_DUTY_FULL      255u

/* Maps a Speed Dial reading to a target duty. *running holds the hysteresis state. */
static inline uint8_t fan_target_duty(uint16_t adc, bool *running)
{
    if (*running) {
        if (adc < FAN_ADC_OFF_BELOW) {
            *running = false;
        }
    } else if (adc > FAN_ADC_ON_ABOVE) {
        *running = true;
    }

    if (!*running) {
        return 0;
    }
    if (adc >= FAN_ADC_FULL_FROM) {
        return FAN_DUTY_FULL;
    }
    if (adc <= FAN_ADC_ON_ABOVE) {
        return FAN_DUTY_MIN;
    }
    return (uint8_t)(FAN_DUTY_MIN +
                     (uint32_t)(adc - FAN_ADC_ON_ABOVE) * (FAN_DUTY_FULL - FAN_DUTY_MIN) /
                         (FAN_ADC_FULL_FROM - FAN_ADC_ON_ABOVE));
}

/* Moves duty one step toward target; a target of 0 cuts off instantly. */
static inline uint8_t fan_ramp_step(uint8_t current, uint8_t target)
{
    if (target == 0) {
        return 0;
    }
    if (current < target) {
        return (uint8_t)(current + 1);
    }
    if (current > target) {
        return (uint8_t)(current - 1);
    }
    return current;
}

#endif
