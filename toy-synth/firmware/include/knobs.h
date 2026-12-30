// Reads the four Knobs and turns their positions into sound settings.
#pragma once

#include <stdint.h>

#include "audio.h"

constexpr int KNOB_COUNT = 4;

void knobsBegin();
void knobsUpdate(uint32_t nowMs);  // call often from loop()

float knobMillivolts(int knob);  // smoothed
float knobPosition(int knob);    // calibrated: 0 to 1, clockwise
const SoundSettings& knobSettings();
