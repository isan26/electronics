#pragma once

#include <Arduino.h>

#include "stk500v1.hpp"

namespace programmer {

class AvrIspTarget : public IspTarget {
public:
    void begin() {
        pinMode(kResetPin, OUTPUT);
        digitalWrite(kResetPin, HIGH);
        pinMode(kSckPin, OUTPUT);
        digitalWrite(kSckPin, LOW);
        pinMode(kMosiPin, OUTPUT);
        digitalWrite(kMosiPin, LOW);
        pinMode(kMisoPin, INPUT);
    }

    bool setClockHz(std::uint32_t hz) override {
        return hz == kIspClockHz;
    }

    bool enterProgramming() override {
        digitalWrite(kResetPin, HIGH);
        digitalWrite(kSckPin, LOW);
        delay(20);
        digitalWrite(kResetPin, LOW);
        delay(20);

        transfer(0xac);
        transfer(0x53);
        const std::uint8_t enableReply = transfer(0x00);
        transfer(0x00);
        if (enableReply != 0x53) {
            leaveProgramming();
            return false;
        }

        programming_ = true;
        return true;
    }

    void leaveProgramming() override {
        digitalWrite(kResetPin, HIGH);
        programming_ = false;
    }

    bool readSignature(std::uint8_t signature[3]) override {
        if (!programming_) {
            return false;
        }

        signature[0] = transfer(0x30, 0x00, 0x00, 0x00);
        signature[1] = transfer(0x30, 0x00, 0x01, 0x00);
        signature[2] = transfer(0x30, 0x00, 0x02, 0x00);
        return true;
    }

    bool eraseChip(std::uint8_t& response) override {
        if (!programming_) {
            return false;
        }

        response = transfer(0xac, 0x80, 0x00, 0x00);
        delay(kChipEraseDelayMs);
        return true;
    }

    bool writeFlash(
        std::uint32_t address,
        const std::uint8_t* bytes,
        std::uint16_t length) override {
        if (!programming_ || length == 0 || length > kFlashPageBytes ||
            address > kFlashSizeBytes ||
            length > kFlashSizeBytes - address) {
            return false;
        }

        std::uint8_t page[kFlashPageBytes];
        std::uint32_t remaining = length;
        std::uint32_t sourceOffset = 0;
        while (remaining > 0) {
            const std::uint32_t pageAddress =
                (address / kFlashPageBytes) * kFlashPageBytes;
            const std::uint8_t pageOffset =
                static_cast<std::uint8_t>(address - pageAddress);
            const std::uint8_t chunk = static_cast<std::uint8_t>(
                remaining < kFlashPageBytes - pageOffset
                    ? remaining
                    : kFlashPageBytes - pageOffset);

            if (pageOffset != 0 || chunk != kFlashPageBytes) {
                readFlashBytes(pageAddress, page, kFlashPageBytes);
            }
            for (std::uint8_t index = 0; index < chunk; ++index) {
                page[pageOffset + index] = bytes[sourceOffset + index];
            }

            writeFlashPage(pageAddress, page);
            address += chunk;
            sourceOffset += chunk;
            remaining -= chunk;
        }
        return true;
    }

    bool readFlash(
        std::uint32_t address,
        std::uint8_t* bytes,
        std::uint16_t length) override {
        if (!programming_ || length == 0 ||
            address > kFlashSizeBytes ||
            length > kFlashSizeBytes - address) {
            return false;
        }
        readFlashBytes(address, bytes, length);
        return true;
    }

private:
    static const std::uint8_t kMosiPin = 4;
    static const std::uint8_t kMisoPin = 5;
    static const std::uint8_t kSckPin = 6;
    static const std::uint8_t kResetPin = 7;
    static const std::uint8_t kHalfClockPeriodUs = 4;
    static const std::uint32_t kFlashSizeBytes = 8192;
    static const std::uint8_t kFlashPageBytes = 64;
    static const std::uint8_t kFlashPageWriteDelayMs = 10;
    static const std::uint8_t kChipEraseDelayMs = 20;

    bool programming_ = false;

    std::uint8_t transfer(std::uint8_t value) {
        std::uint8_t received = 0;
        for (std::uint8_t mask = 0x80; mask != 0; mask >>= 1) {
            digitalWrite(kSckPin, LOW);
            digitalWrite(kMosiPin, (value & mask) ? HIGH : LOW);
            delayMicroseconds(kHalfClockPeriodUs);
            digitalWrite(kSckPin, HIGH);
            received = static_cast<std::uint8_t>(
                (received << 1) | (digitalRead(kMisoPin) ? 1 : 0));
            delayMicroseconds(kHalfClockPeriodUs);
        }
        digitalWrite(kSckPin, LOW);
        return received;
    }

    void readFlashBytes(
        std::uint32_t address,
        std::uint8_t* bytes,
        std::uint16_t length) {
        for (std::uint16_t index = 0; index < length; ++index) {
            const std::uint32_t byteAddress = address + index;
            const std::uint16_t wordAddress =
                static_cast<std::uint16_t>(byteAddress / 2);
            const std::uint8_t instruction =
                (byteAddress & 1) == 0 ? 0x20 : 0x28;
            bytes[index] = transfer(
                instruction,
                static_cast<std::uint8_t>(wordAddress >> 8),
                static_cast<std::uint8_t>(wordAddress & 0xff),
                0x00);
        }
    }

    void writeFlashPage(
        std::uint32_t pageAddress,
        const std::uint8_t* bytes) {
        for (std::uint8_t offset = 0; offset < kFlashPageBytes; offset += 2) {
            const std::uint16_t wordAddress =
                static_cast<std::uint16_t>((pageAddress + offset) / 2);
            transfer(
                0x40,
                static_cast<std::uint8_t>(wordAddress >> 8),
                static_cast<std::uint8_t>(wordAddress & 0xff),
                bytes[offset]);
            transfer(
                0x48,
                static_cast<std::uint8_t>(wordAddress >> 8),
                static_cast<std::uint8_t>(wordAddress & 0xff),
                bytes[offset + 1]);
        }

        const std::uint16_t pageWordAddress =
            static_cast<std::uint16_t>(pageAddress / 2);
        transfer(
            0x4c,
            static_cast<std::uint8_t>(pageWordAddress >> 8),
            static_cast<std::uint8_t>(pageWordAddress & 0xff),
            0x00);
        delay(kFlashPageWriteDelayMs);
    }

    std::uint8_t transfer(
        std::uint8_t first,
        std::uint8_t second,
        std::uint8_t third,
        std::uint8_t fourth) {
        transfer(first);
        transfer(second);
        transfer(third);
        return transfer(fourth);
    }
};

} // namespace programmer
