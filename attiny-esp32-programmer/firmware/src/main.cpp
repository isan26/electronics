#include <Arduino.h>

#include "avr_isp.hpp"
#include "nvs_image_store.hpp"
#include "stk500v1.hpp"

namespace {

constexpr std::uint8_t kActivityLedPin = 3;
constexpr std::uint8_t kButtonPin = 1;
constexpr std::uint32_t kSerialBaud = 19200;
constexpr std::uint32_t kDebounceMs = 30;
constexpr std::uint32_t kBusySessionTimeoutMs = 2000;

class UsbSerialStream : public programmer::ByteStream {
public:
    bool readByte(std::uint8_t& value, std::uint32_t timeoutMs) override {
        const std::uint32_t startedAt = millis();
        while (Serial.available() == 0) {
            if (timeoutMs == 0 || millis() - startedAt >= timeoutMs) {
                return false;
            }
            delay(1);
        }

        const int received = Serial.read();
        if (received < 0) {
            return false;
        }
        value = static_cast<std::uint8_t>(received);
        return true;
    }

    bool writeBytes(const std::uint8_t* bytes, std::size_t length) override {
        return Serial.write(bytes, length) == length;
    }
};

class BusyTarget : public programmer::IspTarget {
public:
    bool setClockHz(std::uint32_t) override { return false; }
    bool enterProgramming() override { return false; }
    void leaveProgramming() override {}
    bool readSignature(std::uint8_t[3]) override { return false; }
    bool eraseChip(std::uint8_t&) override { return false; }
    bool writeFlash(std::uint32_t, const std::uint8_t*, std::uint16_t) override {
        return false;
    }
    bool readFlash(std::uint32_t, std::uint8_t*, std::uint16_t) override {
        return false;
    }
};

UsbSerialStream usbSerial;
programmer::AvrIspTarget physicalTarget;
programmer::NvsImageStore imageStore;
programmer::CaptureTarget target(physicalTarget, imageStore);
programmer::ReplayOperation replay(imageStore, physicalTarget);
BusyTarget busyTarget;
programmer::Stk500v1 protocolServer;

bool storageReady = false;
volatile bool exclusiveReplay = false;
bool rejectingHost = false;
std::uint32_t rejectedHostAt = 0;
bool buttonRaw = false;
bool buttonStable = false;
bool buttonArmed = false;
std::uint32_t buttonChangedAt = 0;
std::uint8_t blinkEdges = 0;
std::uint32_t blinkAt = 0;
std::uint32_t blinkIntervalMs = 0;
bool blinkOn = false;
volatile bool hostBusyForButton = false;
volatile bool buttonPressedWhileBusy = false;

void IRAM_ATTR onButtonFalling() {
    if (hostBusyForButton || exclusiveReplay) {
        buttonPressedWhileBusy = true;
    }
}

void startFeedback(bool success) {
    blinkEdges = success ? 6 : 10;
    blinkIntervalMs = success ? 400 : 100;
    blinkAt = millis();
    blinkOn = false;
}

void updateFeedback() {
    if (replay.running()) {
        digitalWrite(kActivityLedPin, HIGH);
    } else if (blinkEdges > 0) {
        if (millis() - blinkAt >= blinkIntervalMs) {
            blinkAt = millis();
            blinkOn = !blinkOn;
            --blinkEdges;
        }
        digitalWrite(kActivityLedPin, blinkOn ? HIGH : LOW);
    } else {
        digitalWrite(kActivityLedPin, LOW);
    }
}

void updateButton() {
    const bool pressed = digitalRead(kButtonPin) == LOW;
    const std::uint32_t now = millis();
    if (!pressed && !buttonStable) {
        buttonPressedWhileBusy = false;
    }
    if (pressed != buttonRaw) {
        buttonRaw = pressed;
        buttonChangedAt = now;
    }
    if (now - buttonChangedAt < kDebounceMs || buttonStable == buttonRaw) {
        return;
    }
    buttonStable = buttonRaw;
    if (!buttonStable) {
        buttonPressedWhileBusy = false;
        buttonArmed = true;
        return;
    }
    if (!buttonArmed) {
        return;
    }
    buttonArmed = false;
    if (buttonPressedWhileBusy || exclusiveReplay || rejectingHost ||
        target.programming() || Serial.available()) {
        return;
    }
    exclusiveReplay = true;
    if (!storageReady) {
        startFeedback(false);
    } else {
        replay.start();
        if (!replay.running()) {
            startFeedback(false);
        }
    }
}

} // namespace

void setup() {
    pinMode(kActivityLedPin, OUTPUT);
    digitalWrite(kActivityLedPin, LOW);
    pinMode(kButtonPin, INPUT_PULLUP);
    physicalTarget.begin();
    storageReady = imageStore.begin();
    buttonRaw = digitalRead(kButtonPin) == LOW;
    buttonStable = buttonRaw;
    buttonArmed = !buttonStable;
    attachInterrupt(digitalPinToInterrupt(kButtonPin), onButtonFalling, FALLING);
    Serial.begin(kSerialBaud);
    if (!storageReady) {
        startFeedback(false);
    }
}

void loop() {
    updateButton();
    if (Serial.available() > 0) {
        if (exclusiveReplay) {
            rejectingHost = true;
        }
        if (rejectingHost) {
            rejectedHostAt = millis();
        }
        hostBusyForButton = true;
        digitalWrite(kActivityLedPin, HIGH);
        protocolServer.handleOne(
            usbSerial, (exclusiveReplay || rejectingHost)
                ? static_cast<programmer::IspTarget&>(busyTarget)
                : static_cast<programmer::IspTarget&>(target));
        hostBusyForButton = target.programming();
        if (target.takeStorageFailure()) {
            startFeedback(false);
        }
    } else if (replay.running()) {
        replay.step();
        if (!replay.running()) {
            startFeedback(replay.state() ==
                programmer::ReplayOperation::State::succeeded);
        }
    } else if (exclusiveReplay) {
        exclusiveReplay = false;
    }
    if (rejectingHost && !exclusiveReplay &&
        millis() - rejectedHostAt >= kBusySessionTimeoutMs) {
        rejectingHost = false;
    }
    updateFeedback();
}
