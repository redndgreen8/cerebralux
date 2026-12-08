# CerebraLux Implementation Plan & Roadmap

This directory contains the engineering specifications for recovering the published **CerebraLux v1.0** open-source release (*Neurophotonics*, 2017) and upgrading it into a modern, reliable **v2.0** wireless optogenetics platform.

---

## Phase Overview

```mermaid
flowchart LR
    P0["Phase 0\nRepo Cleanup & Audit\n(COMPLETE)"]
    P1["Phase 1\nv1.0 Full Recovery\n(CAD, KiCad, GUI, FW)"]
    P2["Phase 2\nSoftware & Firmware\nModernization"]
    P3["Phase 3\nCerebraLux v2.0\nHardware Redesign"]

    P0 --> P1
    P1 --> P2
    P1 --> P3
    P2 --> P3
```

| Phase | Document | Primary Objective | Hardware Required |
| :--- | :--- | :--- | :--- |
| **Phase 0** | *(Completed in initial commit)* | Clean directory layout, deduplicate 6 Word manuals, scrub PO PII, extract verbatim `.ino` sketches & figures, add `README` & `LICENSE`. | None |
| **Phase 1** | [`phase-1-v1-recovery.md`](phase-1-v1-recovery.md) | Make v1.0 100% reproducible again: verified firmware builds, KiCad schematic/Gerbers/BOM reconstructed from `.brd`, parametric CAD (`HB_B10`, spoilholder, stereotaxic adapter), and a working Python 3 v1.0 GUI with Intensity slider. | Optional (for caliper test-fit) |
| **Phase 2** | [`phase-2-software-firmware-modernization.md`](phase-2-software-firmware-modernization.md) | Replace fragile v1.0 firmware & GUI with a non-blocking, CRC-framed, sleep-capable firmware + modern desktop/WebSerial control app with protocol sequencing, RGB channel selection, session logging, and closed-loop behavioral triggers. | Arduino Uno + v1.0 PCB (or simulator) |
| **Phase 3** | [`phase-3-hardware-v2-redesign.md`](phase-3-hardware-v2-redesign.md) | Redesign the headstage PCB and optics to fix every v1.0 electrical/optical flaw: constant-current LED drive, BLE 5.x (or 8 MHz IR v2), LiPo UVLO protection, keyed power/pogo charging, SWD/UPDI pads for turnkey PCBA, and SLA-printable/bilateral baseplates. | New PCB fab + benchtop & *in vivo* validation |

---

## Performance & Architecture Comparison Target

| Metric | Published v1.0 (2017) | Phase 1–2 (Upgraded v1.x) | Phase 3 (Target v2.0) |
| :--- | :--- | :--- | :--- |
| **Total Weight** | `2.8 g` (`0.5 g` implant + `2.3 g` headstage) | `2.8 g` (unchanged) | `≤ 1.8–2.2 g` (`≤ 0.4 g` implant) |
| **Wireless Link** | 38 kHz IR (`1.8 m`, line-of-sight, fluorescent noise) | 38 kHz IR w/ CRC + multi-LED emitter array | BLE 5.x (`> 10 m`, NLOS, multi-animal IDs) *or* IR v2 |
| **Optical Output Stability** | Droops `~10% / 10 min` with battery voltage | Same (hardware-limited) | `< ±2%` flat output via constant-current driver |
| **Optical Coupling Efficiency** | `10.6%` (`0.82 mW` / `4.2 mW/mm²` @ 500 µm) | Same | `≥ 25–40%` (micro-SMD LED + tight SLA/CNC alignment) |
| **Battery Protection & Runtime** | Unprotected 20 mAh LiPo, `~35–50 min`, degrades after ~10 cycles | Extended standby via AVR sleep | Hardware UVLO cutoff + CC driver, `≥ 60–90 min`, `> 200` cycles |
| **MCU Flashing / Assembly** | Pre-flash bare TQFP-32 in ZIF socket + manual hot-air reflow | Same (v1.0 PCB) | Turnkey PCBA (JLCPCB/PCBWay) + onboard pogo programming pads |
| **Host Control Software** | Broken Python 2.7 Tkinter script | Cross-platform Python 3 / WebSerial + sequencer + closed-loop | Unified app supporting both IR (v1.x) and BLE (v2.0) |
| **Baseplate Manufacturing** | 2-sided CNC milling of HDPE on Othermill (`~1 hr`) | Parametric STEP/STL (CNC or black SLA resin) | Black biocompatible SLA resin / unilateral & bilateral variants |
