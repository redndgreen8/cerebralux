# Phase 3 Specification: CerebraLux v2.0 Hardware Redesign

**Goal:** Redesign the CerebraLux headstage PCB, optical assembly, and charging/programming workflow using modern 2026-era off-the-shelf components and turnkey PCBA services — fixing every electrical, optical, and ergonomic flaw found in the v1.0 design while keeping per-headstage cost low (`< $20–35` assembled) and total weight **lighter than v1.0** (`≤ 2.0 g`).

---

## 1. Root-Cause Engineering Fixes vs. v1.0

| v1.0 Hardware Flaw | Impact in 2017 Paper | v2.0 Redesign Requirement |
| :--- | :--- | :--- |
| ATmega328P @ `16 MHz` on `3.7 V` LiPo | Out-of-spec overclocking below `3.78 V`; brownouts on battery sag | Native `1.8–3.6 V` MCU clocked safely inside datasheet SOA |
| Direct GPIO + `20 Ω` resistor LED drive | `~10%` optical power droop every `10 min` (Fig. 7); battery-cycle dependent irradiance | Dedicated **constant-current LED driver** (buck/boost or regulated current sink) → `< ±2%` irradiance stability across full discharge |
| No decoupling caps / no Vishay IR RC filter | Noise sensitivity & erratic IR range | Proper `0.1 µF` + `4.7 µF` ceramic decoupling on every rail + RC filter if IR |
| Unconnected `VCC`/`GND`/`RESET` pins | Floating reset risk, poor return paths | Full power/ground plane (`4-layer` or clean `2-layer` solid GND pour), `10 kΩ` reset pull-up, full ERC/DRC sign-off |
| No programming pads on PCB | Required `$100+` TQFP ZIF socket + manual bare-chip flashing before hot-air reflow | **Tag-Connect / pogo-pin pads** (`SWD` or `UPDI`) on PCB → flash *after* turnkey SMT assembly (JLCPCB/PCBWay) |
| Unprotected bare-tab LiPo on unkeyed 2-pin header | Reverse-polarity hazard; cells over-discharged and degraded after `~10` cycles | Keyed micro-connector (e.g., `JST-SH` / `Molex PicoBlade` / magnetic pogo) + onboard LiPo protection IC (`DW01`/integrated UVLO at `3.0 V`) or protected cell |
| Large 5050 RGB LED (`10.6%` butt-coupling) | Wastes ~89% of LED optical power as heat & stray light | Compact high-radiance micro-SMD LED (`1616` / `2020` / `0603` flip-chip blue `465–470 nm`, or dual-die blue/red) centered tightly over ferrule |
| Line-of-sight IR (`1.8 m`, fluorescent interference) | Fails in opaque mazes, nesting chambers, or bright room lights | Primary track: **BLE 5.x** (`> 10 m`, NLOS, bidirectional telemetry); Secondary ultra-low-cost track: **IR v2** |

---

## 2. Two-Track Architecture Trade-Study

Before committing to layout, choose (or build both as modular siblings sharing the same baseplate footprint):

### Track A (Recommended): CerebraLux v2.0-BLE (Wireless 2.4 GHz / BLE 5.x)
* **MCU/Radio:** **Nordic nRF52840** (or **nRF52832** / **nRF54L15** in QFN/WLCSP, or ultra-compact certified module like **Raytac MDBT50Q-U** / **u-blox ANNA-B112** `6.5 × 6.5 mm` with integrated antenna — eliminates RF tuning and FCC/EMC headaches!).
* **Advantages:**
  * Non-line-of-sight (`> 10 m` through opaque mazes, tunnels, and home cages).
  * Immune to fluorescent/ambient room lighting.
  * Multi-animal simultaneous control (independent stimulation patterns for 4–8 mice in social behavior arenas).
  * **Bidirectional telemetry:** Headstage reports live battery voltage (`mV`), temperature, active stimulation state, and command ACKs back to the host app.
  * Native connection from any laptop/tablet running Phase 2 software (`bleak` or WebBluetooth) — **no Arduino Uno transmitter hardware required!**
* **Size & Weight Target:** `12 × 14 mm` PCB (`~0.5 g`), `30–40 mAh` protected LiPo (`~0.9–1.1 g`), total headstage `~1.8–2.1 g`.

### Track B (Ultra-Low-Cost Companion): CerebraLux v2.0-IR
* **MCU:** **ATtiny1616 / ATtiny3216** (3×3 mm VQFN-20, `1.8–5.5 V` native, internal calibrated `8/10 MHz` oscillator — **eliminates external crystal + load caps**), flashed via single-pin **UPDI** pad.
* **IR Receiver:** Vishay `TSOP75438TT` (or lower-power `TSOP36438` `0.35 mA`) with mandatory `100 Ω + 4.7 µF` supply filter.
* **Advantages:** Ultra-low BOM (`< $8/headstage`), tiny `10 × 12 mm` footprint (`~1.2–1.5 g` with battery), drops directly into Phase 2 `v2_ir` multi-LED IR array transmitter setups.

---

## 3. Core Subsystem Specifications (Shared Across Tracks)

### 3.1 Constant-Current Optical Driver
* **Topology:** Miniature SOT-23 / DFN constant-current LED driver or boost-regulated current sink (e.g., **TI TPS61165** / **AL5809** / **AP5724** / **CAT4104** / low-dropout NMOS + op-amp/precision current regulator) delivering programmable `5–50 mA` independent of battery voltage (`3.2–4.2 V`).
* **Target Irradiance:** `≥ 5–15 mW/mm²` at the tip of a `200 µm` or `400 µm` NA `0.39–0.50` fiber (enabling **smaller, less invasive fibers** than v1.0's `500 µm` fiber!).
* **Thermal Limit:** Limit continuous duty cycle / temperature rise at the skull baseplate to `< +1.5 °C` over 5 min continuous stimulation (measured with FLIR thermal camera + micro-thermocouple).

### 3.2 Power, Battery & Charging
* **Cell:** Protected `3.7 V, 30–40 mAh` LiPo (`~10 × 12 × 3 mm`, `< 1.0 g`) with built-in PCM (over-discharge cutoff at `3.0 V`, over-current protection).
* **Connector:** Keyed ultra-miniature connector (e.g., `JST-SUR` 0.8 mm pitch or `Molex Pico-EZmate`) OR **integrated magnetic charging dock** using an onboard miniature linear charger (`MCP73831` / `BQ25120A` set to `20 mA` charge current) so researchers never unplug fragile battery wires — just snap the headstage onto a USB-C charging cradle!
* **Power Switch / Deep Sleep:** Software deep sleep (`< 5 µA` BLE wake-on-button/reed-switch or low-duty advertising) + hardware reed switch or tiny slide switch for storage.

### 3.3 Manufacturing & Turnkey PCBA (`hardware/pcb/v2_kicad/`)
* Designed in **KiCad 8/9**, 4-layer `0.8 mm` FR4 (saves weight vs standard `1.6 mm` FR4 and provides clean GND plane + RF impedance control).
* Component selection restricted to standard **JLCPCB / Digi-Key active SMT parts** (`0402` passives minimum) so labs order fully populated boards (`$5–15/board` in qty 5–10) with **zero manual SMD soldering**.
* Single-sided SMT option (all ICs on top; only the LED + alignment pads on bottom) or automated double-sided reflow with pick-and-place (`CPL`) and BOM files included in repo.
* Include a matching **3D-printed pogo-pin programming & charging jig** (CadQuery `.step`/`.stl`).

### 3.4 Mechanical & Optical CAD v2.0 (`hardware/cad/v2_parametric/`)
* **Material:** Opaque **black biocompatible SLA/DLP resin** (or CNC black Delrin/PEEK) eliminating white-HDPE light leakage (Fig. 8B) and reducing fabrication time from 1 hr CNC milling to 15 min batch printing (20 baseplates per print!).
* **Variants (generated from one parametric CadQuery codebase):**
  1. `unilateral_200um` / `unilateral_400um` (standard single-fiber ferrule `1.25 mm` LC)
  2. `bilateral` (dual-LED / dual-ferrule with configurable M/L spacing, e.g., `±0.5 mm` to `±2.5 mm` — addressing Sec. 4.5 of the paper!)
  3. `multi_wavelength` (dual-die blue `470 nm` + red `625 nm` or green `530 nm` aligned to a shared fiber or dual fibers)
  4. Matching **3D-printed stereotaxic adapter** (Kopf `1766-AP` & universal rod clamp) and **protective dust cap** for home-cage housing when electronics are detached.

---

## 4. Verification & Validation Plan

| Stage | Test | Pass Criterion |
| :--- | :--- | :--- |
| **1. Electrical Bring-up** | Rail ripple, MCU clock/ble RF link, UVLO cutoff, charge curve | Clean `3.0 V` cutoff; charge terminates at `4.20 V ± 1%`; zero brownouts down to cutoff |
| **2. Optical Characterization** | Integrating sphere (e.g., Thorlabs `PM100D`) across 0–100% intensity & full discharge cycle (`10 Hz, 10 ms`) | `< ±2%` optical power droop across 90% of battery capacity; peak irradiance `≥ 10 mW/mm²` @ `400 µm` (or `≥ 5 mW/mm²` @ `200 µm`); runtime `≥ 60 min` |
| **3. Thermal Safety** | Thermocouple at ferrule tip & baseplate underside during `20 Hz, 10 ms` (20% duty) for `10 min` | Temperature rise `< 1.5 °C` at skull contact surface and `< 1.0 °C` at fiber tip |
| **4. Wireless & Timing** | End-to-end trigger latency & packet loss over `5 m` (NLOS & fluorescent room lights) | Latency `< 15 ms` (BLE) / `< 70 ms` (IR v2); `< 0.1%` packet loss; zero false triggers over 24 h |
| **5. Ergonomics & Mass** | Precision scale + mechanical drop/snap test | Permanently implanted optic `≤ 0.4 g`; detachable headstage `≤ 1.8 g` (total `≤ 2.2 g`); `> 500` magnetic attach/detach cycles |
| **6. *In Vivo* Validation** | Repeat D1-Cre × Ai27 (or equivalent ChR2) unilateral striatal turning paradigm (`5 min OFF / 5 min ON / 5 min OFF`) | Statistically significant contralateral rotations & locomotion during ON epoch with zero visual-leakage sham response |

---

## 5. Recommended Execution Order for Phase 3

1. **Decision Gate:** Confirm primary wireless track (**BLE 5.x** vs **IR v2** vs both) and preferred fiber diameter (`200 µm` vs `400 µm`).
2. **Schematic & Component Lock:** Finalize KiCad schematic, run ERC, verify real-time distributor stock (JLCPCB/Digi-Key).
3. **PCB Layout + Mechanical Co-Design:** Export PCB STEP into CadQuery to verify zero mechanical interference between baseplate, magnets, LED, and battery.
4. **Rev A Prototype Order (Qty 5):** Fabricate PCBs + SLA baseplates + pogo jig; execute benchtop tests 1–5 above.
5. **Rev B Polish & Open-Source v2.0 Release:** Incorporate benchtop findings, tag `v2.0.0`, publish updated assembly manual & preprint/methods note.
