#include <cassert>
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

// Host-side mock of minimal Arduino & IRremote v4.x APIs to compile-verify
// and unit-test both IR_LEDsend.ino and IR_test.ino natively with clang++.

#define INPUT 0
#define OUTPUT 1
#define LOW 0
#define HIGH 1
#define DISABLE_LED_FEEDBACK false

struct MockSerial {
    std::string rx;
    size_t pos = 0;
    std::vector<std::string> txLines;

    void feed(const std::string& s) { rx += s; }
    int available() const { return static_cast<int>(rx.size() - pos); }
    long parseInt() {
        while (pos < rx.size() && !(rx[pos] == '-' || (rx[pos] >= '0' && rx[pos] <= '9'))) {
            pos++;
        }
        if (pos >= rx.size()) return 0;
        size_t start = pos;
        if (rx[pos] == '-') pos++;
        while (pos < rx.size() && (rx[pos] >= '0' && rx[pos] <= '9')) pos++;
        return std::stol(rx.substr(start, pos - start));
    }
    void begin(unsigned long) {}
    void setTimeout(unsigned long) {}
    template <typename T> void print(const T&) {}
    template <typename T> void println(const T& v) {
        std::ostringstream oss;
        oss << v;
        txLines.push_back(oss.str());
    }
};

static MockSerial Serial;
static std::vector<uint16_t> g_sentIrFrames;
static std::vector<uint32_t> g_rxIrQueue;
static std::vector<std::pair<uint8_t, int>> g_pwmWrites;
static std::vector<unsigned long> g_delays;

struct MockIrSender {
    uint8_t pin = 0;
    void begin(uint8_t p) { pin = p; }
    void sendSonyMSB(uint16_t val, uint8_t bits) {
        assert(bits == 16);
        g_sentIrFrames.push_back(val);
    }
};
static MockIrSender IrSender;

struct DecodedData {
    uint32_t decodedRawData = 0;
};
struct MockIrReceiver {
    uint8_t pin = 0;
    DecodedData decodedIRData;
    void begin(uint8_t p, bool) { pin = p; }
    bool decode() {
        if (g_rxIrQueue.empty()) return false;
        decodedIRData.decodedRawData = g_rxIrQueue.front();
        g_rxIrQueue.erase(g_rxIrQueue.begin());
        return true;
    }
    void resume() {}
};
static MockIrReceiver IrReceiver;

static void pinMode(uint8_t, uint8_t) {}
static void analogWrite(uint8_t pin, int val) { g_pwmWrites.push_back({pin, val}); }
static void delay(unsigned long ms) { g_delays.push_back(ms); }

// Include both sketches in isolated namespaces so both compile & link cleanly.
namespace tx_sketch {
#define Arduino_h
#include "../IR_LEDsend/IR_LEDsend.ino"
}

namespace rx_sketch {
#include "../IR_test/IR_test.ino"
}

int main() {
    // 1. Test IR_LEDsend: 10 ms ON, 90 ms OFF, 100% intensity (10000)
    tx_sketch::setup();
    assert(IrSender.pin == 3);
    Serial.feed("10a90a10000a\n");
    while (Serial.available() > 0) tx_sketch::loop();
    assert(g_sentIrFrames.size() == 3);
    assert(g_sentIrFrames[0] == 10);
    assert(g_sentIrFrames[1] == 90);
    assert(g_sentIrFrames[2] == 10000);

    // 2. Feed transmitted IR frames directly into IR_test receiver!
    rx_sketch::setup();
    assert(IrReceiver.pin == 7);
    for (auto frame : g_sentIrFrames) g_rxIrQueue.push_back(frame);
    rx_sketch::loop(); // ON = 10
    rx_sketch::loop(); // OFF = 90
    rx_sketch::loop(); // INT = 10000 -> pwm 255

    g_pwmWrites.clear();
    g_delays.clear();
    rx_sketch::loop(); // Execute one pulse cycle
    assert(g_pwmWrites.size() == 2);
    assert(g_pwmWrites[0].first == 9 && g_pwmWrites[0].second == 255);
    assert(g_pwmWrites[1].first == 9 && g_pwmWrites[1].second == 0);
    assert(g_delays.size() == 2 && g_delays[0] == 10 && g_delays[1] == 90);

    // 3. Test 60% intensity (6000 -> 153) & continuous ON (OFF = 777 -> 0)
    g_sentIrFrames.clear();
    Serial.feed("25a777a6000a\n");
    while (Serial.available() > 0) tx_sketch::loop();
    assert(g_sentIrFrames.size() == 3);
    for (auto frame : g_sentIrFrames) g_rxIrQueue.push_back(frame);
    rx_sketch::loop();
    rx_sketch::loop();
    rx_sketch::loop();
    g_pwmWrites.clear();
    g_delays.clear();
    rx_sketch::loop();
    assert(g_pwmWrites.size() == 1 && g_pwmWrites[0].second == 153);
    assert(g_delays.empty());

    // 4. Test STOP sequence: 777a777a10000a -> LED OFF
    g_sentIrFrames.clear();
    Serial.feed("777a777a10000a\n");
    while (Serial.available() > 0) tx_sketch::loop();
    assert(g_sentIrFrames.size() == 3);
    for (auto frame : g_sentIrFrames) g_rxIrQueue.push_back(frame);
    rx_sketch::loop();
    rx_sketch::loop();
    rx_sketch::loop();
    g_pwmWrites.clear();
    rx_sketch::loop();
    assert(g_pwmWrites.size() == 1 && g_pwmWrites[0].second == 0);

    std::cout << "ALL C++ FIRMWARE PROTOCOL & LOOPBACK TESTS PASSED!" << std::endl;
    return 0;
}
