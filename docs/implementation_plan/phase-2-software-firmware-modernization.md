# Phase 2 Specification: Software & Firmware Modernization

**Goal:** Eliminate every software and firmware bug identified in the v1.0 audit while preserving compatibility with existing v1.0 hardware (ATmega328P + 38 kHz IR) and establishing a clean, modular protocol and control suite that will seamlessly carry forward to CerebraLux v2.0 hardware.

---

## 1. Problems Solved from v1.0 Audit

| v1.0 Limitation | Phase 2 Solution |
| :--- | :--- |
| Blocking `delay(ONtime)` / `delay(OFFtime)` drops incoming IR packets | Fully non-blocking `millis()` / hardware timer state machine |
| 3 separate unframed Sony IR bursts (150 ms apart) can desync or corrupt state | Single compact framed packet (command + channel + params + CRC-8) |
| `777` magic sentinel breaks 777 ms timing & causes `STOP` desyncs | Binary framed encoding supporting `0–65535 ms` with explicit `CMD_STOP` |
| Integer division bug on intensity (`resultsInt / 100`) & 490 Hz PWM flicker | High-frequency hardware timer PWM (`≥ 31 kHz` on Timer1/Timer2) with 8-bit linear/gamma-corrected duty lookup |
| Zero MCU sleep (`~10–15 mA` continuous idle draw kills 20 mAh battery) | AVR `SLEEP_MODE_PWR_DOWN` with Pin-Change Interrupt (`PCINT`) wake on `PD7` (IR receiver edge) |
| Only Blue LED (`D9`) supported despite `D10`/`D11` being routed on PCB | Full 3-channel RGB control (`D9` Blue, `D10` Green/Red, `D11` Red/Green) for multi-opsin experiments |
| Manual-only button clicking; no timing logs or behavioral integration | Protocol sequencer (e.g., 5 min OFF / 5 min ON / 5 min OFF), automatic CSV/JSON logging, and closed-loop trigger engine (modernizing `OptoLeverFeb13th.m`) |

---

## 2. Firmware Architecture (`firmware/v2_ir/`)

### 2.1 Framed IR Packet Protocol (32-bit NEC-style / Raw Pulse-Distance)

Instead of transmitting three 16-bit Sony frames separated by `150 ms` (`450 ms` latency and vulnerable to partial loss), transmit a single **32-bit framed command** (`~67 ms` air time) with an **8-bit CRC** (or dual-byte checksum) and optional 2× burst repeat for reliability:

```text
32-bit IR Frame (MSB → LSB):
┌──────────┬──────────┬────────────────────┬──────────┐
│ ADDR (4) │ CMD (4)  │   PAYLOAD (16)     │ CRC8 (8) │
└──────────┴──────────┴────────────────────┴──────────┘
```

* **`ADDR` (4 bits, `0x0–0xF`):** Supports up to 15 individually addressable headstages in multi-animal chambers (`0x0` = broadcast to all probes).
* **`CMD` (4 bits):**
  * `0x0` `CMD_STOP` — Immediate LED off + enter low-power sleep after idle timeout.
  * `0x1` `CMD_START_PULSE` — Start stimulation with active config.
  * `0x2` `CMD_SET_ON_MS` — `PAYLOAD` = `ON` duration (`1–65535 ms`; `0` = off).
  * `0x3` `CMD_SET_OFF_MS` — `PAYLOAD` = `OFF` duration (`0–65535 ms`; `0` = continuous CW).
  * `0x4` `CMD_SET_INTENSITY_CH` — `PAYLOAD[15:8]` = channel mask (`bit0=D9`, `bit1=D10`, `bit2=D11`), `PAYLOAD[7:0]` = intensity (`0–255`).
  * `0x5` `CMD_SET_TRAIN_DURATION` — Optional safety auto-off duration (`1–65535 s`) so stimulation stops even if the animal leaves IR line-of-sight!
  * `0x6` `CMD_QUICK_START` — Compact single-packet start for common frequencies/duties (e.g., 10 Hz / 20 Hz / 40 Hz presets) with sub-70 ms latency for closed-loop triggers.
* **`CRC8` (8 bits, poly `0x07`):** Rejects fluorescent-light noise and corrupted frames before touching stimulator state.

### 2.2 Receiver State Machine & Power Management (`cerebralux_rx`)

1. **Non-blocking pulse engine:**
   * Tracks `state ∈ {IDLE, PULSE_ON, PULSE_OFF}` using `millis()` (or `micros()` for sub-ms precision).
   * Polls `IrReceiver.decode()` continuously every iteration with zero blocking delays.
   * Hardware safety watchdog: optional `max_train_duration` automatically turns off the LED if the host disconnects or the animal hides behind an obstacle.
2. **Low-power sleep mode (critical for 20 mAh LiPo):**
   * When `state == IDLE` for `> 2 s`, disables ADC (`ADCSRA = 0`), enables Pin-Change Interrupt on `PD7` (`RECV_PIN`), and enters `SLEEP_MODE_PWR_DOWN` (ATmega328P drops from `~12 mA` to `< 5 µA`; total idle draw becomes solely the `TSOP75438TT`'s `~0.35 mA` quiescent current — extending standby from ~1 hour to **> 40 hours**!).
   * First IR edge wakes the MCU within microseconds; transmitter sends a `20 ms` wake preamble or repeats the command frame once after `80 ms`.
3. **High-frequency PWM (eliminating 490 Hz flicker artifacts):**
   * Configure Timer1 (`D9`/`D10`) to Fast PWM at `~31.25 kHz` (`CS10` prescaler = 1, 8-bit) so biological opsins experience smooth average optical power rather than 490 Hz aliasing against 10–40 Hz pulse trains.
   * Note: verify Timer2 stays dedicated to `IRremote` so `D9`/`D10` have zero timer conflict; document `D11` sharing constraint with Timer2.

### 2.3 Transmitter Firmware (`cerebralux_tx`, Arduino Uno / Nano / RP2040)

* Clean newline-delimited JSON or human-readable ASCII CLI over USB Serial (`115200 baud`), e.g.:
  * `SET ON=10 OFF=90 CH=1 INT=255 DUR=300` → `OK`
  * `START` / `STOP` / `PULSE 10 90 255` / `PING` → `OK {"fw":"2.0.0","proto":"ir-crc8"}`
* Supports **hardware TTL trigger input** (e.g., Arduino Pin 2 rising edge) to fire `CMD_QUICK_START` with deterministic low latency from external neuroscience rigs (EthoVision, Med-Associates, Open Ephys, NI-DAQ, Bonsai).

---

## 3. Host Control Software Architecture (`software/cerebralux_app/`)

### 3.1 Architecture & Transport Abstraction

Build a clean Python 3.11+ package (`cerebralux`) with pluggable hardware backends so **Phase 3 BLE hardware drops right into the exact same UI and experiment engine**:

```text
software/cerebralux_app/
├── src/cerebralux/
│   ├── protocol.py          # CRC-8 IR frame encoder/decoder + validation
│   ├── transports/
│   │   ├── base.py          # Abstract StimulatorTransport interface
│   │   ├── serial_ir.py     # USB Serial -> Arduino IR transmitter (v1.x / v2_ir)
│   │   ├── ble.py           # Stub / Phase 3 BLE (bleak) backend
│   │   └── mock.py          # Simulated probe for CI, demos & offline testing
│   ├── sequencer.py         # Multi-epoch experiment runner (Baseline -> Stim -> Post)
│   ├── closed_loop.py       # Event-triggered stimulation (TTL, lever, socket/OSC/Bonsai)
│   ├── logger.py            # Timestamped CSV + JSONL experiment audit log
│   ├── cli.py               # Scriptable CLI for headless lab automation
│   └── gui/                 # Modern desktop UI (PySide6 / CustomTkinter) + optional WebSerial page
└── tests/
```

### 3.2 Core Features

1. **Interactive Control Panel:**
   * Parameter sync between **ON/OFF (ms)** and **Frequency (Hz) + Pulse Width (ms) / Duty Cycle (%)** — edit either pair and the other updates automatically.
   * Channel selector (`Blue / ChR2`, `Green / eNpHR / ArchT`, `Red / ReaChR / Chrimson`) + `0–100%` intensity slider + probe address (`0–15`).
   * Real-time waveform & optical power preview plot (incorporating optional per-probe calibration factor in `mW/mm²`).
2. **Experiment Protocol Sequencer:**
   * Define reproducible multi-phase blocks in YAML/JSON (e.g., the published paper's `5 min OFF → 5 min ON @ 10 Hz, 10 ms → 5 min OFF` paradigm) with live countdown timer, pause/abort, and audible/visual cues.
   * Automatically writes a timestamped session log (`logs/YYYYMMDD_HHMMSS_<subject_id>.csv` + metadata `.json`) capturing every parameter change, command sent, and trigger event for reproducible analysis.
3. **Closed-Loop Behavioral Triggering (Modernizing `OptoLeverFeb13th.m`):**
   * Re-implement and generalize the operant lever-press paradigm from `archive/legacy_prototypes/OptoLeverFeb13th.m`:
     * Configurable fixed-ratio / progressive-ratio press count, delay, refractory/cooldown window, and parameter incrementation over time or activations.
     * Supports multiple trigger sources: Arduino digital/analog input (lever/beam-break), UDP/ZeroMQ/OSC network triggers (for **Bonsai**, **DeepLabCut-Live**, or **EthoVision** real-time ROI tracking), and manual keyboard hotkeys.
     * Automatically exports clean event timelines and summary metrics (lever presses, refractory presses, inter-press intervals) to CSV/Parquet instead of Windows-only `xlswrite`.
4. **Optional Zero-Install WebSerial Frontend (`software/web/`):**
   * A single-page static HTML/JS WebSerial app (Chrome/Edge) talking to the same `115200 baud` CLI protocol — lets labs run CerebraLux from any laptop without installing Python or drivers.

---

## 4. Verification & Testing Plan

1. **Automated Software Tests (`pytest`):**
   * 100% coverage on CRC-8 framing, edge-case timing math, protocol sequencer state transitions, refractory/progressive-ratio closed-loop logic, and CSV/JSON logger output using `MockTransport`.
2. **Hardware-in-the-Loop (HIL) Benchtop Tests:**
   * Oscilloscope capture on `D9`/`D10`/`D11` verifying frequency accuracy (`< ±0.5%` at 1, 5, 10, 20, 40 Hz), pulse width accuracy, `31 kHz` PWM carrier cleanliness, and zero missed `STOP` commands during active pulsing.
   * Multimeter / PPK2 current profile confirming sleep-mode current drop (`< 0.5 mA` total system idle vs `~12 mA` in v1.0) and reliable wake from IR command.
   * Fluorescent-light stress test verifying CRC-8 rejects ambient noise with zero false triggers over 1 hour.
