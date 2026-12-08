# CerebraLux Firmware

## Current Contents

### Verbatim Archive (`v1_legacy/`)
* [`v1_legacy/IR_LEDsend/IR_LEDsend.ino`](v1_legacy/IR_LEDsend/IR_LEDsend.ino) — Arduino Uno IR transmitter sketch, extracted verbatim from the canonical v1.0 manual (Table 3 of *Neurophotonics* 2017).
* [`v1_legacy/IR_test/IR_test.ino`](v1_legacy/IR_test/IR_test.ino) — Head-mounted ATmega328P-AU IR receiver & LED controller sketch, extracted verbatim from the canonical v1.0 manual (Table 4 of *Neurophotonics* 2017).

## Known v1.0 Issues & Dependencies

* **Library version:** Written against legacy `Arduino-IRremote` v2.x (`decode_results`, `irrecv.decode(&results)`, `irsend.sendSony(data, 16)`). Does **not** compile unmodified against `IRremote` v3.x/v4.x without API updates (see [Phase 1 Spec](../docs/implementation_plan/phase-1-v1-recovery.md)).
* **Known firmware bugs documented for Phase 2:**
  * Blocking `delay(ONtime)` / `delay(OFFtime)` in `IR_test.ino` drops incoming IR frames during pulses.
  * Intensity scaling uses integer division (`resultsInt / 100`) before float conversion and drives `analogWrite()` (490 Hz PWM) rather than regulated LED current.
  * `777` is reserved as a magic zero sentinel because `Serial.parseInt()` in `IR_LEDsend.ino` ignores `0`.
  * No MCU sleep mode (~10–15 mA continuous idle draw on a 20 mAh battery).
  * Only `LED_PIN = 9` (blue channel) is driven, even though the v1.0 PCB wires `D10` and `D11` to the other two RGB LED dies.
