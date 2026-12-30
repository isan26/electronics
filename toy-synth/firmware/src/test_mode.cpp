#include "config.h"

#if TEST_MODE

#include <Arduino.h>
#include <stdlib.h>
#include <string.h>

#include "audio.h"
#include "knobs.h"
#include "matrix.h"
#include "note_logic.h"
#include "test_mode.h"

namespace {

const char* const NOTE_NAMES[NOTE_COUNT] = {"C", "D", "E", "F",
                                            "G", "A", "B", "highC"};
const char* const WAVE_NAMES[WAVE_COUNT] = {"sine", "triangle", "square",
                                            "sawtooth"};

bool active = false;
bool showKnobs = false;
bool showButtons = false;
uint8_t lastRaw = 0;
uint8_t lastAccepted = 0;
uint32_t lastKnobPrintMs = 0;

bool toneOn = false;
uint32_t toneStartMs = 0;
uint32_t toneTimeoutMs = 0;

char line[32];
size_t lineLength = 0;

void setAllLeds(uint8_t brightness) {
  for (int n = 0; n < NOTE_COUNT; n++) {
    matrixSetLed(n, brightness);
  }
}

void startTone(uint8_t note, float level, uint32_t timeoutMs) {
  audioTestSquare(note, level);
  toneOn = true;
  toneStartMs = millis();
  toneTimeoutMs = timeoutMs;
  Serial.printf("Square wave: %s, %.1f Hz, %.0f %% of full scale\n",
                NOTE_NAMES[note], NOTE_HZ[note], level * 100.0f);
}

void stopTone() {
  audioTestSquare(0xFF, 0.0f);
  toneOn = false;
}

void printNotes(uint8_t notes) {
  if (notes == 0) {
    Serial.print("-");
  }
  for (int n = 0; n < NOTE_COUNT; n++) {
    if ((notes >> n) & 1) {
      Serial.printf("%s ", NOTE_NAMES[n]);
    }
  }
}

void printButtons() {
  Serial.print("raw: ");
  printNotes(lastRaw);
  Serial.print(" | accepted: ");
  printNotes(lastAccepted);
  Serial.println(isAmbiguous(lastRaw) && !HAS_NOTE_DIODES ? " | AMBIGUOUS"
                                                          : "");
}

void printKnobs() {
  for (int k = 0; k < KNOB_COUNT; k++) {
    Serial.printf("%s %4.0f mV %3.0f %% | ", KNOBS[k].name, knobMillivolts(k),
                  knobPosition(k) * 100.0f);
  }
  const SoundSettings& s = knobSettings();
  Serial.printf("%s%s%s\n", WAVE_NAMES[s.wave],
                s.vibratoQ15 > 0 ? ", vibrato" : "",
                s.echoMixQ15 > 0 ? ", echo" : "");
}

void printStats() {
  const AudioStats s = audioTakeStats();
  Serial.printf(
      "Since the last stats: underruns %u, late ticks %u\n"
      "Longest sample gap %u cycles (nominal 8192)\n"
      "Longest interrupt %u cycles, longest block %u of 524288 cycles\n"
      "Free RAM %u bytes, lowest %u bytes, last reset reason %d\n",
      static_cast<unsigned>(s.underruns), static_cast<unsigned>(s.lateTicks),
      static_cast<unsigned>(s.maxGapCycles),
      static_cast<unsigned>(s.maxIsrCycles),
      static_cast<unsigned>(s.maxRenderCycles),
      static_cast<unsigned>(ESP.getFreeHeap()),
      static_cast<unsigned>(ESP.getMinFreeHeap()),
      static_cast<int>(esp_reset_reason()));
}

void printHelp() {
  Serial.println(
      "Notes are numbered 1 (C) to 8 (high C).\n"
      "knobs      print the Knobs twice per second, on/off\n"
      "buttons    print note button changes, on/off\n"
      "led N      light one LED\n"
      "leds       light all LEDs\n"
      "ledoff     all LEDs off\n"
      "loud N     LOUD: full-scale square wave, stops after 5 min\n"
      "limit N    square wave at the firmware volume limit, 5 min\n"
      "maxload    LOUD: all LEDs and full-scale square wave, 35 min\n"
      "stop       stop the sound\n"
      "stats      audio timing and memory\n"
      "exit       leave test mode");
}

// Returns 0 to 7, or -1 if the text is not a number from 1 to 8.
int parseNote(const char* text) {
  const int number = text ? atoi(text) : 0;
  return number >= 1 && number <= NOTE_COUNT ? number - 1 : -1;
}

void enterTestMode() {
  active = true;
  audioMuteNotes(true);
  setAllLeds(0);
  Serial.println("Test mode. Note buttons are muted. Type help.");
}

void leaveTestMode() {
  stopTone();
  showKnobs = false;
  showButtons = false;
  setAllLeds(0);
  audioMuteNotes(false);
  active = false;
  Serial.println("Normal play.");
}

void runCommand(char* text) {
  const char* command = strtok(text, " ");
  const char* argument = strtok(nullptr, " ");
  if (command == nullptr) {
    return;
  }
  if (!active) {
    if (strcmp(command, "test") == 0) {
      enterTestMode();
    }
    return;
  }

  const int note = parseNote(argument);
  if (strcmp(command, "help") == 0) {
    printHelp();
  } else if (strcmp(command, "knobs") == 0) {
    showKnobs = !showKnobs;
  } else if (strcmp(command, "buttons") == 0) {
    showButtons = !showButtons;
    if (showButtons) {
      lastRaw = matrixRawNotes();
      lastAccepted = matrixActiveNotes();
      printButtons();
    }
  } else if (strcmp(command, "led") == 0 && note >= 0) {
    setAllLeds(0);
    matrixSetLed(note, LED_FULL);
  } else if (strcmp(command, "leds") == 0) {
    setAllLeds(LED_FULL);
  } else if (strcmp(command, "ledoff") == 0) {
    setAllLeds(0);
  } else if (strcmp(command, "loud") == 0 && note >= 0) {
    startTone(note, 1.0f, TEST_LOUD_TIMEOUT_MS);
  } else if (strcmp(command, "limit") == 0 && note >= 0) {
    startTone(note, MAX_VOLUME, TEST_LOUD_TIMEOUT_MS);
  } else if (strcmp(command, "maxload") == 0) {
    setAllLeds(LED_FULL);
    startTone(0, 1.0f, TEST_MAXLOAD_TIMEOUT_MS);
  } else if (strcmp(command, "stop") == 0) {
    stopTone();
  } else if (strcmp(command, "stats") == 0) {
    printStats();
  } else if (strcmp(command, "exit") == 0) {
    leaveTestMode();
  } else {
    Serial.println("Unknown command or missing note number. Type help.");
  }
}

void readSerial() {
  while (Serial.available() > 0) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\r' || c == '\n') {
      line[lineLength] = '\0';
      lineLength = 0;
      runCommand(line);
    } else if (lineLength < sizeof(line) - 1) {
      line[lineLength++] = c;
    }
  }
}

}  // namespace

void testModeBegin() {
  Serial.setTxBufferSize(1024);
  Serial.begin(115200);
  // Never wait long for a computer. Nothing is printed until "test" arrives.
  Serial.setTxTimeoutMs(50);
}

void testModeUpdate(uint32_t nowMs) {
  readSerial();
  if (!active) {
    return;
  }

  // millis() again: the command may have started the tone after nowMs.
  if (toneOn && millis() - toneStartMs >= toneTimeoutMs) {
    stopTone();
    Serial.println("Time limit reached: sound stopped.");
  }
  if (showKnobs && nowMs - lastKnobPrintMs >= 500) {
    lastKnobPrintMs = nowMs;
    printKnobs();
  }
  if (showButtons) {
    const uint8_t raw = matrixRawNotes();
    const uint8_t accepted = matrixActiveNotes();
    if (raw != lastRaw || accepted != lastAccepted) {
      lastRaw = raw;
      lastAccepted = accepted;
      printButtons();
    }
  }
}

bool testModeActive() { return active; }

#endif  // TEST_MODE
