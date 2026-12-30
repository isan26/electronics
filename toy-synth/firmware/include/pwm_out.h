// PWM audio output.
#pragma once

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Starts PWM at the given duty. A duty of 2^bits means constantly high.
bool pwmOutBegin(int gpio, uint32_t hz, uint32_t bits, uint32_t duty);

// Sets the duty from the next PWM period. Safe in an interrupt.
void pwmOutWrite(uint32_t duty);

#ifdef __cplusplus
}
#endif
