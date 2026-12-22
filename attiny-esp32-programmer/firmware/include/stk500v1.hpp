#pragma once

#include <cstddef>
#include <cstdint>

namespace programmer {

constexpr std::uint8_t kStkOk = 0x10;
constexpr std::uint8_t kStkFailed = 0x11;
constexpr std::uint8_t kStkUnknown = 0x12;
constexpr std::uint8_t kStkInSync = 0x14;
constexpr std::uint8_t kStkNoSync = 0x15;
constexpr std::uint8_t kCrcEop = 0x20;
constexpr std::uint32_t kIspClockHz = 125000;

class ByteStream {
public:
    virtual ~ByteStream() {}
    virtual bool readByte(std::uint8_t& value, std::uint32_t timeoutMs) = 0;
    virtual bool writeBytes(const std::uint8_t* bytes, std::size_t length) = 0;
};

class IspTarget {
public:
    virtual ~IspTarget() {}
    virtual bool setClockHz(std::uint32_t hz) = 0;
    virtual bool enterProgramming() = 0;
    virtual void leaveProgramming() = 0;
    virtual bool readSignature(std::uint8_t signature[3]) = 0;
    virtual bool eraseChip(std::uint8_t& response) = 0;
    virtual bool writeFlash(
        std::uint32_t address,
        const std::uint8_t* bytes,
        std::uint16_t length) = 0;
    virtual bool readFlash(
        std::uint32_t address,
        std::uint8_t* bytes,
        std::uint16_t length) = 0;
    virtual void protocolError() {}
};

class Stk500v1 {
public:
    bool handleOne(ByteStream& stream, IspTarget& target) {
        TrackingStream tracked(stream);
        const bool ok = dispatch(tracked, target);
        if (tracked.received() && (!ok || tracked.failed())) {
            target.protocolError();
        }
        return ok;
    }

private:
    class TrackingStream : public ByteStream {
    public:
        explicit TrackingStream(ByteStream& stream) : stream_(stream) {}
        bool readByte(std::uint8_t& value, std::uint32_t timeout) override {
            const bool ok = stream_.readByte(value, timeout);
            received_ = received_ || ok;
            return ok;
        }
        bool writeBytes(const std::uint8_t* bytes, std::size_t length) override {
            if ((length == 1 && (bytes[0] == kStkNoSync || bytes[0] == kStkUnknown)) ||
                (length >= 2 && bytes[0] == kStkInSync && bytes[length - 1] == kStkFailed)) {
                failed_ = true;
            }
            return stream_.writeBytes(bytes, length);
        }
        bool failed() const { return failed_; }
        bool received() const { return received_; }
    private:
        ByteStream& stream_;
        bool failed_ = false;
        bool received_ = false;
    };

    bool dispatch(ByteStream& stream, IspTarget& target) {
        std::uint8_t command = 0;
        if (!stream.readByte(command, 0)) {
            return false;
        }

        switch (command) {
        case 0x30:
            return replyOk(stream);
        case 0x31:
            return signOn(stream);
        case 0x40:
            return consumeAndReply(stream, 2);
        case 0x41:
            return getParameter(stream);
        case 0x42:
            return consumeAndReply(stream, 20);
        case 0x45:
            return consumeAndReply(stream, 4);
        case 0x50:
            return enterProgramming(stream, target);
        case 0x51:
            return leaveProgramming(stream, target);
        case 0x55:
            return loadAddress(stream);
        case 0x56:
            return universal(stream, target);
        case 0x64:
            return programPage(stream, target);
        case 0x74:
            return readPage(stream, target);
        case 0x75:
            return readSignature(stream, target);
        default:
            return unknownCommand(stream);
        }
    }

    static const std::uint32_t kFrameTimeoutMs = 1000;
    static const std::uint32_t kFlashSizeBytes = 8192;
    static const std::uint16_t kMaxFlashTransferBytes = 64;

    std::uint32_t flashAddress_ = 0;

    bool readBytes(ByteStream& stream, std::uint8_t* bytes, std::size_t length) {
        for (std::size_t index = 0; index < length; ++index) {
            if (!stream.readByte(bytes[index], kFrameTimeoutMs)) {
                return false;
            }
        }
        return true;
    }

    bool discardBytes(ByteStream& stream, std::size_t length) {
        std::uint8_t ignored = 0;
        for (std::size_t index = 0; index < length; ++index) {
            if (!stream.readByte(ignored, kFrameTimeoutMs)) {
                return false;
            }
        }
        return true;
    }

    bool readEop(ByteStream& stream) {
        std::uint8_t eop = 0;
        return stream.readByte(eop, kFrameTimeoutMs) && eop == kCrcEop;
    }

    bool writeByte(ByteStream& stream, std::uint8_t value) {
        return stream.writeBytes(&value, 1);
    }

    bool replyStatus(ByteStream& stream, bool success) {
        const std::uint8_t response[] = {
            kStkInSync, success ? kStkOk : kStkFailed
        };
        return stream.writeBytes(response, sizeof(response));
    }

    bool replyReadFailure(ByteStream& stream, std::uint16_t length) {
        std::uint8_t response[kMaxFlashTransferBytes + 2] = {0};
        response[0] = kStkInSync;
        response[length + 1] = kStkFailed;
        return stream.writeBytes(response, length + 2);
    }

    bool replyOk(ByteStream& stream) {
        if (!readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }
        const std::uint8_t response[] = {kStkInSync, kStkOk};
        return stream.writeBytes(response, sizeof(response));
    }

    bool signOn(ByteStream& stream) {
        if (!readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }
        const std::uint8_t response[] = {
            kStkInSync, 'A', 'V', 'R', ' ', 'I', 'S', 'P', kStkOk
        };
        return stream.writeBytes(response, sizeof(response));
    }

    bool consumeAndReply(ByteStream& stream, std::size_t payloadLength) {
        std::uint8_t payload[20];
        if (payloadLength > sizeof(payload) ||
            !readBytes(stream, payload, payloadLength) ||
            !readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }
        const std::uint8_t response[] = {kStkInSync, kStkOk};
        return stream.writeBytes(response, sizeof(response));
    }

    bool getParameter(ByteStream& stream) {
        std::uint8_t parameter = 0;
        if (!stream.readByte(parameter, kFrameTimeoutMs) || !readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }

        std::uint8_t value = 0;
        switch (parameter) {
        case 0x80:
            value = 2;
            break;
        case 0x81:
            value = 1;
            break;
        case 0x82:
            value = 0;
            break;
        case 0x93:
            value = 'S';
            break;
        default:
            break;
        }

        const std::uint8_t response[] = {kStkInSync, value, kStkOk};
        return stream.writeBytes(response, sizeof(response));
    }

    bool enterProgramming(ByteStream& stream, IspTarget& target) {
        if (!readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }
        const bool entered =
            target.setClockHz(kIspClockHz) && target.enterProgramming();
        const std::uint8_t response[] = {
            kStkInSync, entered ? kStkOk : kStkFailed
        };
        return stream.writeBytes(response, sizeof(response));
    }

    bool leaveProgramming(ByteStream& stream, IspTarget& target) {
        if (!readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }
        target.leaveProgramming();
        const std::uint8_t response[] = {kStkInSync, kStkOk};
        return stream.writeBytes(response, sizeof(response));
    }

    bool readSignature(ByteStream& stream, IspTarget& target) {
        if (!readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }

        std::uint8_t signature[3] = {0, 0, 0};
        if (!target.readSignature(signature)) {
            const std::uint8_t response[] = {kStkInSync, kStkFailed};
            return stream.writeBytes(response, sizeof(response));
        }
        const std::uint8_t response[] = {
            kStkInSync, signature[0], signature[1], signature[2], kStkOk
        };
        return stream.writeBytes(response, sizeof(response));
    }

    bool loadAddress(ByteStream& stream) {
        std::uint8_t address[2] = {0, 0};
        if (!readBytes(stream, address, sizeof(address)) || !readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }

        const std::uint32_t wordAddress =
            static_cast<std::uint32_t>(address[0]) |
            (static_cast<std::uint32_t>(address[1]) << 8);
        const std::uint32_t byteAddress = wordAddress * 2;
        if (byteAddress >= kFlashSizeBytes) {
            return replyStatus(stream, false);
        }

        flashAddress_ = byteAddress;
        return replyStatus(stream, true);
    }

    bool universal(ByteStream& stream, IspTarget& target) {
        std::uint8_t command[4] = {0, 0, 0, 0};
        if (!readBytes(stream, command, sizeof(command)) || !readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }

        std::uint8_t result = 0;
        const bool isChipErase =
            command[0] == 0xac && command[1] == 0x80 &&
            command[2] == 0x00 && command[3] == 0x00;
        const bool isSignatureRead =
            command[0] == 0x30 && command[1] == 0x00 &&
            command[2] < 3 && command[3] == 0x00;
        bool succeeded = false;
        if (isChipErase) {
            succeeded = target.eraseChip(result);
            if (succeeded) {
                flashAddress_ = 0;
            }
        } else if (isSignatureRead) {
            std::uint8_t signature[3] = {};
            succeeded = target.readSignature(signature);
            if (succeeded) {
                result = signature[command[2]];
            }
        }
        const std::uint8_t response[] = {
            kStkInSync,
            static_cast<std::uint8_t>(succeeded ? result : 0),
            succeeded ? kStkOk : kStkFailed
        };
        return stream.writeBytes(response, sizeof(response));
    }

    bool programPage(ByteStream& stream, IspTarget& target) {
        std::uint8_t header[3] = {0, 0, 0};
        if (!readBytes(stream, header, sizeof(header))) {
            return writeByte(stream, kStkNoSync);
        }
        const std::uint16_t length =
            (static_cast<std::uint16_t>(header[0]) << 8) | header[1];
        if (length > kMaxFlashTransferBytes) {
            if (!discardBytes(stream, length) || !readEop(stream)) {
                return writeByte(stream, kStkNoSync);
            }
            return replyStatus(stream, false);
        }

        std::uint8_t bytes[kMaxFlashTransferBytes] = {0};
        if (!readBytes(stream, bytes, length) || !readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }

        const bool validRange =
            flashAddress_ <= kFlashSizeBytes &&
            length <= kFlashSizeBytes - flashAddress_;
        const bool programmed =
            header[2] == 'F' && length > 0 && validRange &&
            target.writeFlash(flashAddress_, bytes, length);
        if (programmed) {
            flashAddress_ += length;
        }
        return replyStatus(stream, programmed);
    }

    bool readPage(ByteStream& stream, IspTarget& target) {
        std::uint8_t header[3] = {0, 0, 0};
        if (!readBytes(stream, header, sizeof(header)) || !readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }
        const std::uint16_t length =
            (static_cast<std::uint16_t>(header[0]) << 8) | header[1];
        const bool validRange =
            flashAddress_ <= kFlashSizeBytes &&
            length <= kFlashSizeBytes - flashAddress_;
        if (length > kMaxFlashTransferBytes) {
            return writeByte(stream, kStkNoSync);
        }
        if (header[2] != 'F' || length == 0 || !validRange) {
            return replyReadFailure(stream, length);
        }

        std::uint8_t response[kMaxFlashTransferBytes + 2] = {0};
        response[0] = kStkInSync;
        if (!target.readFlash(flashAddress_, response + 1, length)) {
            return replyReadFailure(stream, length);
        }
        response[length + 1] = kStkOk;
        flashAddress_ += length;
        return stream.writeBytes(response, length + 2);
    }

    bool unknownCommand(ByteStream& stream) {
        if (!readEop(stream)) {
            return writeByte(stream, kStkNoSync);
        }
        return writeByte(stream, kStkUnknown);
    }
};

} // namespace programmer
