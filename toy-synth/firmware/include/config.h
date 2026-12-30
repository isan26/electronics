// All pins and tunable values. UNTESTED on hardware.
// Pins must match hardware/circuit.md, section 1.
#pragma once

#include <stdint.h>

// ---- Build options ---------------------------------------------------------

// 1 = USB serial test commands. Set by the PlatformIO environment.
#ifndef TEST_MODE
#define TEST_MODE 0
#endif

// Set to 1 only after fitting all eight 1N4148 diodes (circuit.md, section 2).
#ifndef HAS_NOTE_DIODES
#define HAS_NOTE_DIODES 0
#endif

// ---- Pins ------------------------------------------------------------------

constexpr uint8_t PIN_POT_VOL = 0;
constexpr uint8_t PIN_POT_WAVE = 1;
constexpr uint8_t PIN_AUDIO = 2;  // strapping pin, pulled high by R1
constexpr uint8_t PIN_POT_FILT = 3;
constexpr uint8_t PIN_POT_FX = 4;
constexpr uint8_t PIN_COL[4] = {5, 6, 7, 10};
constexpr uint8_t PIN_LED_SEL = 8;  // strapping pin
// GPIO9 is the BOOT button: never use it.
constexpr uint8_t PIN_ROW_A = 20;
constexpr uint8_t PIN_ROW_B = 21;

// ---- Knobs -----------------------------------------------------------------

enum class Taper : uint8_t {
  Linear,     // usually marked B
  Log,        // usually marked A
  ReverseLog  // usually marked C
};

struct KnobConfig {
  const char* name;
  uint8_t pin;
  uint16_t minMv;  // mV at one end, plus a small margin
  uint16_t maxMv;  // mV at the other end, minus a small margin
  bool reversed;   // true if the Knob works backwards
  Taper taper;
};

// Defaults come from the nominal resistor values. Calibrate: see README.md.
constexpr KnobConfig KNOBS[4] = {
    {"volume", PIN_POT_VOL, 40, 2360, false, Taper::Linear},
    {"waveform", PIN_POT_WAVE, 40, 2330, false, Taper::Linear},
    {"filter", PIN_POT_FILT, 40, 2330, false, Taper::Linear},
    {"effect", PIN_POT_FX, 40, 2380, false, Taper::Linear},
};

constexpr uint32_t KNOB_READ_INTERVAL_MS = 4;  // one Knob per interval
constexpr float KNOB_SMOOTHING = 0.25f;        // 0 to 1, lower = smoother
constexpr float LOG_POT_MIDPOINT = 0.15f;      // log pot output at half a turn
constexpr float WAVE_HYSTERESIS = 0.03f;       // fraction of the full turn
constexpr float FX_CENTER_ZONE = 0.08f;        // off zone each side of center

// ---- Audio timing ----------------------------------------------------------

constexpr uint32_t PWM_HZ = 78125;  // 80 MHz / 1024
constexpr uint32_t PWM_BITS = 10;
constexpr int32_t PWM_MID = 512;       // 50 %
constexpr int32_t PWM_FULL_ON = 1024;  // constantly high

// 40 MHz / 2048: exactly one sample per 4 PWM periods.
constexpr uint32_t SAMPLE_TIMER_DIVIDER = 2;
constexpr uint32_t SAMPLE_TIMER_TICKS = 2048;
constexpr float SAMPLE_RATE_HZ = 19531.25f;

constexpr uint32_t BLOCK_SAMPLES = 64;  // 3.3 ms
constexpr uint32_t RING_SAMPLES = 128;  // 6.6 ms, must be a power of two

constexpr uint32_t msToSamples(uint32_t ms) {
  return static_cast<uint32_t>(ms * SAMPLE_RATE_HZ / 1000.0f);
}

// ---- Sound -----------------------------------------------------------------

constexpr int NOTE_COUNT = 8;

// C5 to C6 suits a 50 mm speaker and the roughly 5 kHz filter.
// Order: C, D, E, F, G, A, B, high C.
constexpr float NOTE_HZ[NOTE_COUNT] = {523.25f, 587.33f, 659.26f, 698.46f,
                                       783.99f, 880.00f, 987.77f, 1046.50f};
constexpr int MAX_HARMONIC = 8;  // of each waveform
static_assert(NOTE_HZ[NOTE_COUNT - 1] * MAX_HARMONIC * 1.05f <
                  SAMPLE_RATE_HZ / 2,
              "Highest note would alias: lower it or MAX_HARMONIC");

constexpr int WAVE_COUNT = 4;  // sine, triangle, square, sawtooth
// Peak level, 0 to 1. Richer waves sound louder, so they are turned down.
constexpr float WAVE_LEVEL[WAVE_COUNT] = {1.0f, 1.0f, 0.6f, 0.7f};

constexpr float VOICE_GAIN = 0.40f;  // one note, as a fraction of full scale
constexpr uint32_t ATTACK_MS = 6;
constexpr uint32_t RELEASE_MS = 150;
constexpr uint32_t MAX_NOTE_HOLD_MS = 30000;  // then a stuck note fades out

constexpr float FILTER_MIN_HZ = 600.0f;
constexpr float FILTER_MAX_HZ = 7000.0f;

constexpr float VIBRATO_HZ = 5.5f;
constexpr float VIBRATO_MAX_DEPTH = 0.02f;  // 0.02 = about 35 cents each way

constexpr uint32_t ECHO_MS = 300;        // uses about 39 bytes of RAM per ms
constexpr float ECHO_MAX_MIX = 0.60f;    // level of the first repeat
constexpr float ECHO_MAX_FEEDBACK = 0.50f;  // must stay below 1
static_assert(ECHO_MAX_FEEDBACK < 0.9f, "Echo would not die away");

// ---- Safety ----------------------------------------------------------------

// Loudest output in normal play, as a fraction of full-scale PWM.
// Raise it only after the loudness check in circuit.md, section 9, passes.
constexpr float MAX_VOLUME = 0.60f;
constexpr float START_VOLUME = 0.03f;
static_assert(MAX_VOLUME <= 1.0f && START_VOLUME <= MAX_VOLUME,
              "Check the volume limits");

constexpr uint32_t BIAS_FADE_MS = 200;     // constantly high to 50 %
constexpr uint32_t VOLUME_RAMP_MS = 2000;  // START_VOLUME to the Knob position
constexpr uint32_t WATCHDOG_S = 3;

// ---- Matrix and LEDs -------------------------------------------------------

// The matrix advances once per audio sample (51.2 us):
// 18 + 18 LED ticks and 4 reading ticks = 40 ticks = 2.05 ms per frame.
constexpr uint8_t LED_BANK_TICKS = 18;
constexpr uint8_t PRESS_FRAMES = 2;    // about 4 ms
constexpr uint8_t RELEASE_FRAMES = 6;  // about 12 ms

constexpr uint8_t LED_FULL = LED_BANK_TICKS * 4;  // brightness range: 0 to 72
constexpr uint8_t LED_IDLE_PEAK = 24;
constexpr uint32_t LED_UPDATE_MS = 20;
constexpr uint8_t LED_FADE_STEP = 6;  // per update: about 240 ms from full
constexpr uint32_t IDLE_AFTER_MS = 8000;
constexpr uint32_t IDLE_PERIOD_MS = 8000;  // one slow wave

// ---- Test mode -------------------------------------------------------------

constexpr uint32_t TEST_LOUD_TIMEOUT_MS = 5UL * 60UL * 1000UL;
constexpr uint32_t TEST_MAXLOAD_TIMEOUT_MS = 35UL * 60UL * 1000UL;
