# Historical Project Archive

This folder preserves early pre-publication benchtop and prototype artifacts (Nov 2015 – Feb 2016) that predate the final published CerebraLux v1.0 release.

## Contents

### 1. Benchtop Oscilloscope Captures (`capstone_led_outputs_2016-01-26/`)
Agilent DSO-X 2014A captures verifying early PWM LED output:
* `scope_1.png` (Nov 21, 2015): `9.999 Hz`, `100.01 ms` period, `~5 ms` pulse, `4.62 Vpp`
* `scope_2.png` / `scope_2.csv` (Jan 27, 2016): `9.997 Hz`, `100.03 ms` period, 50% duty, `1.73 V` amplitude
* `scope_3.png` / `scope_3.csv` (Jan 27, 2016): `5.0000 Hz`, `200.00 ms` period, 50% duty, `1.73 V` amplitude
* `scope_4.png` / `scope_4.csv` (Jan 27, 2016): `1.0002 Hz`, `999.8 ms` period, 50% duty, `1.75 V` amplitude

### 2. Sanitized Early Prototype Part List
* [`digikey_po_2016-02-23_redacted.csv`](digikey_po_2016-02-23_redacted.csv) — Machine-readable extraction of 4 early prototype electronic parts (`16 MHz` crystal, side-view `TSOP75438WCT-ND`, `20 pF` 0402 caps, `47 kΩ` 0402 resistors). For the complete published v1.0 BOM, see [`hardware/pcb/v1_kicad/bom_v1.0.csv`](../hardware/pcb/v1_kicad/bom_v1.0.csv).

### 3. Legacy Pre-Publication Prototypes (`legacy_prototypes/`)
* [`legacy_prototypes/OptoLeverFeb13th.m`](legacy_prototypes/OptoLeverFeb13th.m) — Early MATLAB closed-loop operant lever-press script reading an analog pressure sensor on an Arduino Uno and toggling an optoprobe via `HC-06` Bluetooth (`'a'`/`'b'` commands) with progressive ratio increments, refractory windows, and Excel logging. *(Reference inspiration for Phase 2 closed-loop behavioral triggering.)*
* [`legacy_prototypes/motor_gui_mockup.py`](legacy_prototypes/motor_gui_mockup.py) — Unfinished 34-line Python 3 Tkinter UI mockup for a motor controller (`Start`, `EMERGENCY STOP`, frequency/direction dropdowns; no callbacks).
