// Sound engine.
//
// The sample timer interrupt plays samples from a short ring buffer and steps
// the matrix. A high-priority task fills the buffer. If the task ever stops,
// the output holds still, which is silent.
#pragma once

#include <stdint.h>

// Fixed-point sound settings. Q15: 32768 = 1.0. Q12: 4096 = 1.0.
struct SoundSettings {
  int32_t volumeQ15;
  int32_t wave;  // 0 to WAVE_COUNT - 1
  int32_t filterQ12;
  int32_t vibratoQ15;
  int32_t echoMixQ15;
  int32_t echoFeedbackQ15;
};

struct AudioStats {
  uint32_t underruns;        // samples missing from the ring buffer
  uint32_t lateTicks;        // sample timer gaps above 1.5 periods
  uint32_t maxGapCycles;     // nominal: 8192 at 160 MHz
  uint32_t maxIsrCycles;     // excludes interrupt entry and exit
  uint32_t maxRenderCycles;  // per block, includes interrupts
};

// Holds the output constantly high. Call first in setup().
bool audioHoldHigh();

// Starts the timer, the matrix, the fade to 50 % and then the sound.
bool audioBegin();

void audioSet(const SoundSettings& settings);

uint8_t audioSoundingNotes();  // notes whose button is held and sounding

#if TEST_MODE
AudioStats audioTakeStats();  // also resets them
void audioMuteNotes(bool mute);
// Square wave that bypasses the volume Knob. level: 0 to 1 of full-scale PWM.
void audioTestSquare(uint8_t note, float level);
#endif
