#pragma once

#include "saved_image.hpp"

#include <nvs.h>
#include <nvs_flash.h>

namespace programmer {

class NvsImageStore : public ImageStore {
public:
    bool begin() {
        return nvs_flash_init_partition("images") == ESP_OK &&
            nvs_open_from_partition("images", "saved-image", NVS_READWRITE,
                                    &handle_) == ESP_OK;
    }

    bool load(std::uint8_t* image) override {
        const int current = newest();
        if (current < 0) {
            return false;
        }
        std::copy(records_[current].image,
                  records_[current].image + kTargetFlashBytes, image);
        return true;
    }

    bool save(const std::uint8_t* image) override {
        const int current = newest();
        if (current == kReadError) {
            return false;
        }
        const int next = current == 0 ? 1 : 0;
        Record& record = records_[next];
        record.magic = kMagic;
        record.generation = current < 0 ? 1 : records_[current].generation + 1;
        std::copy(image, image + kTargetFlashBytes, record.image);
        record.checksum = checksum(record);
        const std::uint32_t expectedChecksum = record.checksum;
        const std::uint32_t expectedGeneration = record.generation;
        const char* key = next == 0 ? "slot0" : "slot1";
        if (nvs_set_blob(handle_, key, &record, sizeof(record)) != ESP_OK ||
            nvs_commit(handle_) != ESP_OK) {
            return false;
        }
        return readSlot(next) == SlotState::valid &&
            records_[next].checksum == expectedChecksum &&
            records_[next].generation == expectedGeneration;
    }

private:
    struct Record {
        std::uint32_t magic;
        std::uint32_t generation;
        std::uint32_t checksum;
        std::uint8_t image[kTargetFlashBytes];
    };

    enum class SlotState { valid, invalid, error };
    static const int kReadError = -2;
    static const std::uint32_t kMagic = 0x41543835;
    nvs_handle_t handle_ = 0;
    Record records_[2] = {};

    std::uint32_t checksum(const Record& record) const {
        std::uint32_t hash = 2166136261u;
        for (std::size_t i = 0; i < kTargetFlashBytes; ++i) {
            hash = (hash ^ record.image[i]) * 16777619u;
        }
        return (hash ^ record.generation) * 16777619u;
    }

    SlotState readSlot(int index) {
        const char* key = index == 0 ? "slot0" : "slot1";
        Record& record = records_[index];
        std::size_t length = sizeof(record);
        const esp_err_t result = nvs_get_blob(handle_, key, &record, &length);
        if (result == ESP_ERR_NVS_NOT_FOUND || result == ESP_ERR_NVS_INVALID_LENGTH) {
            return SlotState::invalid;
        }
        if (result != ESP_OK) {
            return SlotState::error;
        }
        return length == sizeof(record) && record.magic == kMagic &&
                record.checksum == checksum(record)
            ? SlotState::valid : SlotState::invalid;
    }

    int newest() {
        const SlotState firstState = readSlot(0);
        const SlotState secondState = readSlot(1);
        if (firstState == SlotState::error || secondState == SlotState::error) {
            return kReadError;
        }
        const bool first = firstState == SlotState::valid;
        const bool second = secondState == SlotState::valid;
        if (!first && !second) {
            return -1;
        }
        if (!first) {
            return 1;
        }
        if (!second) {
            return 0;
        }
        return static_cast<std::int32_t>(
            records_[1].generation - records_[0].generation) > 0 ? 1 : 0;
    }
};

} // namespace programmer
