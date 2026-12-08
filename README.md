# CerebraLux

**A low-cost, open-source, wireless probe for optogenetic stimulation in freely moving rodents.**

> **Reference Publication (Open Access, CC BY 3.0)**
> Dagnew et al. (2017). *CerebraLux: a low-cost, open-source, wireless probe for optogenetic stimulation.* **Neurophotonics**, 4(4), 045001. DOI: [`10.1117/1.NPh.4.4.045001`](https://doi.org/10.1117/1.NPh.4.4.045001)

---

## System Overview (Published v1.0)

CerebraLux splits the head-mounted probe into two magnetically coupled parts:

1. **Optic Component (`~0.5 g`, permanently implanted):** Machined or SLA-printed baseplate (`HB_B10`, `12.22 × 9.01 × 4.58 mm`), `1.25–1.27 mm` zirconia ferrule, `480/500 µm` NA 0.63 plastic optical fiber, and two `1/16"` alignment magnets.
2. **Electronic Component (`~2.3 g`, detachable):** `15 × 15 mm` double-sided PCB hosting an ATmega328P-AU MCU, Vishay `TSOP75438TT` 38 kHz IR receiver, Kingbright `AAAF5051-04` 5050 SMD RGB LED (bottom-mounted), 16 MHz crystal, and removable `3.7 V, 20 mAh` LiPo battery.
3. **Transmitter & Host Control:** Computer GUI connected over USB serial to an Arduino Uno driving a `950 nm` IR LED (via a `2N3904` transistor booster) using Sony 16-bit IR frames (`1.8 m` range).

---

## Repository Structure

```text
cerebralux/
├── docs/
│   ├── manual/                  # v1.0 Design & Operations Manual (Markdown + figures)
│   └── implementation_plan/     # Engineering specs for Phases 1–3 (v1.0 recovery → v2.0 redesign)
├── firmware/
│   └── v1_legacy/               # Verbatim published Arduino sketches (IR_LEDsend, IR_test)
├── software/
│   └── v1_legacy/               # Recovered legacy Python 2.7 Tkinter scripts
├── hardware/
│   ├── pcb/v1_eagle/            # Original EAGLE v1.0 PCB board layout (15 × 15 mm)
│   └── cad/reference/           # Baseplate HB_B10 2D drawing & spoilholder/adapter references
└── archive/
    ├── capstone_led_outputs_2016-01-26/  # Benchtop oscilloscope PNG/CSV captures
    ├── legacy_prototypes/       # Pre-IR Bluetooth/lever MATLAB script & early motor GUI mockup
    └── digikey_po_2016-02-23_redacted.csv  # Sanitized early prototype part list
```

---

## Recovery & Modernization Status

Full technical specifications for every phase live in [`docs/implementation_plan/`](docs/implementation_plan/README.md):

| Phase | Scope | Status | Spec |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Clean repo structure, deduplicate manuals, scrub PII/private files, extract verbatim firmware & figures, add `README`/`LICENSE` | **Complete** | — |
| **Phase 1** | Complete v1.0 open-source recovery: build-verified firmware, reconstructed KiCad schematic/Gerbers/BOM from `.brd`, parametric CAD (`HB_B10`, spoilholder, stereotaxic adapter), drop-in Python 3 GUI with Intensity slider | Planned | [phase-1-v1-recovery.md](docs/implementation_plan/phase-1-v1-recovery.md) |
| **Phase 2** | Software & firmware modernization: non-blocking state-machine firmware, framed CRC protocol, AVR sleep modes, multi-channel RGB control, modern Python 3 / WebSerial app with protocol sequencer & closed-loop behavioral triggers | Planned | [phase-2-software-firmware-modernization.md](docs/implementation_plan/phase-2-software-firmware-modernization.md) |
| **Phase 3** | CerebraLux v2.0 hardware redesign: BLE 5.x or ultra-low-cost IR v2 MCU, constant-current LED driver (zero battery optical droop), LiPo undervoltage protection, on-board programming pads for turnkey PCBA, black SLA resin / bilateral CAD | Planned | [phase-3-hardware-v2-redesign.md](docs/implementation_plan/phase-3-hardware-v2-redesign.md) |

---

## Quick Pointers

* **v1.0 Design & Operations Manual:** [`docs/manual/MANUAL.md`](docs/manual/MANUAL.md)
* **Published Paper (SPIE Open Access):** [`https://doi.org/10.1117/1.NPh.4.4.045001`](https://doi.org/10.1117/1.NPh.4.4.045001)
* **PCB board file (EAGLE v1.0):** [`hardware/pcb/v1_eagle/Optogenetics_PCB_ATMega328p.brd`](hardware/pcb/v1_eagle/Optogenetics_PCB_ATMega328p.brd)
* **Extracted v1.0 firmware:** [`firmware/v1_legacy/`](firmware/README.md)

---

## License

* **Software & Firmware:** MIT License
* **Hardware Designs & Documentation:** CC BY 4.0 (original *Neurophotonics* 2017 publication under CC BY 3.0)

See [`LICENSE`](LICENSE) for full details and third-party attributions.
