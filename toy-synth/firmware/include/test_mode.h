// Bring-up commands over USB serial. Only in the "bringup" build.
#pragma once

#include <stdint.h>

#if TEST_MODE
void testModeBegin();
void testModeUpdate(uint32_t nowMs);
bool testModeActive();
#endif
