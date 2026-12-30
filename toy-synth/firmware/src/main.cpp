// Toy Synth firmware for the ESP32-C3 Super Mini. UNTESTED on hardware.
// Wi-Fi and Bluetooth are never started.
#include <Arduino.h>

#include "audio.h"
#include "config.h"
#include "esp_task_wdt.h"
#include "knobs.h"
#include "lights.h"
#include "test_mode.h"

void setup() {
  const bool outputReady = audioHoldHigh();  // first: keeps startup quiet

  // If loop() or the audio task stops for WATCHDOG_S, restart the board. It
  // then starts again at a low level.
  esp_task_wdt_init(WATCHDOG_S, true);
  esp_task_wdt_add(nullptr);

#if TEST_MODE
  testModeBegin();
#endif

  knobsBegin();
  if (!outputReady || !audioBegin()) {
    // The watchdog restarts the board. Until then the output stays silent.
    for (;;) {
      delay(100);
    }
  }
}

void loop() {
  esp_task_wdt_reset();
  const uint32_t now = millis();

  knobsUpdate(now);
#if TEST_MODE
  testModeUpdate(now);
  if (!testModeActive()) {
    lightsUpdate(now);
  }
#else
  lightsUpdate(now);
#endif

  delay(2);
}
