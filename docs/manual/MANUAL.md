# CerebraLux Design and Operations Manual (v1.0)

**CerebraLux: A Low-Cost, Open-Source, Wireless Probe for Optogenetic Stimulation**

> Converted to Markdown from the v1.0 Appendix manual of Dagnew et al., *Neurophotonics* 4(4), 045001 (2017), DOI: [`10.1117/1.NPh.4.4.045001`](https://doi.org/10.1117/1.NPh.4.4.045001) (CC BY 3.0).
> Original firmware sketches have been extracted into [`firmware/v1_legacy/`](../../firmware/v1_legacy/) and modernized in [`firmware/v1_recovered/`](../../firmware/v1_recovered/).

---

## Contents

1. [I. Baseplate](#i-baseplate)
   - [A. Design](#a-design)
   - [B. Materials](#b-materials)
   - [C. Milling](#c-milling)
   - [D. Assembly](#d-assembly)
   - [E. Stereotaxic Adapter](#e-stereotaxic-adapter)
2. [II. Electronics](#ii-electronics)
   - [A. Materials](#a-materials)
   - [B. Downloads & Source Code](#b-downloads--source-code)
   - [C. Programming the MCU](#c-programming-the-mcu)
   - [D. Building the PCB](#d-building-the-pcb)
   - [E. Battery](#e-battery)
3. [III. Operations Guide](#iii-operations-guide)

---

## I. Baseplate

### A. Design

The baseplate is the "landing pad" that aligns the LED and its controllers with the fiber-optic. Along with the fiber-optic and ferrule, the baseplate is permanently attached to the mouse's head. The top of the baseplate has a rectangular slot for the LED to fit into. Adjacent to the LED's slot are recesses to accommodate the LED leads and solder joints. The top face of the baseplate also has two cylindrical slots for magnets to be glued into; these magnets secure the electronic component onto the baseplate.

The hole for the fiber-optic ferrule is positioned so that when the LED is inserted face-down into the baseplate, the blue diode aligns with the fiber-optic (position determined with digital calipers). The ferrule of the fiber-optic also functions as a surface for the dental cement to adhere to.

### B. Materials

* **Baseplate stock:** High-density polyethylene (HDPE), white or black (black HDPE reduces light scatter). Any soft, lightweight plastic or metal may be used.
* **Fiber-optic:** `480/500 µm` diameter plastic optical fiber (Doric Lenses, NA 0.63) to maximize butt-coupled light collection without focusing optics.
* **Ferrule:** `1.25–1.27 mm` OD zirconia/ceramic ferrule (Doric Lenses) for polishing and handling.
* **Alignment magnets:** `1/16"` diameter magnets (Magnet4us Inc., `D0201N40`), glued in opposing polarity so the PCB attaches in only one orientation.

### C. Milling

The original baseplate was machined from HDPE on an Othermill tabletop CNC mill.

![Figure 1: Tools needed for milling](figures/fig01_milling_tools.jpg)

#### i. Downloads
1. **Autodesk Fusion 360** (or equivalent CAD/CAM software).
2. **OtherPlan** (Othermill CNC control software).
3. **3D Design Files:** `Baseplate (HB_B10)` and `Spoilholder` *(see [`hardware/cad/v1_parametric/`](../../hardware/cad/v1_parametric/README.md) for parametric CAD & STLs)*.

#### ii. Steps to Mill

##### 1. Milling the Spoilholder (Fusion 360 CAM)
![Figure 2: Spoilholder design](figures/fig02_spoilholder_design.png)

1. Open the Spoilholder file in Fusion 360 and switch to the **CAM** workspace.
2. Double-click `Setup1` → **Stock** tab → set `Height (Z)` to the measured stock thickness plus `~0.13 mm` for double-sided tape.
3. Right-click `Setup1` → **Generate Toolpath**.
4. Postprocess consecutive operations that share the same tool bit separately using postprocessor `othermill.cps — Generic Othermill (Otherplan)`:
   * First 3 operations: `1/8"` flat end mill
   * Last 2 operations: `1/16"` flat end mill

##### 2. Carrying Out Spoilholder Operations in OtherPlan
1. Open OtherPlan, connect Othermill over USB, click **Setup Material** → `HDPE` → `Custom Size` (add `~0.13 mm` to Z for tape).
2. Apply non-overlapping double-sided tape to the underside of the stock, leaving a pull tab, and press flush into the bed corner.
3. Import both operation groups with identical X/Y placement coordinates.
4. Assign `1/8"` and `1/16"` flat end mills, probe tools, run cuts, and detach the spoilholder with a razor blade.

##### 3. Milling the Baseplate — Top Side
![Figure 3: Baseplate HB_B10 dimensions](figures/fig03_baseplate_HB_B10_dimensions.png)

1. Postprocess the `Top` setup operations by consecutive tool bit (`1/8"` and `1/16"` flat end mills).
2. Mount HDPE stock with double-sided tape in OtherPlan, import operations, cut top side, and free from stock.

##### 4. Milling the Baseplate — Bottom Side
1. Postprocess the `Bottom` setup operations (`1/8"` and `1/32"` flat end mills).
2. Remove the Othermill spoilboard physically and in software (**Setup Fixturing**).
3. Place a small piece of double-sided tape on the baseplate top, seat it upside-down into the Spoilholder pocket, and bolt the Spoilholder directly to the aluminum bed (verify fiber-optic channel orientation matches CAM).
4. In OtherPlan **Setup Material** (`HDPE`), enter:
   * `X`: `29.97 mm` | `Y`: `64.97 mm` | `Z`: `16.31 mm`
   * `X-coord`: `23.48 mm` | `Y-coord`: `26.45 mm` | `Z-coord`: `0 mm`
5. Import `Bottom` operations (centered on stock), run `1/8"` then `1/32"` operations, and detach the finished baseplate.

### D. Assembly

1. **Baseplate magnets:** Glue two `1/16"` magnets into the top depressions using Krazy Glue in **opposing polarities** (keys orientation). Reinforce perimeter without getting glue on top faces.
2. **PCB magnets ("stamping" method):** Stack a second pair of magnets on top of the baseplate magnets, apply a small dot of glue to their exposed tops, seat the PCB LED into the baseplate square slot (blue diode aligned over fiber channel), let dry, and lift off.

### E. Stereotaxic Adapter

![Figure 4: 3D-printed stereotaxic adapter](figures/fig04_stereotaxic_adapter.png)

A 3D-printed stereotaxic adapter attaches magnetically to the baseplate and fits a Kopf `#1766-AP` cannula holder for stereotaxic implantation.

---

## II. Electronics

### A. Materials

#### Custom PCB
* `15 × 15 mm` double-sided PCB ([`hardware/pcb/v1_eagle/Optogenetics_PCB_ATMega328p.brd`](../../hardware/pcb/v1_eagle/Optogenetics_PCB_ATMega328p.brd)) fabricated via OSH Park or milled on Othermill.

#### IR Transmitter & Receiver Modules
| Component | Vendor / Part Number |
| :--- | :--- |
| Infrared 950 nm LED | SparkFun `COM-09349` |
| 38 kHz SMD IR Receiver (top-view) | Digi-Key `TSOP75438TTCT-ND` (Vishay `TSOP75438TT`) |
| SMD `20 Ω` Resistor (0402) | Digi-Key `AC0402JR-0720RL-ND` (Yageo `AC0402JR-0720RL`) |
| ATmega328P-AU MCU (TQFP-32) | Digi-Key `ATMEGA328P-AU-ND` |
| Full-Color SMD 5050 LED | Kingbright `AAAF5051-04` |
| Female Headers | SparkFun `PRT-00115` |
| 2× Arduino Uno | Remove DIP MCU from one for breadboard/ISP programming |
| Max IR LED Booster (`PowerIR-v11`) | `2N3904` NPN (`2N3904-APCT-ND`), `56 Ω` (`S56HCT-ND`), `330 Ω` (`S330HCT-ND`) |
| `16 MHz` SMD Crystal + `20 pF` 0402 Caps *(PCB Q1/C1/C2)* | Digi-Key `631-1036-1-ND` (`FA-20H`), `490-5930-1-ND` |

#### Battery & Charger
* **Battery:** `3.7 V, 20 mAh` LiPo rechargeable battery (Tenergy `PP031012` / All-Battery `30544-0`)
* **Charger:** Single-cell low-current (`10–20 mA`) LiPo charger (Leo Bodnar Electronics)

#### MCU Programming & Soldering Tools
* Breadboard (`PRT-00112`), jumper wires (`PRT-13870`), through-hole `16 MHz` crystal (`COM-00536`), `10 kΩ` resistor (`COM-11508`), `2× 18–22 pF` ceramic caps (`COM-085`)
* 32-pin TQFP adapter: Xeltek `SA636` ZIF (`415-1028-ND`, easy) or Adafruit `1163` breakout (`1528-1065-ND`, low-cost)
* Soldering iron (`WES51-120V-ND`), hot-air rework gun (`WEP 858D`), solder (`TOL-09325`), solder paste (`SMD291AX-ND`), flux (`SMD291NL-ND`)

### B. Downloads & Source Code

* **Arduino IDE 1.6+** + Ken Shirriff `Arduino-IRremote` library (v2.x; remove built-in `RobotIRremote` to prevent symbol conflicts).
* **Legacy Host Stack:** Python 2.7 + `pyserial` + `Pillow` *(see [`docs/implementation_plan/phase-1-v1-recovery.md`](../implementation_plan/phase-1-v1-recovery.md) for Python 3 replacement)*.
* **Extracted Firmware Source:**
  * Transmitter: [`firmware/v1_legacy/IR_LEDsend/IR_LEDsend.ino`](../../firmware/v1_legacy/IR_LEDsend/IR_LEDsend.ino)
  * Receiver (Headstage): [`firmware/v1_legacy/IR_test/IR_test.ino`](../../firmware/v1_legacy/IR_test/IR_test.ino)

### C. Programming the MCU

Follow the Arduino-to-Breadboard bootloader + upload procedure using the 32-pin TQFP adapter for the surface-mount `ATmega328P-AU` (applying gentle downward pressure/tape on a clamshell ZIF socket so all 32 leads make contact), burn the bootloader, and upload `IR_test.ino` **before** soldering the chip onto the PCB.

### D. Building the PCB

1. Mix solder paste and flux `1:1` and apply sparingly to the top-side pads highlighted below.
2. Place the **pre-programmed** `ATmega328P-AU`, `TSOP75438TT`, `16 MHz` crystal, and load capacitors in the exact orientation shown and reflow with a hot-air gun.

![Figure 5: Orientation of top-side SMD components](figures/fig05_pcb_smd_orientation.jpg)

3. Flip the board and reflow the bottom-side Kingbright `AAAF5051-04` LED (cut corner facing the `capstonegroupf` label) and `20 Ω` current-limiting resistor(s).

![Figure 6: Orientation of bottom-side LED](figures/fig06_pcb_led_orientation.jpg)

4. Hand-solder two female header pins into `JP1` for the removable battery connector, then stamp-glue the two alignment magnets onto the bottom of the PCB matching baseplate polarity.

![Figure 7: Soldering of female header](figures/fig07_pcb_female_header.jpg)

### E. Battery

#### i. Preparing and Connecting the Battery
1. Solder thin-gauge red (`+`) and black (`-`) wires to the `20 mAh` LiPo tabs without shorting them, and insulate the tabs with tape.
2. Plug into `JP1`: **positive (red) is closer to the IR receiver**, negative (black) is farther away. Reversed polarity will overheat the battery.

![Figure 8: CerebraLux with connected battery](figures/fig08_cerebralux_with_battery.jpg)

#### ii. Charging the Battery
1. Set the low-current LiPo charger to `10 mA` or `20 mA` (at or below 1C).
2. Power the charger from `5 V` and `GND` on an Arduino Uno and connect the LiPo (red to `+`, black to `-`). Red LED = charging; green LED = charged.

![Figure 9: Battery charging circuit](figures/fig09_battery_charging_circuit.jpg)

---

## III. Operations Guide

1. Assemble the Max IR LED booster circuit (`PowerIR-v11`: `2N3904` NPN, `330 Ω` base resistor, `56 Ω` series LED resistor, `950 nm` IR LED) per Figure 10 below.
2. Connect Arduino Uno **Pin 3** to `CONTROL` on the IR booster circuit and plug the Uno into the host computer via USB.
3. Upload `IR_LEDsend.ino` to the Arduino Uno.
4. Launch the host control GUI, enter `ON time (ms)`, `OFF time (ms)`, and `Intensity (%)`, and click **Activate LED** (or **STOP** to turn off).

![Figure 10: Max IR LED schematic (PowerIR-v11)](figures/fig10_max_ir_led_schematic.png)
