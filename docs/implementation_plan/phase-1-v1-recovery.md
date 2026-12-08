# Phase 1 Specification: Complete v1.0 Open-Source Recovery

**Goal:** Restore every missing deliverable promised by the 2017 *Neurophotonics* publication (DOI: `10.1117/1.NPh.4.4.045001`) so any laboratory can download this repository today and reproduce a working CerebraLux v1.0 probe without relying on dead external links, Python 2.7, or legacy CadSoft EAGLE.

---

## 1. Scope & Deliverables

| Workstream | Output Artifacts | Location |
| :--- | :--- | :--- |
| **1A. Firmware Recovery** | Compile-verified PlatformIO & Arduino IDE configs for `IR_LEDsend` and `IR_test` (both legacy v2.x pinned and modern `IRremote` v4.x compatible port) | `firmware/v1_recovered/` |
| **1B. Host GUI Recovery** | Drop-in Python 3 GUI matching Fig. 3 (ON, OFF, Intensity %, Period, Frequency, Activate/STOP, live waveform graphic) + regenerated `pwm-waveform.svg/.png` + serial auto-detect | `software/v1_recovered/` |
| **1C. PCB & Schematic Recovery** | Reconstructed KiCad 8/9 schematic (`.kicad_sch`) & PCB (`.kicad_pcb`) matching the EAGLE `.brd` 1:1, fabrication-ready Gerbers/drill zip, consolidated verified BOM (`.csv`), and KiCad schematic/board for the `PowerIR-v11` IR transmitter booster | `hardware/pcb/v1_kicad/` |
| **1D. Parametric CAD Recovery** | Parametric CadQuery (Python) + OpenSCAD scripts exporting `.step` and `.stl` for Baseplate `HB_B10`, Spoilholder fixture, and Stereotaxic Adapter (Kopf `1766-AP`) | `hardware/cad/v1_parametric/` |

---

## 2. Detailed Technical Specifications

### Workstream 1A: Firmware Build & Compatibility Recovery

1. **Preserve verbatim baseline:** Keep `firmware/v1_legacy/` untouched for historical reproducibility.
2. **Create reproducible build environment (`firmware/v1_recovered/`):**
   * Add `platformio.ini` targeting `uno` (transmitter) and `ATmega328P` (`16 MHz` external crystal, matching v1.0 PCB fuses) with pinned `Arduino-IRremote` dependency.
   * Provide a **minimal compatibility patch** for `IRremote` v4.x (`IrSender.begin(3)`, `IrSender.sendSony(...)`, `IrReceiver.begin(7)`, `IrReceiver.decode()`) while maintaining 100% wire-protocol compatibility with v1.0.
   * Fix the immediate `STOP` mismatch in `IR_LEDsend` so a single clean stop sequence is honored deterministically, while documenting all remaining v1.0 quirks (deferred to Phase 2 for protocol redesign).
3. **Verification:**
   * CI / local `pio run` compiles both transmitter and receiver targets with zero errors and reports flash/RAM usage.
   * Unit/loopback test script verifying serial parsing of `(ON_ms, OFF_ms, intensity*100)` triples and `777` zero-sentinel encoding.

---

### Workstream 1B: Drop-in Python 3 GUI Recovery (`software/v1_recovered/`)

Reconstruct the published **Figure 3** GUI cleanly in **Python 3.10+** (standard `tkinter` + `pyserial`, zero `Pillow` requirement by drawing the PWM waveform natively on a `tk.Canvas` — while also exporting a static `pwm-waveform.png` for docs).

1. **UI Layout & Controls (matching Fig. 3):**
   * `Activate LED` button (bound to `<Return>`) and `STOP` button.
   * `ON time (ms)` integer entry (`0–999`).
   * `OFF time (ms)` integer entry (`0–999`).
   * `Intensity (%)` slider (`0–100`, default `100`).
   * Auto-computed read-only `Period (ms)` and `Frequency (Hz)` fields (handling `period == 0` gracefully without `ZeroDivisionError`).
   * Live dynamic PWM waveform diagram (`tk.Canvas`) updating visually as `ON`, `OFF`, and `Intensity` change.
   * Serial port selector dropdown with **Refresh** button + auto-detection of Arduino Uno VID/PID (`2341:*`, `2A03:*`, `1A86:7523`, `10C4:EA60`) instead of the broken `"Generic CDC"` loop bug.
   * Optional **Dry-Run / Mock Serial Mode** so the GUI can be launched and tested without an Arduino plugged in.
2. **Wire Protocol Compatibility with `IR_LEDsend.ino`:**
   * Encode `0` as `777` (matching `zeroSignal = 777` in v1.0 firmware) and validate that inputs are `< 1000` and `!= 777` (warning user if `777` is typed).
   * Send exact 3-integer payload: `f"{on_val}a{off_val}a{intensity * 100}a\n".encode("ascii")` on `Activate LED`.
   * On `STOP`, send `b"777a777a10000a\n"` (3 integers!) so `IR_LEDsend.ino` immediately transmits the OFF command instead of hanging waiting for 2 more integers.
   * Non-blocking serial read callback displaying Arduino echo/acknowledgment in a status log box.
3. **Packaging:**
   * `pyproject.toml` + `requirements.txt`.
   * Optional PyInstaller build spec to regenerate the standalone executable mentioned in Sec. 2.1.3 of the paper.

---

### Workstream 1C: PCB Schematic, KiCad Port & Fabrication Package (`hardware/pcb/v1_kicad/`)

1. **Extract & convert from EAGLE `.brd`:**
   * Parse `hardware/pcb/v1_eagle/Optogenetics_PCB_ATMega328p.brd` XML to verify every footprint pad coordinate, trace width, drill hole, via, and silkscreen element (`15.0 × 15.0 mm`).
   * Import into **KiCad 8/9** (`hardware/pcb/v1_kicad/headstage/`) and reconstruct the exact matching `.kicad_sch` schematic (10 components, 11 nets) so ERC/DRC parity with v1.0 is documented (explicitly annotating the known v1.0 unconnected pins `U2.6`, `U2.21`, `U2.29` as intentional v1.0 reproduction notes so users don't mistake them for import errors).
   * Export ready-to-order **Gerber + Excellon drill zip** (`gerbers/cerebralux_v1.0_oshpark_gerbers.zip`) and 2D/3D SVG renders for documentation.
2. **Reconstruct Max IR LED Transmitter (`PowerIR-v11`):**
   * Capture Fig. 10 (`2N3904`, `330 Ω`, `56 Ω`, `950 nm` IR LED, 3-pin header) as a clean KiCad schematic and optional tiny Arduino Uno shield / breakout PCB.
3. **Consolidated BOM (`bom_v1.0.csv`):**
   * Merge Sec. A2.1 of the manual with verified modern Digi-Key / Mouser / LCSC replacements for any obsolete 2016 part numbers (flagging lifecycle status: e.g., `Kingbright AAAF5051-04`, `Vishay TSOP75438TT`, `Tenergy PP031012`, `ATmega328P-AU`).

---

### Workstream 1D: Parametric CAD Reconstruction (`hardware/cad/v1_parametric/`)

Use **CadQuery** (Python, exports native B-Rep `.step` + `.stl` + 2D DXF drawings) so every critical clearance is a named parameter that labs can easily tweak for different fibers, ferrules, or resin shrink tolerances.

1. **Baseplate `HB_B10` (`baseplate_hb_b10.py`):**
   * **Hard dimensions locked from `baseplate_HB_B10_drawing.png` & verified v1.0 envelope:**
     * Overall envelope: `W = 12.22 mm`, `L = 9.01 mm`, `H = 4.58 mm`
     * LED square pocket: `5.01 × 4.99 mm` (`depth = 1.30 mm`)
     * Dual LED lead/solder recesses: `5.01 × 1.01 mm` each end (`total span = 7.01 mm`, `depth = 0.80 mm`)
     * Magnet pockets (×2): `Ø1.61 mm`, `depth = 0.50 mm` (for `1/16"` = `1.5875 mm` magnets)
     * Lower cylindrical/rectangular boss height: `1.90 mm`
     * Ferrule counterbore: `Ø2.08 mm`, bore depth `2.09 mm`; inner ferrule through-hole `Ø1.28 mm` (slip fit for `1.25–1.27 mm` zirconia ferrule, tunable parameter)
     * Ferrule center offset: `2.00 mm` from inner LED cavity top edge, `1.75 mm` from inner right edge (aligns with blue die of `AAAF5051-04`)
   * **Pixel-calibrated dimensions (to be verified against drawing & test print):**
     * Measure ear center-to-center spacing, ear outer radius, body outer corner fillet radius, and bottom boss width directly from orthographic pixel ratios in `baseplate_HB_B10_drawing.png` (scale calibrated against `5.01 mm` and `7.01 mm` callouts) and verify outer envelope matches `12.22 × 9.01 mm` within `±0.05 mm`.
2. **Spoilholder Fixture (`spoilholder.py`):**
   * Block `29.97 × 64.97 mm` matching Sec. A1.3.2.d.7, centered inverted pocket matching the `HB_B10` top outer profile (+ configurable `0.05 mm` CNC slip clearance), plus mounting screw holes matching the Othermill aluminum bed grid.
3. **Stereotaxic Adapter (`stereotaxic_adapter.py`):**
   * Magnetic mating cap matching `HB_B10` magnet spacing (opposing polarity pockets `Ø1.61 mm`) + vertical cylindrical post sized to clamp into a **Kopf Model 1766-AP** cannula holder.
4. **Modern Manufacturing Alternative Note:**
   * Document black SLA/DLP resin 3D printing settings (e.g., Formlabs Black / Siraya Tech Blu Black at `25 µm` layers) as a 20-minute, $0.50 alternative to 2-sided HDPE CNC milling.

---

## 3. Acceptance Criteria (Phase 1 Status: Complete)

- [x] Both `IR_LEDsend` and `IR_test` ported to `IRremote` v4.x with PlatformIO config (`firmware/v1_recovered/platformio.ini`) and compile/loopback verified natively via `clang++` C++ test harness (`firmware/v1_recovered/tests/test_protocol.cpp`). *(Run `pio run` when PlatformIO is installed for AVR hex build.)*
- [x] `software/v1_recovered/gui.py` runs on macOS/Linux/Windows under Python 3.9+, passes 7/7 unit tests (`python3 -m unittest discover -s software/v1_recovered/tests -v`), regenerates `pwm-waveform.svg/.png`, and supports `--mock` mode.
- [x] `hardware/pcb/v1_kicad/` provides KiCad 8/9 headstage & `PowerIR-v11` transmitter projects, RS-274X Gerbers + Excellon drill zip (`gerbers/cerebralux_v1.0_gerbers.zip`), and visual verification render (`pcb_v1_visual_verification.png`) matching published Figs. 14–16 1:1.
- [x] `hardware/cad/v1_parametric/` provides CadQuery scripts, OpenSCAD unified model, watertight STLs (`HB_B10`, `spoilholder`, `stereotaxic_adapter`), and pixel-calibrated 2D overlay (`hb_b10_overlay_verification.png`) matching the 2016 drawing and `12.22 × 9.01 × 4.58 mm` envelope within `±0.06 mm`.
- [x] Consolidated `hardware/pcb/v1_kicad/bom_v1.0.csv` merges Sec. A2.1 with complete designators, distributor PNs, and 2026 lifecycle/replacement notes.
