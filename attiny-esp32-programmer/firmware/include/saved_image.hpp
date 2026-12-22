#pragma once

#include "stk500v1.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>

namespace programmer {

constexpr std::size_t kTargetFlashBytes = 8192;

class ImageStore {
public:
    virtual ~ImageStore() {}
    virtual bool load(std::uint8_t* image) = 0;
    virtual bool save(const std::uint8_t* image) = 0;
};

class ReplayOperation {
public:
    enum class State { idle, writing, verifying, succeeded, failed };

    ReplayOperation(ImageStore& store, IspTarget& target)
        : store_(store), target_(target) {}

    void start() {
        state_ = State::failed;
        if (!store_.load(image_) || !target_.setClockHz(kIspClockHz) ||
            !target_.enterProgramming()) {
            return;
        }
        std::uint8_t signature[3] = {};
        std::uint8_t response = 0;
        if (!target_.readSignature(signature) ||
            signature[0] != 0x1e || signature[1] != 0x93 ||
            signature[2] != 0x0b || !target_.eraseChip(response)) {
            target_.leaveProgramming();
            return;
        }
        offset_ = 0;
        state_ = State::writing;
    }

    void step() {
        if (state_ == State::writing) {
            if (!target_.writeFlash(offset_, image_ + offset_, 64)) {
                finish(false);
                return;
            }
            offset_ += 64;
            if (offset_ == kTargetFlashBytes) {
                offset_ = 0;
                state_ = State::verifying;
            }
        } else if (state_ == State::verifying) {
            std::uint8_t actual[64];
            if (!target_.readFlash(offset_, actual, sizeof(actual)) ||
                !std::equal(actual, actual + sizeof(actual), image_ + offset_)) {
                finish(false);
                return;
            }
            offset_ += sizeof(actual);
            if (offset_ == kTargetFlashBytes) {
                finish(true);
            }
        }
    }

    bool running() const {
        return state_ == State::writing || state_ == State::verifying;
    }

    State state() const { return state_; }

private:
    void finish(bool success) {
        target_.leaveProgramming();
        state_ = success ? State::succeeded : State::failed;
    }

    ImageStore& store_;
    IspTarget& target_;
    std::uint8_t image_[kTargetFlashBytes] = {};
    std::size_t offset_ = 0;
    State state_ = State::idle;
};

class CaptureTarget : public IspTarget {
public:
    CaptureTarget(IspTarget& target, ImageStore& store)
        : target_(target), store_(store) {}

    bool setClockHz(std::uint32_t hz) override {
        return target_.setClockHz(hz);
    }

    bool enterProgramming() override {
        const bool ok = target_.enterProgramming();
        programming_ = ok;
        if (!ok) {
            active_ = false;
        }
        return ok;
    }

    void leaveProgramming() override {
        if (active_ && wrote_ && verifiedRead_ && !failed_ && unverified_ == 0) {
            std::uint8_t actual[64];
            std::uint8_t signature[3] = {};
            if (!target_.readSignature(signature) || signature[0] != 0x1e ||
                signature[1] != 0x93 || signature[2] != 0x0b) {
                failed_ = true;
            }
            for (std::size_t offset = 0; offset < kTargetFlashBytes;
                 offset += sizeof(actual)) {
                if (failed_) {
                    break;
                }
                if (!target_.readFlash(offset, actual, sizeof(actual)) ||
                    !std::equal(actual, actual + sizeof(actual), image_ + offset)) {
                    failed_ = true;
                    break;
                }
            }
            if (!failed_ && !store_.save(image_)) {
                storageFailed_ = true;
            }
        }
        if (active_ && wrote_ && verifiedRead_ && (failed_ || unverified_ != 0)) {
            storageFailed_ = true;
        }
        active_ = false;
        target_.leaveProgramming();
        programming_ = false;
    }

    bool readSignature(std::uint8_t signature[3]) override {
        return target_.readSignature(signature);
    }

    bool eraseChip(std::uint8_t& response) override {
        const bool ok = target_.eraseChip(response);
        active_ = ok;
        failed_ = false;
        wrote_ = false;
        verifiedRead_ = false;
        unverified_ = 0;
        if (ok) {
            std::fill(image_, image_ + kTargetFlashBytes, 0xff);
            std::fill(pending_, pending_ + sizeof(pending_), 0);
        }
        return ok;
    }

    bool writeFlash(
        std::uint32_t address, const std::uint8_t* data,
        std::uint16_t length) override {
        const bool ok = target_.writeFlash(address, data, length);
        if (active_) {
            if (!ok || address > kTargetFlashBytes ||
                length > kTargetFlashBytes - address) {
                failed_ = true;
            } else {
                for (std::size_t i = 0; i < length; ++i) {
                    const std::size_t pos = address + i;
                    image_[pos] = data[i];
                    const std::uint8_t mask = 1u << (pos % 8);
                    if (data[i] != 0xff && !(pending_[pos / 8] & mask)) {
                        pending_[pos / 8] |= mask;
                        ++unverified_;
                    } else if (data[i] == 0xff && (pending_[pos / 8] & mask)) {
                        pending_[pos / 8] &= ~mask;
                        --unverified_;
                    }
                }
                wrote_ = true;
                verifiedRead_ = false;
            }
        }
        return ok;
    }

    bool readFlash(
        std::uint32_t address, std::uint8_t* data,
        std::uint16_t length) override {
        const bool ok = target_.readFlash(address, data, length);
        if (active_) {
            if (!ok || address > kTargetFlashBytes ||
                length > kTargetFlashBytes - address) {
                failed_ = true;
            } else {
                if (wrote_ && length > 0) {
                    verifiedRead_ = true;
                }
                for (std::size_t i = 0; i < length; ++i) {
                    const std::size_t pos = address + i;
                    const std::uint8_t mask = 1u << (pos % 8);
                    if (pending_[pos / 8] & mask) {
                        if (image_[pos] != data[i]) {
                            failed_ = true;
                        } else {
                            pending_[pos / 8] &= ~mask;
                            --unverified_;
                        }
                    }
                }
            }
        }
        return ok;
    }

    bool takeStorageFailure() {
        const bool failed = storageFailed_;
        storageFailed_ = false;
        return failed;
    }

    bool programming() const { return programming_; }
    void protocolError() override { failed_ = true; }

private:
    IspTarget& target_;
    ImageStore& store_;
    std::uint8_t image_[kTargetFlashBytes] = {};
    std::uint8_t pending_[kTargetFlashBytes / 8] = {};
    std::size_t unverified_ = 0;
    bool active_ = false;
    bool failed_ = false;
    bool wrote_ = false;
    bool verifiedRead_ = false;
    bool storageFailed_ = false;
    bool programming_ = false;
};

} // namespace programmer
