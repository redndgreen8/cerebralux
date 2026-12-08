# CerebraLux Host Software

## Current Contents

### Legacy Archive (`v1_legacy/`)

* [`v1_legacy/optogenetics_gui_py2.py`](v1_legacy/optogenetics_gui_py2.py) — Early Python 2.7 Tkinter GUI (`ON time`, `OFF time`, `Period`, `Frequency`, `Activate LED`, `STOP`).
* [`v1_legacy/optogenetics_gui_py2_wip.py`](v1_legacy/optogenetics_gui_py2_wip.py) — Incomplete work-in-progress iteration attempting to add a `Pulse Duration (ms)` field (contains syntax and runtime errors; preserved for historical reference only).

## Important Discrepancies vs. Published v1.0 Paper

Neither recovered Python 2.7 script matches the final GUI shown in **Figure 3** of the published paper:

1. **Missing `Intensity (%)` slider** — `IR_LEDsend.ino` expects **3 integers** (`ON_ms`, `OFF_ms`, `intensity * 100`), whereas `optogenetics_gui_py2.py` only sends 2 (`time1 + 'a' + time2 + 'a'`) and sends a single `777a` on `STOP`.
2. **Missing `pwm-waveform.png`** — Both scripts crash on launch because `Image.open("pwm-waveform.png")` is not present.
3. **Serial port detection bug** — `if "Generic CDC" in p[1]:` sits outside the `for p in ports:` loop, inspecting only the last enumerated serial port, and uses a legacy driver name.
4. **Python 2.7 End-of-Life** — Uses Python 2 `Tkinter`, `print` statements, and `str` serial writes.

See [`docs/implementation_plan/phase-1-v1-recovery.md`](../docs/implementation_plan/phase-1-v1-recovery.md) for the drop-in Python 3 v1.0 GUI recovery spec and [`phase-2-software-firmware-modernization.md`](../docs/implementation_plan/phase-2-software-firmware-modernization.md) for the modernized control suite.
