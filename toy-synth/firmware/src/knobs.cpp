#include "knobs.h"

#include <Arduino.h>
#include <math.h>

#include "config.h"

namespace {

enum { VOLUME, WAVEFORM, FILTER, EFFECT };  // order of KNOBS in config.h

float smoothMv[KNOB_COUNT];
SoundSettings settings = {};
int nextKnob = 0;
uint32_t lastReadMs = 0;

float clamp01(float x) { return x < 0.0f ? 0.0f : (x > 1.0f ? 1.0f : x); }

// Converts the output of a log pot (0 to 1) to its rotation (0 to 1).
float undoLog(float x) {
  if (x < LOG_POT_MIDPOINT) {
    return 0.5f * x / LOG_POT_MIDPOINT;
  }
  return 0.5f + 0.5f * (x - LOG_POT_MIDPOINT) / (1.0f - LOG_POT_MIDPOINT);
}

int32_t toQ15(float x) { return static_cast<int32_t>(x * 32767.0f); }

int32_t selectWave(float position, int32_t current) {
  const float low =
      static_cast<float>(current) / WAVE_COUNT - WAVE_HYSTERESIS;
  const float high =
      static_cast<float>(current + 1) / WAVE_COUNT + WAVE_HYSTERESIS;
  if (position >= low && position <= high) {
    return current;
  }
  const int32_t wave = static_cast<int32_t>(position * WAVE_COUNT);
  return wave >= WAVE_COUNT ? WAVE_COUNT - 1 : wave;
}

void updateSettings() {
  const float volume = knobPosition(VOLUME);
  settings.volumeQ15 = toQ15(MAX_VOLUME * volume * volume);

  settings.wave = selectWave(knobPosition(WAVEFORM), settings.wave);

  const float cutoffHz = FILTER_MIN_HZ * powf(FILTER_MAX_HZ / FILTER_MIN_HZ,
                                              knobPosition(FILTER));
  settings.filterQ12 = static_cast<int32_t>(
      4096.0f * (1.0f - expf(-2.0f * static_cast<float>(M_PI) * cutoffHz /
                             SAMPLE_RATE_HZ)));

  // Center: off. Left: vibrato. Right: echo.
  const float side = 2.0f * knobPosition(EFFECT) - 1.0f;
  const float deadZone = 2.0f * FX_CENTER_ZONE;
  const float amount = clamp01((fabsf(side) - deadZone) / (1.0f - deadZone));
  const float vibrato = side < 0.0f ? amount : 0.0f;
  const float echo = side > 0.0f ? amount : 0.0f;
  settings.vibratoQ15 = toQ15(VIBRATO_MAX_DEPTH * vibrato);
  settings.echoMixQ15 = toQ15(ECHO_MAX_MIX * echo);
  settings.echoFeedbackQ15 = toQ15(ECHO_MAX_FEEDBACK * echo);

  audioSet(settings);
}

}  // namespace

void knobsBegin() {
  analogSetAttenuation(ADC_11db);
  for (int k = 0; k < KNOB_COUNT; k++) {
    uint32_t sum = 0;
    for (int i = 0; i < 8; i++) {
      sum += analogReadMilliVolts(KNOBS[k].pin);
    }
    smoothMv[k] = sum / 8.0f;
  }
  updateSettings();
}

void knobsUpdate(uint32_t nowMs) {
  if (nowMs - lastReadMs < KNOB_READ_INTERVAL_MS) {
    return;
  }
  lastReadMs = nowMs;

  const float mv = analogReadMilliVolts(KNOBS[nextKnob].pin);
  smoothMv[nextKnob] += (mv - smoothMv[nextKnob]) * KNOB_SMOOTHING;

  if (++nextKnob >= KNOB_COUNT) {
    nextKnob = 0;
    updateSettings();
  }
}

float knobMillivolts(int knob) { return smoothMv[knob]; }

float knobPosition(int knob) {
  const KnobConfig& cfg = KNOBS[knob];
  float x = clamp01((smoothMv[knob] - cfg.minMv) /
                    static_cast<float>(cfg.maxMv - cfg.minMv));
  if (cfg.reversed) {
    x = 1.0f - x;
  }
  switch (cfg.taper) {
    case Taper::Log:
      return undoLog(x);
    case Taper::ReverseLog:
      return 1.0f - undoLog(1.0f - x);
    case Taper::Linear:
    default:
      return x;
  }
}

const SoundSettings& knobSettings() { return settings; }
