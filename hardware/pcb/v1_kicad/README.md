# CerebraLux v1.0 KiCad Recovery Package

Reconstructed 1:1 from [`hardware/pcb/v1_eagle/Optogenetics_PCB_ATMega328p.brd`](../v1_eagle/Optogenetics_PCB_ATMega328p.brd) and Manual Fig. 10 (`PowerIR-v11`).

## Contents

* [`headstage/`](headstage/)
  * `cerebralux_v1_headstage.kicad_pro`, `.kicad_sch`, `.kicad_pcb` — Native KiCad 8/9 project for the `15.0 × 15.0 mm` double-sided headstage PCB (`ATmega328P-AU`, `TSOP75438TT`, `AAAF5051-04` 5050 RGB LED, `16 MHz` crystal, `C1/C2`, `R1–R3`, `JP1`).
  * `gerbers/cerebralux_v1.0_gerbers.zip` — RS-274X Gerbers + Excellon drill file extracted directly from the EAGLE `.brd` copper traces, pads, vias, mask, silkscreen, and board outline. *(Tip: if fabricating from KiCad directly, open `cerebralux_v1_headstage.kicad_pcb`, press `B` to refill the top/bottom `GND` copper pour zones, and re-plot Gerbers.)*
  * `pcb_v1_visual_verification.png` — Side-by-side Top (`F.Cu`) and Bottom (`B.Cu`) copper/pad/silkscreen render verified 1:1 against Figs. 14–16 of the published *Neurophotonics* paper.
* [`ir_transmitter/`](ir_transmitter/)
  * `powerir_v11_transmitter.kicad_pro`, `.kicad_sch`, `.kicad_pcb` — Reconstructed Max IR LED booster (`2N3904`, `330 Ω`, `56 Ω`, `950 nm` IR LED) matching Manual Fig. 10.
* [`bom_v1.0.csv`](bom_v1.0.csv) — Consolidated Bill of Materials covering Headstage PCB, Power, Optics, Mechanical, IR Transmitter, and Programming Tooling with 2026 lifecycle/replacement notes.
* [`scripts/convert_eagle_to_kicad.py`](scripts/convert_eagle_to_kicad.py) — Deterministic generator script used to produce all files above from the original EAGLE `.brd` XML.
