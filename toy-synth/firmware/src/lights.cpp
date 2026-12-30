#include "lights.h"

#include "audio.h"
#include "config.h"
#include "matrix.h"

namespace {

uint8_t brightness[NOTE_COUNT];
uint32_t lastUpdateMs = 0;
uint32_t lastNoteMs = 0;

// A wave of light that moves slowly along the notes.
uint8_t idleBrightness(uint32_t idleMs, int note) {
  const uint32_t offset = (NOTE_COUNT - note) * IDLE_PERIOD_MS / NOTE_COUNT;
  const uint32_t t = (idleMs + offset) % IDLE_PERIOD_MS;
  const uint32_t half = IDLE_PERIOD_MS / 2;
  const uint32_t rise = (t < half ? t : IDLE_PERIOD_MS - t) * 256 / half;
  return static_cast<uint8_t>((rise * rise * LED_IDLE_PEAK) >> 16);
}

}  // namespace

void lightsUpdate(uint32_t nowMs) {
  if (nowMs - lastUpdateMs < LED_UPDATE_MS) {
    return;
  }
  lastUpdateMs = nowMs;

  const uint8_t notes = audioSoundingNotes();
  if (notes != 0) {
    lastNoteMs = nowMs;
  }
  const uint32_t quietMs = nowMs - lastNoteMs;

  for (int n = 0; n < NOTE_COUNT; n++) {
    uint8_t target = 0;
    if ((notes >> n) & 1) {
      target = LED_FULL;
      brightness[n] = LED_FULL;  // respond at once
    } else if (quietMs > IDLE_AFTER_MS) {
      target = idleBrightness(quietMs - IDLE_AFTER_MS, n);
    }

    if (brightness[n] > target) {
      const uint8_t drop = brightness[n] - target;
      brightness[n] -= drop > LED_FADE_STEP ? LED_FADE_STEP : drop;
    } else if (brightness[n] < target) {
      brightness[n]++;  // the idle animation always fades in
    }
    matrixSetLed(n, brightness[n]);
  }
}
