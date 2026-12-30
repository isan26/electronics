#include "matrix.h"

#include <Arduino.h>

#include "config.h"
#include "driver/gpio.h"
#include "note_logic.h"
#include "soc/gpio_reg.h"

namespace {

constexpr uint32_t pinMask(uint8_t pin) { return 1UL << pin; }

constexpr uint32_t ROW_A = pinMask(PIN_ROW_A);
constexpr uint32_t ROW_B = pinMask(PIN_ROW_B);
constexpr uint32_t SEL = pinMask(PIN_LED_SEL);
constexpr uint32_t COLS = pinMask(PIN_COL[0]) | pinMask(PIN_COL[1]) |
                          pinMask(PIN_COL[2]) | pinMask(PIN_COL[3]);

// Steps within one frame.
constexpr uint8_t T_BANK2 = LED_BANK_TICKS;
constexpr uint8_t T_DISCHARGE = 2 * LED_BANK_TICKS;
constexpr uint8_t T_DRIVE_A = T_DISCHARGE + 1;
constexpr uint8_t T_READ_A = T_DISCHARGE + 2;
constexpr uint8_t T_DRIVE_B = T_DISCHARGE + 3;
constexpr uint8_t FRAME_TICKS = T_DISCHARGE + 4;  // ROW_B is read at step 0

volatile uint8_t ledBrightness[NOTE_COUNT];
volatile uint8_t rawNotes = 0;
volatile uint8_t activeNotes = 0;

// Used only by matrixTick().
NoteLogic noteLogic(PRESS_FRAMES, RELEASE_FRAMES, HAS_NOTE_DIODES != 0);
uint8_t onTicks[NOTE_COUNT];
uint8_t tick = 0;
uint8_t frame = 0;
uint8_t rowANotes = 0;

inline void setHigh(uint32_t mask) { REG_WRITE(GPIO_OUT_W1TS_REG, mask); }
inline void setLow(uint32_t mask) { REG_WRITE(GPIO_OUT_W1TC_REG, mask); }
inline void drive(uint32_t mask) { REG_WRITE(GPIO_ENABLE_W1TS_REG, mask); }
inline void release(uint32_t mask) { REG_WRITE(GPIO_ENABLE_W1TC_REG, mask); }

// Returns COL1 to COL4 in bits 0, 2, 4 and 6.
inline uint8_t readCols() {
  const uint32_t in = REG_READ(GPIO_IN_REG);
  uint8_t notes = 0;
  for (uint8_t c = 0; c < 4; c++) {
    if (in & pinMask(PIN_COL[c])) {
      notes |= static_cast<uint8_t>(1u << (2 * c));
    }
  }
  return notes;
}

// COLs whose LED should be lit now. offset: 0 = C, E, G, B; 1 = the others.
inline uint32_t litCols(uint8_t offset, uint8_t elapsed) {
  uint32_t mask = 0;
  for (uint8_t c = 0; c < 4; c++) {
    if (onTicks[2 * c + offset] > elapsed) {
      mask |= pinMask(PIN_COL[c]);
    }
  }
  return mask;
}

// Brightness has 4 sub-steps per tick, spread over 4 frames (122 Hz).
inline void prepareLeds() {
  static const uint8_t DITHER[4] = {0, 2, 1, 3};
  const uint8_t add = DITHER[frame++ & 3];
  for (uint8_t n = 0; n < NOTE_COUNT; n++) {
    onTicks[n] = static_cast<uint8_t>((ledBrightness[n] + add) >> 2);
  }
}

void configureInput(uint32_t mask, bool pullDown) {
  gpio_config_t cfg = {};
  cfg.pin_bit_mask = mask;
  cfg.mode = GPIO_MODE_INPUT;
  cfg.pull_up_en = GPIO_PULLUP_DISABLE;
  cfg.pull_down_en = pullDown ? GPIO_PULLDOWN_ENABLE : GPIO_PULLDOWN_DISABLE;
  cfg.intr_type = GPIO_INTR_DISABLE;
  gpio_config(&cfg);
}

}  // namespace

void matrixBegin() {
  // gpio_config() also disconnects UART0 from the ROW pins. The COL pull-downs
  // stay on: they are far too weak to matter while a COL is driven.
  configureInput(ROW_A | ROW_B | SEL, false);
  configureInput(COLS, true);
  setLow(ROW_A | ROW_B | SEL | COLS);
}

// In every step, pins are released before any other pin is driven.
void IRAM_ATTR matrixTick() {
  if (tick == 0) {
    // Finish reading ROW_B.
    const uint8_t rowBNotes = readCols();
    release(ROW_A | ROW_B);
    setLow(ROW_A | ROW_B);

    const uint8_t raw = static_cast<uint8_t>(rowANotes | (rowBNotes << 1));
    rawNotes = raw;
    activeNotes = noteLogic.update(raw);

    // Start C, E, G, B LEDs: LED_SEL low, COL high = on.
    prepareLeds();
    setLow(SEL | COLS);
    drive(SEL | COLS);
  }

  if (tick < T_BANK2) {
    const uint32_t lit = litCols(0, tick);
    setLow(COLS & ~lit);
    setHigh(lit);
  } else if (tick < T_DISCHARGE) {
    if (tick == T_BANK2) {
      // Start D, F, A, high C LEDs: LED_SEL high, COL low = on.
      release(SEL);
      setHigh(COLS | SEL);
      drive(SEL);
    }
    const uint32_t lit = litCols(1, tick - T_BANK2);
    setHigh(COLS & ~lit);
    setLow(lit);
  } else if (tick == T_DISCHARGE) {
    release(SEL);
    setLow(COLS);
  } else if (tick == T_DRIVE_A) {
    release(COLS);
    setHigh(ROW_A);
    drive(ROW_A);
  } else if (tick == T_READ_A) {
    rowANotes = readCols();
    release(ROW_A);
    setLow(ROW_A);
    drive(COLS);  // still set low: discharge again
  } else if (tick == T_DRIVE_B) {
    release(COLS);
    setHigh(ROW_B);
    drive(ROW_B);
  }

  if (++tick >= FRAME_TICKS) {
    tick = 0;
  }
}

uint8_t matrixRawNotes() { return rawNotes; }

uint8_t matrixActiveNotes() { return activeNotes; }

void matrixSetLed(uint8_t note, uint8_t brightness) {
  if (note < NOTE_COUNT) {
    ledBrightness[note] = brightness > LED_FULL ? LED_FULL : brightness;
  }
}
