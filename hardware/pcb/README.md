# CerebraLux PCB Hardware

## Current Contents

* [`v1_kicad/`](v1_kicad/README.md) — **Recovered KiCad 8/9 package** (headstage `.kicad_pro`/`.kicad_sch`/`.kicad_pcb`, RS-274X Gerbers + Excellon drills, Top/Bottom visual verification render, `PowerIR-v11` IR transmitter breakout, and consolidated [`bom_v1.0.csv`](v1_kicad/bom_v1.0.csv)).
* [`v1_eagle/Optogenetics_PCB_ATMega328p.brd`](v1_eagle/Optogenetics_PCB_ATMega328p.brd) — Original CadSoft EAGLE 7.3.0 XML board layout (`15.0 × 15.0 mm`, silkscreen `capstonegroupf v1.0`), verified to match Figs. 5 and 14–16 of the published *Neurophotonics* paper.

### Verified v1.0 Netlist (Extracted from `.brd`)

| Signal | Connections | Notes |
| :--- | :--- | :--- |
| `3V7` | `JP1.1` ↔ `U$2.VS` ↔ `U2.4 (VCC)` ↔ `U2.18 (AVCC)` | `U2.6 (VCC)` unconnected |
| `GND` | `JP1.2` ↔ `U$2.GND1` ↔ `U2.3` ↔ `U2.5` ↔ `C1.2` ↔ `C2.2` ↔ `LED.4/5/6` | `U2.21 (GND)` unconnected |
| `N$1` | `U2.11 (PD7 / D7)` ↔ `U$2.OUT` | Matches `RECV_PIN = 7` |
| `N$8` / `N$3` | `U2.13 (PB1 / D9)` ↔ `R1` ↔ `LED.3` | Matches `LED_PIN = 9` (blue) |
| `N$2` / `N$6` | `U2.14 (PB2 / D10)` ↔ `R2` ↔ `LED.1` | Wired on PCB; unused in v1.0 firmware |
| `N$4` / `N$7` | `U2.15 (PB3 / D11)` ↔ `R3` ↔ `LED.2` | Wired on PCB; unused in v1.0 firmware |
| `XTAL1` / `XTAL2` | `U2.7 (PB6)` ↔ `Q1.1` ↔ `C1.1`; `U2.8 (PB7)` ↔ `Q1.3` ↔ `C2.1` | 16 MHz crystal (`FA-20H`) + 20 pF |

### Known v1.0 Electrical Limitations (Addressed in Phase 3)

* ATmega328P clocked at `16 MHz` on a `3.7 V` LiPo (out of datasheet SOA below `3.78 V`).
* No decoupling capacitors on `VCC`/`AVCC`/`AREF` and no Vishay-recommended RC supply filter on `TSOP75438TT`.
* `U2.6 (VCC)`, `U2.21 (GND)`, and `U2.29 (RESET)` left unconnected.
* No on-board ICSP programming pads (requires bare-chip TQFP-32 ZIF pre-flashing before reflow).
* Unregulated direct-GPIO LED drive + unprotected LiPo causes ~10% optical droop per 10 min and rapid cell degradation.

See [`docs/implementation_plan/phase-1-v1-recovery.md`](../../docs/implementation_plan/phase-1-v1-recovery.md) (KiCad conversion & Gerber recovery) and [`phase-3-hardware-v2-redesign.md`](../../docs/implementation_plan/phase-3-hardware-v2-redesign.md) (v2.0 PCB redesign).
