/*
 * CerebraLux v1.0 Recovered — Headstage IR Receiver & LED Driver (IR_test)
 *
 * Target MCU: ATmega328P-AU @ 16 MHz (v1.0 PCB "capstonegroupf v1.0")
 * Pinout:     RECV_PIN = D7 (PD7, TQFP pin 11) <- Vishay TSOP75438TT OUT
 *             LED_PIN  = D9 (PB1, TQFP pin 13) -> R1 (20 Ohm) -> Blue LED
 *             (D10/D11 also routed to R2/R3 -> other RGB dies; unused in v1.0)
 *
 * Updated from v1_legacy/IR_test/IR_test.ino for Arduino-IRremote v4.x
 * compatibility while preserving exact v1.0 wire protocol:
 *   - Values < 1000 set ONtime (first) and OFFtime (second); 777 maps to 0 ms.
 *   - Values > 1000 set intensity: value = percent * 100 (e.g. 10000 => 100%),
 *     fixed from legacy integer-division truncation to proper float scaling.
 *   - Fixed off-by-one index bug in legacy zeroSignal branch on second input.
 */

#include <Arduino.h>
#include <IRremote.hpp>

static constexpr uint8_t RECV_PIN = 7;
static constexpr uint8_t BAD_PIN = 8;
static constexpr uint8_t LED_PIN = 9;
static constexpr uint8_t NUM_TIMING_INPUTS = 2;
static constexpr int ZERO_SIGNAL = 777;

static int receivedInputs[NUM_TIMING_INPUTS] = {0, 0};
static int onTimeMs = 0;
static int offTimeMs = 10;
static uint8_t pwmLevel = 255;
static uint8_t timingIndex = 0;

static void handleDecodedValue(uint32_t rawValue) {
    int resultsInt = static_cast<int>(rawValue);

    if (resultsInt < 1000) {
        int decoded = (resultsInt == ZERO_SIGNAL) ? 0 : resultsInt;
        receivedInputs[timingIndex] = decoded;

        if (timingIndex < NUM_TIMING_INPUTS - 1) {
            timingIndex++;
        } else {
            onTimeMs = receivedInputs[0];
            offTimeMs = receivedInputs[1];
            Serial.print("ON time: ");
            Serial.println(onTimeMs);
            Serial.print("OFF time: ");
            Serial.println(offTimeMs);
            timingIndex = 0;
        }
    } else if (resultsInt > 1000) {
        // Legacy GUI sends intensity_percent * 100 (e.g., 5000 = 50%, 10000 = 100%)
        float pct = static_cast<float>(resultsInt) / 10000.0f;
        if (pct < 0.0f) pct = 0.0f;
        if (pct > 1.0f) pct = 1.0f;
        pwmLevel = static_cast<uint8_t>(255.0f * pct + 0.5f);
        Serial.print("Intensity: ");
        Serial.println(pwmLevel);
    }
}

static void stepLedOutput() {
    if (onTimeMs == 0) {
        analogWrite(LED_PIN, 0);
    } else if (offTimeMs == 0) {
        analogWrite(LED_PIN, pwmLevel);
    } else {
        analogWrite(LED_PIN, pwmLevel);
        delay(static_cast<unsigned long>(onTimeMs));
        analogWrite(LED_PIN, 0);
        delay(static_cast<unsigned long>(offTimeMs));
    }
}

void setup() {
    pinMode(BAD_PIN, INPUT);
    pinMode(LED_PIN, OUTPUT);
    analogWrite(LED_PIN, 0);
    Serial.begin(9600);
    IrReceiver.begin(RECV_PIN, DISABLE_LED_FEEDBACK);
}

void loop() {
    if (IrReceiver.decode()) {
        // Reconstruct raw 16-bit Sony value sent by IrSender.sendSonyMSB(val, 16)
        uint32_t rawVal = IrReceiver.decodedIRData.decodedRawData;
        IrReceiver.resume();
        handleDecodedValue(rawVal);
    } else {
        stepLedOutput();
    }
}
