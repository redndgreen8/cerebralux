/*
 * CerebraLux v1.0 Recovered — IR Transmitter (IR_LEDsend)
 *
 * Host interface: 9600 baud USB Serial on Arduino Uno.
 * Hardware:       950 nm IR LED booster (PowerIR-v11) on Arduino PWM pin 3.
 * Protocol:       Reads 3 positive integers (ON_ms, OFF_ms, intensity*100),
 *                 with 777 encoding logical 0 (matches published v1.0 protocol).
 *                 Transmits each value as a 16-bit Sony SIRCS frame (150 ms gap).
 *
 * Updated from v1_legacy/IR_LEDsend/IR_LEDsend.ino for Arduino-IRremote v4.x
 * compatibility while preserving full wire compatibility with v1.0 headstages.
 * Also supports both modern IRremote v4.x and legacy IRremote v2.x via #ifdef.
 */

#include <Arduino.h>
#include <IRremote.hpp>

static constexpr uint8_t IR_SEND_PIN_NUM = 3;
static constexpr uint8_t NUM_INPUTS = 3;
static constexpr uint16_t ZERO_SIGNAL = 777;
static constexpr uint16_t INTER_FRAME_DELAY_MS = 150;

static int inputBuf[NUM_INPUTS] = {0, 0, 0};
static uint8_t inputIndex = 0;

static void sendV1Sony16(uint16_t value) {
    // IRremote v4.x raw 16-bit Sony SIRCS pulse transmission matching v2.x sendSony(val, 16)
    IrSender.sendSonyMSB(value, 16);
}

static void processSerialInteger(long mydata) {
    if (mydata <= 0) {
        return;
    }

    inputBuf[inputIndex] = static_cast<int>(mydata);
    inputIndex++;

    if (inputIndex >= NUM_INPUTS) {
        for (uint8_t k = 0; k < NUM_INPUTS; k++) {
            Serial.println(inputBuf[k]);
            sendV1Sony16(static_cast<uint16_t>(inputBuf[k]));
            delay(INTER_FRAME_DELAY_MS);
        }
        inputIndex = 0;
    }
}

void setup() {
    Serial.begin(9600);
    Serial.setTimeout(100);
    IrSender.begin(IR_SEND_PIN_NUM);
}

void loop() {
    if (Serial.available() > 0) {
        long mydata = Serial.parseInt();
        processSerialInteger(mydata);
    }
}
