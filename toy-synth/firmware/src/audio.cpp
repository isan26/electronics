// Sound engine: see audio.h for an overview.
#include "audio.h"

#include <Arduino.h>
#include <math.h>

#include "config.h"
#include "driver/timer.h"
#include "esp_intr_alloc.h"
#include "esp_task_wdt.h"
#include "matrix.h"
#include "pwm_out.h"

namespace {

// ---- Constants derived from config.h ---------------------------------------

constexpr uint32_t TABLE_BITS = 9;
constexpr uint32_t TABLE_SIZE = 1u << TABLE_BITS;
constexpr int32_t ENV_MAX = 1 << 24;
constexpr int32_t ATTACK_STEP = ENV_MAX / msToSamples(ATTACK_MS);
constexpr int32_t RELEASE_STEP = ENV_MAX / msToSamples(RELEASE_MS);
constexpr uint32_t MAX_HOLD_BLOCKS =
    msToSamples(MAX_NOTE_HOLD_MS) / BLOCK_SAMPLES;
constexpr uint32_t ECHO_SAMPLES = msToSamples(ECHO_MS);
constexpr int32_t VOICE_GAIN_Q12 = static_cast<int32_t>(VOICE_GAIN * 4096);
constexpr int32_t MAX_VOLUME_Q15 = static_cast<int32_t>(MAX_VOLUME * 32767);
constexpr int32_t START_VOLUME_Q15 =
    static_cast<int32_t>(START_VOLUME * 32767);
constexpr int32_t FADE_SAMPLES = msToSamples(BIAS_FADE_MS);
constexpr int32_t RAMP_BLOCKS = msToSamples(VOLUME_RAMP_MS) / BLOCK_SAMPLES;
constexpr uint32_t LFO_STEP = static_cast<uint32_t>(
    VIBRATO_HZ * BLOCK_SAMPLES / SAMPLE_RATE_HZ * 4294967296.0f);

static_assert((RING_SAMPLES & (RING_SAMPLES - 1)) == 0,
              "RING_SAMPLES must be a power of two");
static_assert(RING_SAMPLES % BLOCK_SAMPLES == 0,
              "RING_SAMPLES must be a multiple of BLOCK_SAMPLES");

// ---- State -----------------------------------------------------------------

struct Voice {
  uint32_t phase;
  uint32_t step;
  int32_t env;  // 0 to ENV_MAX
  uint32_t heldBlocks;
};

int16_t waveTable[WAVE_COUNT][TABLE_SIZE + 1];  // +1 for interpolation
int16_t echoLine[ECHO_SAMPLES];                 // stores samples / 4
Voice voices[NOTE_COUNT];
int32_t mix[BLOCK_SAMPLES];

// The interrupt advances readPos, the audio task advances writePos.
volatile uint16_t ring[RING_SAMPLES];
volatile uint32_t readPos = 0;
volatile uint32_t writePos = 0;
TaskHandle_t audioTask = nullptr;

// Written by loop(), read by the audio task. Each value is one aligned word.
volatile int32_t targetVolume = 0;
volatile int32_t targetWave = 0;
volatile int32_t targetFilter = 2048;
volatile int32_t targetVibrato = 0;
volatile int32_t targetEchoMix = 0;
volatile int32_t targetEchoFeedback = 0;

volatile uint8_t soundingNotes = 0;

#if TEST_MODE
volatile uint32_t statUnderruns = 0;
volatile uint32_t statLate = 0;
volatile uint32_t statMaxGap = 0;
volatile uint32_t statMaxIsr = 0;
volatile uint32_t statMaxRender = 0;
volatile bool notesMuted = false;
volatile uint8_t squareNote = 0;
volatile int32_t squareTarget = 0;  // Q15
#endif

// ---- Helpers ---------------------------------------------------------------

inline int32_t lookup(const int16_t* table, uint32_t phase) {
  const uint32_t i = phase >> (32 - TABLE_BITS);
  const int32_t frac = (phase >> (32 - TABLE_BITS - 15)) & 0x7FFF;
  const int32_t a = table[i];
  return a + (((table[i + 1] - a) * frac) >> 15);
}

inline int32_t clampTo(int32_t x, int32_t limit) {
  return x > limit ? limit : (x < -limit ? -limit : x);
}

// y = x - 4/27 x^3: nearly linear for quiet sound, and levels off smoothly at
// 1.0 for an input of 1.5 or more. Input and output are Q15.
inline int32_t softClip(int32_t x) {
  x = clampTo(x, 49152);
  const int32_t quarter = x >> 2;
  const int32_t square = (quarter * quarter) >> 15;
  const int32_t cube = (square * x) >> 15;
  return clampTo(x - ((cube * 77672) >> 15), 32767);
}

inline int32_t approach(int32_t current, int32_t target) {
  return current + ((target - current) >> 3);
}

// Floats are fine here: this runs once, before any sound.
void buildTables() {
  static float work[TABLE_SIZE];
  for (int w = 0; w < WAVE_COUNT; w++) {
    float peak = 0.0f;
    for (uint32_t i = 0; i < TABLE_SIZE; i++) {
      float sum = 0.0f;
      for (int k = 1; k <= MAX_HARMONIC; k++) {
        const bool odd = (k & 1) != 0;
        float level = 0.0f;
        if (w == 0) {
          level = (k == 1) ? 1.0f : 0.0f;
        } else if (w == 1) {
          level = odd ? ((k & 2) ? -1.0f : 1.0f) / (k * k) : 0.0f;
        } else if (w == 2) {
          level = odd ? 1.0f / k : 0.0f;
        } else {
          level = 1.0f / k;
        }
        if (level == 0.0f) {
          continue;
        }
        if (w >= 2) {
          // Reduces the ripple caused by the limited number of harmonics.
          const float x = static_cast<float>(M_PI) * k / (MAX_HARMONIC + 1);
          level *= sinf(x) / x;
        }
        sum += level *
               sinf(2.0f * static_cast<float>(M_PI) * k * i / TABLE_SIZE);
      }
      work[i] = sum;
      if (fabsf(sum) > peak) {
        peak = fabsf(sum);
      }
    }
    const float scale = 32767.0f * WAVE_LEVEL[w] / peak;
    for (uint32_t i = 0; i < TABLE_SIZE; i++) {
      waveTable[w][i] = static_cast<int16_t>(lrintf(work[i] * scale));
    }
    waveTable[w][TABLE_SIZE] = waveTable[w][0];
  }
}

// ---- Rendering (audio task only, no floats) --------------------------------

void renderVoices(int32_t vibrato) {
  static uint32_t lfoPhase = 0;
  static int32_t wave = 0;

  const int16_t* oldTable = waveTable[wave];
  wave = targetWave;
  const int16_t* newTable = waveTable[wave];

  lfoPhase += LFO_STEP;
  const int32_t bend = (lookup(waveTable[0], lfoPhase) * vibrato) >> 15;

  uint8_t buttons = matrixActiveNotes();
#if TEST_MODE
  if (notesMuted) {
    buttons = 0;
  }
#endif

  uint8_t sounding = 0;
  for (int n = 0; n < NOTE_COUNT; n++) {
    Voice& v = voices[n];
    bool gate = (buttons >> n) & 1;
    if (!gate) {
      v.heldBlocks = 0;
    } else if (v.heldBlocks >= MAX_HOLD_BLOCKS) {
      gate = false;  // stuck button: silent until it is released
    } else {
      v.heldBlocks++;
    }
    if (gate) {
      sounding |= static_cast<uint8_t>(1u << n);
    }
    if (v.env == 0) {
      if (!gate) {
        continue;
      }
      v.phase = 0;  // every waveform starts at zero
    }

    const uint32_t step =
        v.step + static_cast<int32_t>((static_cast<int64_t>(v.step) * bend) >>
                                      15);
    uint32_t phase = v.phase;
    int32_t env = v.env;
    for (uint32_t i = 0; i < BLOCK_SAMPLES; i++) {
      if (gate) {
        env += ATTACK_STEP;
        if (env > ENV_MAX) env = ENV_MAX;
      } else {
        env -= RELEASE_STEP;
        if (env < 0) env = 0;
      }
      int32_t s = lookup(newTable, phase);
      if (newTable != oldTable) {
        // Crossfade over one block so that changing waveform does not click.
        const int32_t old = lookup(oldTable, phase);
        s = old + ((s - old) * static_cast<int32_t>(i)) /
                      static_cast<int32_t>(BLOCK_SAMPLES);
      }
      const int32_t e = env >> 9;
      const int32_t amp = (e * e) >> 15;  // squared: smooth near silence
      mix[i] += (s * amp) >> 15;
      phase += step;
    }
    v.phase = phase;
    v.env = env;
  }
  soundingNotes = sounding;
}

// Volume allowed during startup: silent, then low, then rising to the limit.
int32_t startupVolumeLimit(bool fading) {
  static int32_t rampBlock = 0;
  if (fading) {
    return 0;
  }
  if (rampBlock >= RAMP_BLOCKS) {
    return MAX_VOLUME_Q15;
  }
  rampBlock++;
  return START_VOLUME_Q15 +
         (MAX_VOLUME_Q15 - START_VOLUME_Q15) * rampBlock / RAMP_BLOCKS;
}

void renderBlock(volatile uint16_t* out) {
  static int32_t volume = 0;
  static int32_t filter = 2048;
  static int32_t vibrato = 0;
  static int32_t echoMix = 0;
  static int32_t echoFeedback = 0;
  static int32_t low1 = 0;
  static int32_t low2 = 0;
  static uint32_t echoPos = 0;
  static int32_t fadeLeft = FADE_SAMPLES;
  static int32_t error = 0;

  filter = approach(filter, targetFilter);
  vibrato = approach(vibrato, targetVibrato);
  echoMix = approach(echoMix, targetEchoMix);
  echoFeedback = approach(echoFeedback, targetEchoFeedback);

  const int32_t limit = startupVolumeLimit(fadeLeft > 0);
  int32_t wanted = targetVolume;
  if (wanted > limit) wanted = limit;
  if (wanted < 0) wanted = 0;
  const int32_t oldVolume = volume;
  volume = approach(volume, wanted);
  const int32_t volumeChange = volume - oldVolume;

  for (uint32_t i = 0; i < BLOCK_SAMPLES; i++) {
    mix[i] = 0;
  }
  renderVoices(vibrato);

  for (uint32_t i = 0; i < BLOCK_SAMPLES; i++) {
    // Q15 with headroom: 8 notes can reach about 3.2.
    const int32_t x = (mix[i] * VOICE_GAIN_Q12) >> 12;

    // Two one-pole low-pass filters. A coefficient from 0 to 1 is always
    // stable and never boosts the sound.
    low1 += ((x - low1) * filter) >> 12;
    low2 += ((low1 - low2) * filter) >> 12;

    const int32_t delayed = echoLine[echoPos];
    echoLine[echoPos] = static_cast<int16_t>(clampTo(
        (low2 >> 2) + ((delayed * echoFeedback) >> 15), 32767));
    if (++echoPos >= ECHO_SAMPLES) echoPos = 0;

    int32_t y = softClip(low2 + ((delayed * echoMix) >> 13));
    if (y > -24 && y < 24) y = 0;  // rounding residue: keep silence silent

    const int32_t gain =
        oldVolume + (volumeChange * static_cast<int32_t>(i + 1)) /
                        static_cast<int32_t>(BLOCK_SAMPLES);
    int32_t sample = (y * gain) >> 15;

#if TEST_MODE
    static int32_t squareLevel = 0;
    static uint32_t squarePhase = 0;
    const int32_t squareGoal = squareTarget;
    if (squareLevel != squareGoal) {  // about 0.3 s to full level
      squareLevel += clampTo(squareGoal - squareLevel, 5);
    }
    if (squareLevel != 0 && fadeLeft == 0) {
      squarePhase += voices[squareNote].step;
      sample = (squarePhase >> 31) ? -squareLevel : squareLevel;
    }
#endif

    // 16 to 10 bits. The rounding error is carried to the next sample.
    const int32_t fine = sample + error;
    int32_t level = fine >> 6;
    error = fine - level * 64;
    if (level > 511) level = 511;
    if (level < -512) level = -512;

    int32_t bias = 0;
    if (fadeLeft > 0) {
      bias = (PWM_FULL_ON - PWM_MID) * fadeLeft / FADE_SAMPLES;
      fadeLeft--;
    }
    out[i] = static_cast<uint16_t>(PWM_MID + bias + level);
  }
}

void audioTaskMain(void*) {
  esp_task_wdt_add(nullptr);
  for (;;) {
    ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(100));
    esp_task_wdt_reset();
    while (writePos - readPos <= RING_SAMPLES - BLOCK_SAMPLES) {
#if TEST_MODE
      const uint32_t start = ESP.getCycleCount();
#endif
      const uint32_t pos = writePos;
      renderBlock(&ring[pos & (RING_SAMPLES - 1)]);
      writePos = pos + BLOCK_SAMPLES;
#if TEST_MODE
      const uint32_t used = ESP.getCycleCount() - start;
      if (used > statMaxRender) statMaxRender = used;
#endif
    }
  }
}

// ---- Sample timer interrupt ------------------------------------------------

bool IRAM_ATTR onSampleTimer(void*) {
#if TEST_MODE
  static uint32_t lastStart = 0;
  const uint32_t start = ESP.getCycleCount();
  if (lastStart != 0) {
    const uint32_t gap = start - lastStart;
    if (gap > statMaxGap) statMaxGap = gap;
    if (gap > 12288) statLate = statLate + 1;
  }
  lastStart = start;
#endif

  BaseType_t woken = pdFALSE;
  const uint32_t pos = readPos;
  if (pos != writePos) {
    pwmOutWrite(ring[pos & (RING_SAMPLES - 1)]);
    readPos = pos + 1;
    if (((pos + 1) & (BLOCK_SAMPLES - 1)) == 0) {
      vTaskNotifyGiveFromISR(audioTask, &woken);
    }
  }
#if TEST_MODE
  else {
    statUnderruns = statUnderruns + 1;
  }
#endif
  // With an empty buffer the last duty is held. A steady level is silent.

  matrixTick();

#if TEST_MODE
  const uint32_t used = ESP.getCycleCount() - start;
  if (used > statMaxIsr) statMaxIsr = used;
#endif
  return woken == pdTRUE;
}

bool startSampleTimer() {
  timer_config_t cfg = {};
  cfg.alarm_en = TIMER_ALARM_EN;
  cfg.counter_en = TIMER_PAUSE;
  cfg.intr_type = TIMER_INTR_LEVEL;
  cfg.counter_dir = TIMER_COUNT_UP;
  cfg.auto_reload = TIMER_AUTORELOAD_EN;
  cfg.divider = SAMPLE_TIMER_DIVIDER;
  cfg.clk_src = TIMER_SRC_CLK_APB;

  return timer_init(TIMER_GROUP_0, TIMER_0, &cfg) == ESP_OK &&
         timer_set_counter_value(TIMER_GROUP_0, TIMER_0, 0) == ESP_OK &&
         timer_set_alarm_value(TIMER_GROUP_0, TIMER_0, SAMPLE_TIMER_TICKS) ==
             ESP_OK &&
         timer_isr_callback_add(TIMER_GROUP_0, TIMER_0, onSampleTimer, nullptr,
                                ESP_INTR_FLAG_LEVEL3) == ESP_OK &&
         timer_start(TIMER_GROUP_0, TIMER_0) == ESP_OK;
}

}  // namespace

bool audioHoldHigh() {
  return pwmOutBegin(PIN_AUDIO, PWM_HZ, PWM_BITS, PWM_FULL_ON);
}

bool audioBegin() {
  buildTables();
  for (int n = 0; n < NOTE_COUNT; n++) {
    voices[n].step =
        static_cast<uint32_t>(NOTE_HZ[n] / SAMPLE_RATE_HZ * 4294967296.0f);
  }
  for (uint32_t i = 0; i < RING_SAMPLES; i++) {
    ring[i] = PWM_FULL_ON;
  }
  writePos = RING_SAMPLES;

  matrixBegin();
  if (xTaskCreate(audioTaskMain, "audio", 4096, nullptr, 20, &audioTask) !=
      pdPASS) {
    return false;
  }
  return startSampleTimer();
}

void audioSet(const SoundSettings& s) {
  targetVolume = s.volumeQ15;
  targetWave =
      s.wave < 0 ? 0 : (s.wave >= WAVE_COUNT ? WAVE_COUNT - 1 : s.wave);
  targetFilter = s.filterQ12;
  targetVibrato = s.vibratoQ15;
  targetEchoMix = s.echoMixQ15;
  targetEchoFeedback = s.echoFeedbackQ15;
}

uint8_t audioSoundingNotes() { return soundingNotes; }

#if TEST_MODE
AudioStats audioTakeStats() {
  AudioStats s;
  s.underruns = statUnderruns;
  s.lateTicks = statLate;
  s.maxGapCycles = statMaxGap;
  s.maxIsrCycles = statMaxIsr;
  s.maxRenderCycles = statMaxRender;
  statUnderruns = 0;
  statLate = 0;
  statMaxGap = 0;
  statMaxIsr = 0;
  statMaxRender = 0;
  return s;
}

void audioMuteNotes(bool mute) { notesMuted = mute; }

void audioTestSquare(uint8_t note, float level) {
  if (note < NOTE_COUNT) {
    squareNote = note;
  }
  if (level < 0.0f) level = 0.0f;
  if (level > 1.0f) level = 1.0f;
  squareTarget = static_cast<int32_t>(level * 32767.0f);
}
#endif
