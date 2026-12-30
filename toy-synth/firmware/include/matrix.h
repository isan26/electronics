// Note buttons and LEDs on the shared matrix pins (circuit.md, section 3).
#pragma once

#include <stdint.h>

// Sets all matrix pins to inputs. Call before the sample timer starts.
void matrixBegin();

// Advances the drive sequence by one step. Call only from the sample timer.
void matrixTick();

uint8_t matrixRawNotes();     // last reading, not debounced
uint8_t matrixActiveNotes();  // debounced, ambiguity rule applied

// brightness: 0 to LED_FULL.
void matrixSetLed(uint8_t note, uint8_t brightness);
