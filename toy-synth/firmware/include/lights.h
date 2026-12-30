// LEDs that follow the notes, plus a slow idle animation.
#pragma once

#include <stdint.h>

void lightsUpdate(uint32_t nowMs);  // call often from loop()
