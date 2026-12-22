#include "stk500v1.hpp"
#include "saved_image.hpp"

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <deque>
#include <initializer_list>
#include <vector>

class TestStream : public programmer::ByteStream {
public:
    TestStream(std::initializer_list<std::uint8_t> input) : input_(input) {}
    TestStream(const std::vector<std::uint8_t>& input)
        : input_(input.begin(), input.end()) {}

    bool readByte(std::uint8_t& value, std::uint32_t) override {
        if (input_.empty()) {
            return false;
        }
        value = input_.front();
        input_.pop_front();
        return true;
    }

    bool writeBytes(const std::uint8_t* bytes, std::size_t length) override {
        output_.insert(output_.end(), bytes, bytes + length);
        return true;
    }

    const std::vector<std::uint8_t>& output() const {
        return output_;
    }

private:
    std::deque<std::uint8_t> input_;
    std::vector<std::uint8_t> output_;
};

class SimulatedTarget : public programmer::IspTarget {
public:
    bool setClockHz(std::uint32_t hz) override {
        clockHz = hz;
        return clockAccepted;
    }

    bool enterProgramming() override {
        if (!programmingAccepted) {
            return false;
        }
        programming = true;
        return true;
    }

    void leaveProgramming() override {
        programming = false;
    }

    bool readSignature(std::uint8_t signature[3]) override {
        if (!programming) {
            return false;
        }
        signature[0] = 0x1e;
        signature[1] = 0x93;
        signature[2] = signatureLastByte;
        return true;
    }

    bool eraseChip(std::uint8_t& response) override {
        ++eraseCalls;
        if (!programming || !eraseAccepted) {
            return false;
        }
        std::fill(flash.begin(), flash.end(), 0xff);
        response = 0;
        return true;
    }

    bool writeFlash(
        std::uint32_t address,
        const std::uint8_t* bytes,
        std::uint16_t length) override {
        if (!programming || !writeAccepted ||
            address > flash.size() || length > flash.size() - address) {
            return false;
        }
        std::copy(bytes, bytes + length, flash.begin() + address);
        return true;
    }

    bool readFlash(
        std::uint32_t address,
        std::uint8_t* bytes,
        std::uint16_t length) override {
        if (!programming || !readAccepted ||
            address > flash.size() || length > flash.size() - address) {
            return false;
        }
        std::copy(flash.begin() + address, flash.begin() + address + length, bytes);
        return true;
    }

    std::vector<std::uint8_t> flash =
        std::vector<std::uint8_t>(8192, 0xff);
    std::uint32_t clockHz = 0;
    bool clockAccepted = true;
    bool programmingAccepted = true;
    bool programming = false;
    bool eraseAccepted = true;
    bool writeAccepted = true;
    bool readAccepted = true;
    std::uint8_t signatureLastByte = 0x0b;
    unsigned eraseCalls = 0;
};

class SimulatedImageStore : public programmer::ImageStore {
public:
    bool load(std::uint8_t* image) override {
        if (saved.empty()) {
            return false;
        }
        std::copy(saved.begin(), saved.end(), image);
        return true;
    }

    bool save(const std::uint8_t* image) override {
        if (!saveAccepted) {
            return false;
        }
        saved.assign(image, image + programmer::kTargetFlashBytes);
        return true;
    }

    std::vector<std::uint8_t> saved;
    bool saveAccepted = true;
};

static std::vector<std::uint8_t> sendCommand(
    programmer::Stk500v1& server,
    SimulatedTarget& target,
    const std::vector<std::uint8_t>& frame) {
    TestStream stream(frame);
    assert(server.handleOne(stream, target));
    return stream.output();
}

static void testFlashReadWriteAndErase() {
    programmer::Stk500v1 server;
    SimulatedTarget target;
    const std::vector<std::uint8_t> expectedOk{0x14, 0x10};

    assert(sendCommand(server, target, {0x50, 0x20}) == expectedOk);
    assert(sendCommand(server, target, {0x55, 0x00, 0x00, 0x20}) == expectedOk);

    std::vector<std::uint8_t> page{
        0x64, 0x00, 0x40, 'F'
    };
    for (std::uint8_t value = 0; value < 64; ++value) {
        page.push_back(static_cast<std::uint8_t>(value ^ 0x5a));
    }
    page.push_back(0x20);
    assert(sendCommand(server, target, page) == expectedOk);
    assert(std::equal(page.begin() + 4, page.end() - 1, target.flash.begin()));

    assert(sendCommand(server, target, {0x55, 0x00, 0x00, 0x20}) == expectedOk);
    std::vector<std::uint8_t> readPage{0x74, 0x00, 0x40, 'F', 0x20};
    std::vector<std::uint8_t> expectedRead{0x14};
    expectedRead.insert(expectedRead.end(), page.begin() + 4, page.end() - 1);
    expectedRead.push_back(0x10);
    assert(sendCommand(server, target, readPage) == expectedRead);

    assert(sendCommand(server, target, {0x55, 0x20, 0x00, 0x20}) == expectedOk);
    const std::vector<std::uint8_t> partialPage{
        0x64, 0x00, 0x03, 'F', 0x9a, 0xbc, 0xde, 0x20
    };
    assert(sendCommand(server, target, partialPage) == expectedOk);
    assert(target.flash[64] == 0x9a);
    assert(target.flash[65] == 0xbc);
    assert(target.flash[66] == 0xde);

    target.eraseAccepted = false;
    const std::vector<std::uint8_t> erase{
        0x56, 0xac, 0x80, 0x00, 0x00, 0x20
    };
    assert(sendCommand(server, target, erase) ==
        (std::vector<std::uint8_t>{0x14, 0x00, 0x11}));
    assert(target.flash[0] != 0xff);

    target.eraseAccepted = true;
    assert(sendCommand(server, target, erase) ==
        (std::vector<std::uint8_t>{0x14, 0x00, 0x10}));
    assert(std::all_of(target.flash.begin(), target.flash.end(),
        [](std::uint8_t value) { return value == 0xff; }));
}

static void testVerifiedUploadIsSaved() {
    programmer::Stk500v1 server;
    SimulatedTarget physical;
    SimulatedImageStore store;
    programmer::CaptureTarget target(physical, store);
    const std::vector<std::uint8_t> ok{0x14, 0x10};
    auto send = [&](const std::vector<std::uint8_t>& frame) {
        TestStream stream(frame);
        assert(server.handleOne(stream, target));
        return stream.output();
    };

    assert(send({0x50, 0x20}) == ok);
    assert(send({0x56, 0x30, 0x00, 0x01, 0x00, 0x20}) ==
        (std::vector<std::uint8_t>{0x14, 0x93, 0x10}));
    assert(send({0x56, 0xac, 0x80, 0, 0, 0x20}) ==
        (std::vector<std::uint8_t>{0x14, 0, 0x10}));
    assert(send({0x55, 0, 0, 0x20}) == ok);
    assert(send({0x64, 0, 2, 'F', 0x23, 0x45, 0x20}) == ok);
    assert(send({0x55, 0, 0, 0x20}) == ok);
    assert(send({0x74, 0, 2, 'F', 0x20}) ==
        (std::vector<std::uint8_t>{0x14, 0x23, 0x45, 0x10}));
    assert(send({0x51, 0x20}) == ok);
    assert(store.saved.size() == 8192);
    assert(store.saved[0] == 0x23 && store.saved[1] == 0x45);
    assert(store.saved[8191] == 0xff);
}

static void testIncompleteUploadKeepsSavedImage() {
    programmer::Stk500v1 server;
    SimulatedTarget physical;
    SimulatedImageStore store;
    store.saved.assign(8192, 0x7b);
    programmer::CaptureTarget target(physical, store);
    auto send = [&](const std::vector<std::uint8_t>& frame) {
        TestStream stream(frame);
        assert(server.handleOne(stream, target));
        return stream.output();
    };

    send({0x50, 0x20});
    send({0x56, 0xac, 0x80, 0, 0, 0x20});
    send({0x55, 0, 0, 0x20});
    send({0x64, 0, 2, 'F', 0x23, 0x45, 0x20});
    send({0x51, 0x20});
    assert(store.saved[0] == 0x7b);
}

static void testVerifiedShortImageWithPaddedPage() {
    programmer::Stk500v1 server;
    SimulatedTarget physical;
    SimulatedImageStore store;
    programmer::CaptureTarget target(physical, store);
    auto send = [&](const std::vector<std::uint8_t>& frame) {
        TestStream stream(frame);
        assert(server.handleOne(stream, target));
        return stream.output();
    };
    send({0x50, 0x20});
    send({0x56, 0xac, 0x80, 0, 0, 0x20});
    send({0x55, 0, 0, 0x20});
    std::vector<std::uint8_t> page{0x64, 0, 64, 'F', 0x23, 0x45};
    page.insert(page.end(), 62, 0xff);
    page.push_back(0x20);
    send(page);
    send({0x55, 0, 0, 0x20});
    send({0x74, 0, 2, 'F', 0x20});
    TestStream noInput(std::vector<std::uint8_t>{});
    assert(!server.handleOne(noInput, target));
    send({0x51, 0x20});
    assert(store.saved.size() == 8192 && store.saved[0] == 0x23);
}

static void testFailedEraseDoesNotReplaceSavedImage() {
    programmer::Stk500v1 server;
    SimulatedTarget physical;
    SimulatedImageStore store;
    store.saved.assign(8192, 0x7b);
    programmer::CaptureTarget target(physical, store);
    auto send = [&](const std::vector<std::uint8_t>& frame) {
        TestStream stream(frame);
        assert(server.handleOne(stream, target));
        return stream.output();
    };

    send({0x50, 0x20});
    send({0x56, 0xac, 0x80, 0, 0, 0x20});
    send({0x55, 0, 0, 0x20});
    send({0x64, 0, 2, 'F', 0x23, 0x45, 0x20});
    physical.flash[8191] = 0;
    send({0x55, 0, 0, 0x20});
    send({0x74, 0, 2, 'F', 0x20});
    send({0x51, 0x20});
    assert(store.saved[0] == 0x7b);
}

static void testButtonReplaysSavedImage() {
    SimulatedTarget target;
    SimulatedImageStore store;
    store.saved.assign(8192, 0xff);
    store.saved[0] = 0x12;
    store.saved[65] = 0x34;
    target.flash[0] = 0;
    programmer::ReplayOperation replay(store, target);
    replay.start();
    while (replay.running()) {
        replay.step();
    }
    assert(replay.state() == programmer::ReplayOperation::State::succeeded);
    assert(target.flash == store.saved);
    assert(!target.programming);
}

static void testButtonFailsSafely() {
    SimulatedTarget target;
    SimulatedImageStore store;
    programmer::ReplayOperation replay(store, target);
    replay.start();
    assert(replay.state() == programmer::ReplayOperation::State::failed);
    assert(target.eraseCalls == 0);

    store.saved.assign(8192, 0x42);
    target.signatureLastByte = 0x07;
    replay.start();
    assert(replay.state() == programmer::ReplayOperation::State::failed);
    assert(target.eraseCalls == 0);
    assert(!target.programming);

    target.signatureLastByte = 0x0b;
    target.writeAccepted = false;
    replay.start();
    replay.step();
    assert(replay.state() == programmer::ReplayOperation::State::failed);
    assert(!target.programming);
}

static void testStorageFailureRetainsPriorImage() {
    programmer::Stk500v1 server;
    SimulatedTarget physical;
    SimulatedImageStore store;
    store.saved.assign(8192, 0x7b);
    store.saveAccepted = false;
    programmer::CaptureTarget target(physical, store);
    auto send = [&](const std::vector<std::uint8_t>& frame) {
        TestStream stream(frame);
        assert(server.handleOne(stream, target));
        return stream.output();
    };
    send({0x50, 0x20});
    send({0x56, 0xac, 0x80, 0, 0, 0x20});
    send({0x55, 0, 0, 0x20});
    send({0x64, 0, 2, 'F', 0x23, 0x45, 0x20});
    send({0x55, 0, 0, 0x20});
    send({0x74, 0, 2, 'F', 0x20});
    send({0x51, 0x20});
    assert(store.saved[0] == 0x7b);
    assert(target.takeStorageFailure());
}

static void testProtocolErrorPreventsImageReplacement() {
    programmer::Stk500v1 server;
    SimulatedTarget physical;
    SimulatedImageStore store;
    store.saved.assign(8192, 0x7b);
    programmer::CaptureTarget target(physical, store);
    auto send = [&](const std::vector<std::uint8_t>& frame) {
        TestStream stream(frame);
        assert(server.handleOne(stream, target));
        return stream.output();
    };
    send({0x50, 0x20});
    send({0x56, 0xac, 0x80, 0, 0, 0x20});
    send({0x55, 0, 0, 0x20});
    send({0x64, 0, 2, 'F', 0x23, 0x45, 0x20});
    send({0x55, 0, 0, 0x20});
    send({0x74, 0, 2, 'F', 0x20});
    send({0x56, 0xac, 0xa0, 0, 0, 0x20});
    send({0x51, 0x20});
    assert(store.saved[0] == 0x7b);
}

static void testFlashFailuresAreReported() {
    programmer::Stk500v1 server;
    SimulatedTarget target;
    const std::vector<std::uint8_t> expectedOk{0x14, 0x10};
    const std::vector<std::uint8_t> expectedFailed{0x14, 0x11};

    assert(sendCommand(server, target, {0x50, 0x20}) == expectedOk);

    target.writeAccepted = false;
    const std::vector<std::uint8_t> page{
        0x64, 0x00, 0x02, 'F', 0xaa, 0x55, 0x20
    };
    assert(sendCommand(server, target, page) == expectedFailed);
    target.writeAccepted = true;

    assert(sendCommand(server, target, {0x55, 0x00, 0x10, 0x20}) ==
        expectedFailed);
    assert(sendCommand(server, target, {0x55, 0x00, 0x00, 0x20}) == expectedOk);
    assert(sendCommand(server, target, {0x74, 0x00, 0x02, 'F', 0x20}) ==
        (std::vector<std::uint8_t>{0x14, 0xff, 0xff, 0x10}));

    target.readAccepted = false;
    assert(sendCommand(server, target, {0x74, 0x00, 0x02, 'F', 0x20}) ==
        (std::vector<std::uint8_t>{0x14, 0x00, 0x00, 0x11}));
    target.readAccepted = true;

    assert(sendCommand(server, target, {0x74, 0x00, 0x02, 'E', 0x20}) ==
        (std::vector<std::uint8_t>{0x14, 0x00, 0x00, 0x11}));

    const std::vector<std::uint8_t> unsupportedMemory{
        0x64, 0x00, 0x01, 'E', 0x00, 0x20
    };
    assert(sendCommand(server, target, unsupportedMemory) == expectedFailed);

    std::vector<std::uint8_t> oversizedPage{0x64, 0x00, 0x41, 'F'};
    oversizedPage.insert(oversizedPage.end(), 65, 0x00);
    oversizedPage.push_back(0x20);
    assert(sendCommand(server, target, oversizedPage) == expectedFailed);

    assert(sendCommand(server, target, {0x55, 0x00, 0x20}) ==
        (std::vector<std::uint8_t>{0x15}));

    const std::vector<std::uint8_t> unsupportedUniversal{
        0x56, 0xac, 0xa0, 0x00, 0x01, 0x20
    };
    assert(sendCommand(server, target, unsupportedUniversal) ==
        (std::vector<std::uint8_t>{0x14, 0x00, 0x11}));
}

int main() {
    TestStream stream{0x30, 0x20};
    SimulatedTarget target;
    programmer::Stk500v1 server;

    assert(server.handleOne(stream, target));
    const std::vector<std::uint8_t> expected{0x14, 0x10};
    assert(stream.output() == expected);

    TestStream signOnStream{0x31, 0x20};
    assert(server.handleOne(signOnStream, target));
    const std::vector<std::uint8_t> expectedSignOn{
        0x14, 'A', 'V', 'R', ' ', 'I', 'S', 'P', 0x10
    };
    assert(signOnStream.output() == expectedSignOn);

    TestStream malformedSync{0x30, 0x00};
    assert(server.handleOne(malformedSync, target));
    const std::vector<std::uint8_t> expectedNoSync{0x15};
    assert(malformedSync.output() == expectedNoSync);

    TestStream truncatedSync{0x30};
    assert(server.handleOne(truncatedSync, target));
    assert(truncatedSync.output() == expectedNoSync);

    TestStream unknownCommand{0x7f, 0x20};
    assert(server.handleOne(unknownCommand, target));
    const std::vector<std::uint8_t> expectedUnknown{0x12};
    assert(unknownCommand.output() == expectedUnknown);

    TestStream getHardwareVersion{0x41, 0x80, 0x20};
    assert(server.handleOne(getHardwareVersion, target));
    const std::vector<std::uint8_t> expectedHardwareVersion{0x14, 2, 0x10};
    assert(getHardwareVersion.output() == expectedHardwareVersion);

    TestStream getSoftwareMinor{0x41, 0x82, 0x20};
    assert(server.handleOne(getSoftwareMinor, target));
    const std::vector<std::uint8_t> expectedSoftwareMinor{0x14, 0, 0x10};
    assert(getSoftwareMinor.output() == expectedSoftwareMinor);

    TestStream setParameter{0x40, 0x98, 0x10, 0x20};
    assert(server.handleOne(setParameter, target));
    const std::vector<std::uint8_t> expectedOk{0x14, 0x10};
    assert(setParameter.output() == expectedOk);

    std::vector<std::uint8_t> setDevice{0x42};
    setDevice.insert(setDevice.end(), 20, 0);
    setDevice.push_back(0x20);
    TestStream setDeviceStream(setDevice);
    assert(server.handleOne(setDeviceStream, target));
    assert(setDeviceStream.output() == expectedOk);

    std::vector<std::uint8_t> setDeviceExtended{0x45};
    setDeviceExtended.insert(setDeviceExtended.end(), 4, 0);
    setDeviceExtended.push_back(0x20);
    TestStream setDeviceExtendedStream(setDeviceExtended);
    assert(server.handleOne(setDeviceExtendedStream, target));
    assert(setDeviceExtendedStream.output() == expectedOk);

    TestStream enterProgramming{0x50, 0x20};
    assert(server.handleOne(enterProgramming, target));
    assert(enterProgramming.output() == expectedOk);
    assert(target.programming);
    assert(target.clockHz == programmer::kIspClockHz);

    TestStream readSignature{0x75, 0x20};
    assert(server.handleOne(readSignature, target));
    const std::vector<std::uint8_t> expectedSignature{
        0x14, 0x1e, 0x93, 0x0b, 0x10
    };
    assert(readSignature.output() == expectedSignature);

    TestStream leaveProgramming{0x51, 0x20};
    assert(server.handleOne(leaveProgramming, target));
    assert(leaveProgramming.output() == expectedOk);
    assert(!target.programming);

    SimulatedTarget missingTarget;
    TestStream failedEnter{0x50, 0x20};
    missingTarget.programmingAccepted = false;
    assert(server.handleOne(failedEnter, missingTarget));
    const std::vector<std::uint8_t> expectedFailed{0x14, 0x11};
    assert(failedEnter.output() == expectedFailed);

    TestStream failedSignature{0x75, 0x20};
    assert(server.handleOne(failedSignature, missingTarget));
    assert(failedSignature.output() == expectedFailed);

    testFlashReadWriteAndErase();
    testFlashFailuresAreReported();
    testVerifiedUploadIsSaved();
    testIncompleteUploadKeepsSavedImage();
    testVerifiedShortImageWithPaddedPage();
    testFailedEraseDoesNotReplaceSavedImage();
    testButtonReplaysSavedImage();
    testButtonFailsSafely();
    testProtocolErrorPreventsImageReplacement();
    testStorageFailureRetainsPriorImage();
}
