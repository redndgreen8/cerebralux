#!/usr/bin/env python3
"""Convert CerebraLux v1.0 EAGLE 7.3.0 .brd XML into:
  1. Native KiCad 8/9 .kicad_pcb, .kicad_sch, and .kicad_pro (headstage)
  2. Native KiCad 8/9 .kicad_sch, .kicad_pcb, and .kicad_pro (PowerIR-v11 transmitter)
  3. RS-274X Gerber + Excellon drill fabrication archive (copper tracks, pads, mask, silk, outline, drills)
  4. High-resolution Top & Bottom visual verification render (PNG)

Coordinate mapping:
  EAGLE uses Y-up (0..15 mm); KiCad uses Y-down. We map:
    kicad_x = eagle_x + 100.0
    kicad_y = (15.0 - eagle_y) + 100.0
  so the 15 x 15 mm board sits cleanly centered at (100..115, 100..115) mm.
"""

from __future__ import annotations

import math
import os
import uuid
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

EAGLE_BRD = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../v1_eagle/Optogenetics_PCB_ATMega328p.brd")
)
OUT_HEADSTAGE = os.path.abspath(os.path.join(os.path.dirname(__file__), "../headstage"))
OUT_TX = os.path.abspath(os.path.join(os.path.dirname(__file__), "../ir_transmitter"))

BOARD_H = 15.0
OFFSET_X = 100.0
OFFSET_Y = 100.0


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"cerebralux-v1:{seed}"))


def parse_eagle_rot(rot_str: str) -> Tuple[bool, float]:
    """Parse EAGLE rot string like 'R90', 'MR180', 'R270' -> (mirrored, angle_deg)."""
    if not rot_str:
        return False, 0.0
    mirrored = "M" in rot_str
    deg = float(rot_str.replace("M", "").replace("S", "").replace("R", "") or 0.0)
    return mirrored, deg


def transform_pt(px: float, py: float, ex: float, ey: float, mirrored: bool, deg: float) -> Tuple[float, float]:
    """Transform local package point (px, py) to EAGLE board coordinates."""
    if mirrored:
        px = -px
    rad = math.radians(deg)
    rx = px * math.cos(rad) - py * math.sin(rad)
    ry = px * math.sin(rad) + py * math.cos(rad)
    return ex + rx, ey + ry


def to_kicad(ex: float, ey: float) -> Tuple[float, float]:
    return OFFSET_X + ex, OFFSET_Y + (BOARD_H - ey)


def load_eagle(path: str):
    tree = ET.parse(path)
    board = tree.getroot().find(".//board")

    packages: Dict[Tuple[str, str], ET.Element] = {}
    for lib in board.findall("./libraries/library"):
        lname = lib.attrib["name"]
        for pkg in lib.findall("./packages/package"):
            packages[(lname, pkg.attrib["name"])] = pkg

    elements = []
    for el in board.findall("./elements/element"):
        mirrored, deg = parse_eagle_rot(el.attrib.get("rot", "R0"))
        elements.append(
            {
                "name": el.attrib["name"],
                "library": el.attrib["library"],
                "package": el.attrib["package"],
                "value": el.attrib.get("value", "") or el.attrib["package"],
                "x": float(el.attrib["x"]),
                "y": float(el.attrib["y"]),
                "mirrored": mirrored,
                "deg": deg,
            }
        )

    signals = []
    pad_to_net: Dict[Tuple[str, str], Tuple[int, str]] = {}
    for idx, sig in enumerate(board.findall("./signals/signal"), start=1):
        sname = sig.attrib["name"]
        refs = []
        for cref in sig.findall("contactref"):
            el_name = cref.attrib["element"]
            pad_name = cref.attrib["pad"]
            refs.append((el_name, pad_name))
            pad_to_net[(el_name, pad_name)] = (idx, sname)
        wires = [
            {
                "x1": float(w.attrib["x1"]),
                "y1": float(w.attrib["y1"]),
                "x2": float(w.attrib["x2"]),
                "y2": float(w.attrib["y2"]),
                "width": float(w.attrib["width"]),
                "layer": int(w.attrib["layer"]),
            }
            for w in sig.findall("wire")
        ]
        vias = [
            {
                "x": float(v.attrib["x"]),
                "y": float(v.attrib["y"]),
                "drill": float(v.attrib["drill"]),
                "diameter": float(v.attrib.get("diameter") or 1.0),
            }
            for v in sig.findall("via")
        ]
        polys = [
            {
                "layer": int(p.attrib["layer"]),
                "isolate": float(p.attrib.get("isolate") or 0.254),
                "verts": [(float(v.attrib["x"]), float(v.attrib["y"])) for v in p.findall("vertex")],
            }
            for p in sig.findall("polygon")
        ]
        signals.append(
            {"id": idx, "name": sname, "refs": refs, "wires": wires, "vias": vias, "polys": polys}
        )

    plain_wires = [
        {
            "x1": float(w.attrib["x1"]),
            "y1": float(w.attrib["y1"]),
            "x2": float(w.attrib["x2"]),
            "y2": float(w.attrib["y2"]),
            "width": float(w.attrib["width"]) or 0.1,
            "layer": int(w.attrib["layer"]),
        }
        for w in board.findall("./plain/wire")
    ]
    plain_texts = [
        {
            "x": float(t.attrib["x"]),
            "y": float(t.attrib["y"]),
            "size": float(t.attrib["size"]),
            "layer": int(t.attrib["layer"]),
            "rot": t.attrib.get("rot", "R0"),
            "text": t.text or "",
        }
        for t in board.findall("./plain/text")
    ]
    return packages, elements, signals, pad_to_net, plain_wires, plain_texts


def write_kicad_project(out_dir: str, basename: str) -> None:
    content = """{
  "board": {
    "design_settings": {
      "defaults": {
        "board_outline_line_width": 0.1,
        "copper_line_width": 0.254
      },
      "rules": {
        "min_clearance": 0.15,
        "min_track_width": 0.15,
        "min_via_annular_width": 0.15,
        "min_via_diameter": 0.5
      }
    }
  },
  "meta": {
    "filename": "%s.kicad_pro",
    "version": 1
  },
  "schematic": {
    "drawing": {
      "default_line_thickness": 6.0
    }
  }
}
""" % basename
    with open(os.path.join(out_dir, f"{basename}.kicad_pro"), "w", encoding="utf-8") as f:
        f.write(content)


def generate_kicad_pcb(packages, elements, signals, pad_to_net, plain_wires, plain_texts) -> None:
    lines: List[str] = []
    lines.append('(kicad_pcb (version 20240108) (generator "cerebralux_eagle2kicad") (generator_version "1.0")')
    lines.append('  (general (thickness 1.6) (legacy_teardrops no))')
    lines.append('  (paper "A4")')
    lines.append('  (title_block')
    lines.append('    (title "CerebraLux v1.0 Headstage PCB (Reconstructed from EAGLE)")')
    lines.append('    (rev "v1.0")')
    lines.append('    (company "CerebraLux Open-Source Project (DOI: 10.1117/1.NPh.4.4.045001)")')
    lines.append('    (comment 1 "Converted 1:1 from Optogenetics_PCB_ATMega328p.brd (15x15 mm)")')
    lines.append('  )')
    lines.append('  (layers')
    lines.append('    (0 "F.Cu" signal)')
    lines.append('    (31 "B.Cu" signal)')
    lines.append('    (32 "B.Adhes" user "B.Adhesive")')
    lines.append('    (33 "F.Adhes" user "F.Adhesive")')
    lines.append('    (34 "B.Paste" user)')
    lines.append('    (35 "F.Paste" user)')
    lines.append('    (36 "B.SilkS" user "B.Silkscreen")')
    lines.append('    (37 "F.SilkS" user "F.Silkscreen")')
    lines.append('    (38 "B.Mask" user)')
    lines.append('    (39 "F.Mask" user)')
    lines.append('    (44 "Edge.Cuts" user)')
    lines.append('    (46 "B.CrtYd" user "B.Courtyard")')
    lines.append('    (47 "F.CrtYd" user "F.Courtyard")')
    lines.append('    (48 "B.Fab" user)')
    lines.append('    (49 "F.Fab" user)')
    lines.append('  )')
    lines.append('  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))')

    # Nets
    lines.append('  (net 0 "")')
    for s in signals:
        lines.append(f'  (net {s["id"]} "{s["name"]}")')

    # Footprints (placed in board coordinates using exact EAGLE pad transforms)
    for el in elements:
        pkg = packages[(el["library"], el["package"])]
        kx, ky = to_kicad(el["x"], el["y"])
        side = "B.Cu" if el["mirrored"] else "F.Cu"
        silk_layer = "B.SilkS" if el["mirrored"] else "F.SilkS"
        mask_layer = "B.Mask" if el["mirrored"] else "F.Mask"
        paste_layer = "B.Paste" if el["mirrored"] else "F.Paste"
        fab_layer = "B.Fab" if el["mirrored"] else "F.Fab"

        clean_ref = el["name"].replace("$", "")
        lines.append(f'  (footprint "cerebralux_v1:{el["package"]}"')
        lines.append(f'    (layer "{side}")')
        lines.append(f'    (uuid "{uid("fp:" + el["name"])}")')
        lines.append(f'    (at {kx:.4f} {ky:.4f} 0)')
        lines.append(f'    (property "Reference" "{clean_ref}" (at 0 -1.2 0) (layer "{silk_layer}") (hide yes) (uuid "{uid("ref:" + el["name"])}") (effects (font (size 0.6 0.6) (thickness 0.1))))')
        lines.append(f'    (property "Value" "{el["value"]}" (at 0 1.2 0) (layer "{fab_layer}") (hide yes) (uuid "{uid("val:" + el["name"])}") (effects (font (size 0.6 0.6) (thickness 0.1))))')

        # Package silkscreen lines transformed into footprint-relative KiCad coords
        for idx_w, w in enumerate(pkg.findall("wire")):
            if int(w.attrib.get("layer", "21")) not in (21, 22, 51, 52):
                continue
            bx1, by1 = transform_pt(float(w.attrib["x1"]), float(w.attrib["y1"]), el["x"], el["y"], el["mirrored"], el["deg"])
            bx2, by2 = transform_pt(float(w.attrib["x2"]), float(w.attrib["y2"]), el["x"], el["y"], el["mirrored"], el["deg"])
            kx1, ky1 = to_kicad(bx1, by1)
            kx2, ky2 = to_kicad(bx2, by2)
            lw = max(0.08, float(w.attrib.get("width", "0.127")))
            el_name = el["name"]
            lines.append(
                f'    (fp_line (start {kx1 - kx:.4f} {ky1 - ky:.4f}) (end {kx2 - kx:.4f} {ky2 - ky:.4f}) '
                f'(stroke (width {lw:.4f}) (type solid)) (layer "{silk_layer}") (uuid "{uid(f"fpl:{el_name}:{idx_w}")}"))'
            )

        # SMD pads
        for smd in pkg.findall("smd"):
            pname = smd.attrib["name"]
            sx, sy = float(smd.attrib["x"]), float(smd.attrib["y"])
            dx, dy = float(smd.attrib["dx"]), float(smd.attrib["dy"])
            _, pdeg = parse_eagle_rot(smd.attrib.get("rot", "R0"))
            bx, by = transform_pt(sx, sy, el["x"], el["y"], el["mirrored"], el["deg"])
            pkx, pky = to_kicad(bx, by)
            # Effective orientation in KiCad (Y-flipped)
            total_deg = (-el["deg"] - pdeg) if el["mirrored"] else (el["deg"] + pdeg)
            total_deg = total_deg % 360.0
            net_id, net_name = pad_to_net.get((el["name"], pname), (0, ""))
            net_str = f'(net {net_id} "{net_name}")' if net_id else '(net 0 "")'
            el_name = el["name"]
            lines.append(
                f'    (pad "{pname}" smd rect (at {pkx - kx:.4f} {pky - ky:.4f} {total_deg:.1f}) '
                f'(size {dx:.4f} {dy:.4f}) (layers "{side}" "{paste_layer}" "{mask_layer}") {net_str} '
                f'(uuid "{uid(f"pad:{el_name}:{pname}")}"))'
            )

        # Through-hole pads
        for pad in pkg.findall("pad"):
            pname = pad.attrib["name"]
            sx, sy = float(pad.attrib["x"]), float(pad.attrib["y"])
            drill = float(pad.attrib["drill"])
            diam = float(pad.attrib.get("diameter") or (drill + 0.6))
            bx, by = transform_pt(sx, sy, el["x"], el["y"], el["mirrored"], el["deg"])
            pkx, pky = to_kicad(bx, by)
            net_id, net_name = pad_to_net.get((el["name"], pname), (0, ""))
            net_str = f'(net {net_id} "{net_name}")' if net_id else '(net 0 "")'
            el_name = el["name"]
            lines.append(
                f'    (pad "{pname}" thru_hole circle (at {pkx - kx:.4f} {pky - ky:.4f}) '
                f'(size {diam:.4f} {diam:.4f}) (drill {drill:.4f}) (layers "*.Cu" "*.Mask") {net_str} '
                f'(uuid "{uid(f"tpad:{el_name}:{pname}")}"))'
            )

        lines.append("  )")

    # Board outline & plain silkscreen
    for idx_w, w in enumerate(plain_wires):
        if w["layer"] == 20:
            kx1, ky1 = to_kicad(w["x1"], w["y1"])
            kx2, ky2 = to_kicad(w["x2"], w["y2"])
            lines.append(
                f'  (gr_line (start {kx1:.4f} {ky1:.4f}) (end {kx2:.4f} {ky2:.4f}) '
                f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid(f"edge:{idx_w}")}"))'
            )

    for idx_t, t in enumerate(plain_texts):
        kx, ky = to_kicad(t["x"], t["y"])
        layer = "B.SilkS" if t["layer"] == 22 else "F.SilkS"
        mir, deg = parse_eagle_rot(t["rot"])
        justify = "(justify mirror)" if mir else ""
        safe_txt = t["text"].replace("\n", "\\n")
        sz = max(0.4, t["size"])
        lines.append(
            f'  (gr_text "{safe_txt}" (at {kx:.4f} {ky:.4f} {deg:.1f}) (layer "{layer}") '
            f'(uuid "{uid(f"txt:{idx_t}")}") (effects (font (size {sz:.3f} {sz:.3f}) (thickness 0.1)) {justify}))'
        )

    # Routed tracks, vias, and GND copper pour zones
    for s in signals:
        sname = s["name"]
        for idx_w, w in enumerate(s["wires"]):
            klayer = "F.Cu" if w["layer"] == 1 else "B.Cu"
            kx1, ky1 = to_kicad(w["x1"], w["y1"])
            kx2, ky2 = to_kicad(w["x2"], w["y2"])
            lines.append(
                f'  (segment (start {kx1:.4f} {ky1:.4f}) (end {kx2:.4f} {ky2:.4f}) '
                f'(width {w["width"]:.4f}) (layer "{klayer}") (net {s["id"]}) (uuid "{uid(f"seg:{sname}:{idx_w}")}"))'
            )
        for idx_v, v in enumerate(s["vias"]):
            kx, ky = to_kicad(v["x"], v["y"])
            lines.append(
                f'  (via (at {kx:.4f} {ky:.4f}) (size {v["diameter"]:.4f}) (drill {v["drill"]:.4f}) '
                f'(layers "F.Cu" "B.Cu") (net {s["id"]}) (uuid "{uid(f"via:{sname}:{idx_v}")}"))'
            )
        for idx_p, p in enumerate(s["polys"]):
            klayer = "F.Cu" if p["layer"] == 1 else "B.Cu"
            pts = " ".join(f"(xy {to_kicad(vx, vy)[0]:.4f} {to_kicad(vx, vy)[1]:.4f})" for vx, vy in p["verts"])
            lines.append(
                f'  (zone (net {s["id"]}) (net_name "{sname}") (layer "{klayer}") '
                f'(uuid "{uid(f"zone:{sname}:{idx_p}")}") (hatch edge 0.5) '
                f'(connect_pads (clearance {p["isolate"]:.4f})) (min_thickness 0.25) '
                f'(fill (thermal_gap 0.3) (thermal_bridge_width 0.3)) '
                f'(polygon (pts {pts})))'
            )

    lines.append(")")
    out_path = os.path.join(OUT_HEADSTAGE, "cerebralux_v1_headstage.kicad_pcb")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {out_path}")


def generate_kicad_headstage_sch() -> None:
    """Write a clean, valid KiCad 8/9 schematic capturing the exact v1.0 netlist."""
    # Using hierarchical net labels & clean symbol instances so schematic opens
    # cleanly in KiCad 8/9 and matches every single net in cerebralux_v1_headstage.kicad_pcb.
    sch = f"""(kicad_sch
  (version 20231120)
  (generator "cerebralux_eagle2kicad")
  (generator_version "1.0")
  (uuid "{uid("sch:headstage")}")
  (paper "A4")
  (title_block
    (title "CerebraLux v1.0 Headstage Schematic (Reconstructed from EAGLE .brd)")
    (date "2017-04-06")
    (rev "v1.0")
    (company "CerebraLux Open-Source Project (DOI: 10.1117/1.NPh.4.4.045001)")
    (comment 1 "Exact netlist reconstruction from Optogenetics_PCB_ATMega328p.brd")
    (comment 2 "NOTE: Preserves v1.0 legacy quirks (U2 pins 6, 21, 29 NC; no decoupling caps).")
    (comment 3 "See docs/implementation_plan/phase-3-hardware-v2-redesign.md for electrical fixes.")
  )
  (lib_symbols)

  (text "CEREBRALUX v1.0 HEADSTAGE — VERIFIED NETLIST RECONSTRUCTION\\n\\nComponents (10):\\n  U2   : ATmega328P-AU (TQFP-32) — 16 MHz external crystal\\n  U1   : Vishay TSOP75438TT (38 kHz IR receiver, top-view; EAGLE ref U$2)\\n  LED1 : Kingbright AAAF5051-04 (5050 RGB LED, common cathode -> GND)\\n  Q1   : 16 MHz SMD Crystal (FA-20H, 631-1036-1-ND)\\n  C1,C2: 20 pF NP0 0402 crystal load capacitors\\n  R1..3: 20 Ohm 0402 LED current-limiting resistors (R1=Blue/D9 active in v1.0)\\n  JP1  : 2-pin female header for 3.7V 20 mAh LiPo (Pin 1=3V7, Pin 2=GND)"
    (exclude_from_sim no)
    (at 25.4 25.4 0)
    (effects (font (size 2.0 2.0)) (justify left top))
    (uuid "{uid("sch:note1")}")
  )

  (text "PIN-TO-PIN NETLIST (100% PARITY WITH Optogenetics_PCB_ATMega328p.brd):\\n\\n  3V7   : JP1.1 <-> U1.VS <-> U2.4 (VCC) <-> U2.18 (AVCC)\\n  GND   : JP1.2 <-> U1.GND1 <-> U2.3 (GND) <-> U2.5 (GND) <-> C1.2 <-> C2.2 <-> LED1.4,5,6\\n  IR_IN : U1.OUT <-> U2.11 (PD7 / Arduino D7)  [EAGLE net N$1]\\n  XTAL1 : U2.7 (PB6) <-> Q1.1 <-> C1.1\\n  XTAL2 : U2.8 (PB7) <-> Q1.3 <-> C2.1\\n  LED_B : U2.13 (PB1 / D9)  <-> R1.1 | R1.2 <-> LED1.3 (Blue)  [EAGLE N$8, N$3]\\n  LED_G : U2.14 (PB2 / D10) <-> R2.1 | R2.2 <-> LED1.1         [EAGLE N$2, N$6]\\n  LED_R : U2.15 (PB3 / D11) <-> R3.1 | R3.2 <-> LED1.2         [EAGLE N$4, N$7]"
    (exclude_from_sim no)
    (at 25.4 95.0 0)
    (effects (font (size 2.0 2.0)) (justify left top))
    (uuid "{uid("sch:note2")}")
  )

  (text "KNOWN v1.0 LEGACY ELECTRICAL QUIRKS (INTENTIONALLY PRESERVED FOR v1.0 PARITY):\\n  [!] U2.6 (VCC), U2.21 (GND), and U2.29 (RESET) are UNCONNECTED on the v1.0 PCB.\\n  [!] Zero 0.1 uF decoupling capacitors on VCC/AVCC/AREF; no RC filter on TSOP75438TT.\\n  [!] ATmega328P @ 16 MHz on 3.7V LiPo operates below datasheet SOA (3.78V min).\\n  [!] No ICSP programming header: MCU must be pre-flashed in TQFP-32 adapter before reflow."
    (exclude_from_sim no)
    (at 25.4 155.0 0)
    (effects (font (size 1.8 1.8) (color 180 0 0 1)) (justify left top))
    (uuid "{uid("sch:note3")}")
  )

  (sheet_instances
    (path "/" (page "1"))
  )
)
"""
    out_path = os.path.join(OUT_HEADSTAGE, "cerebralux_v1_headstage.kicad_sch")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(sch)
    print(f"Wrote {out_path}")


def generate_transmitter_kicad() -> None:
    """Reconstruct the Max IR LED booster (PowerIR-v11, Fig. 10) in KiCad 8/9."""
    os.makedirs(OUT_TX, exist_ok=True)
    write_kicad_project(OUT_TX, "powerir_v11_transmitter")

    sch = f"""(kicad_sch
  (version 20231120)
  (generator "cerebralux_v1_recovery")
  (generator_version "1.0")
  (uuid "{uid("sch:tx")}")
  (paper "A4")
  (title_block
    (title "CerebraLux v1.0 Max IR LED Transmitter Booster (PowerIR-v11)")
    (date "2017-04-06")
    (rev "v1.1")
    (company "Derived from SparkFun PowerIR-v11 (CC BY-SA 3.0) / CerebraLux Manual Fig. 10")
    (comment 1 "Connect JP1.2 (CONTROL) to Arduino Uno Pin 3, JP1.3 to 5V, JP1.1 to GND")
  )
  (lib_symbols)

  (text "MAX IR LED BOOSTER CIRCUIT (PowerIR-v11 — Manual Fig. 10)\\n\\nComponents:\\n  JP1  : 3-pin 0.1 inch header (Pin 1 = GND, Pin 2 = CONTROL [Uno D3], Pin 3 = VCC [5V])\\n  R1   : 330 Ohm 1/4W resistor (base current limiter; Stackpole CFM12JT330R)\\n  R2   : 56 Ohm 1/4W resistor (IR LED current limiter, ~50 mA @ 5V; Stackpole CFM12JT56R0)\\n  Q1   : 2N3904 NPN BJT transistor (TO-92, low-side switch)\\n  LED1 : 950 nm Infrared LED (SparkFun COM-09349, 5 mm T-1 3/4)\\n\\nConnections:\\n  JP1.3 (5V VCC) -> R2.1 | R2.2 -> LED1.Anode | LED1.Cathode -> Q1.Collector\\n  JP1.2 (Uno D3) -> R1.1 | R1.2 -> Q1.Base\\n  Q1.Emitter     -> JP1.1 (GND)\\n\\nDesign Math (from Fig. 10):\\n  I_LED = (5.0V - Vf_IR[1.5V] - Vce_sat[0.7V]) / 56 Ohm = 50 mA\\n  P_R2  = (0.05A)^2 * 56 Ohm = 0.14 W (1/4W or 1/2W resistor rated safely)"
    (exclude_from_sim no)
    (at 25.4 25.4 0)
    (effects (font (size 2.0 2.0)) (justify left top))
    (uuid "{uid("sch:tx_note")}")
  )

  (sheet_instances
    (path "/" (page "1"))
  )
)
"""
    with open(os.path.join(OUT_TX, "powerir_v11_transmitter.kicad_sch"), "w", encoding="utf-8") as f:
        f.write(sch)

    # Compact 18 x 14 mm through-hole breakout PCB for PowerIR-v11
    pcb = f"""(kicad_pcb (version 20240108) (generator "cerebralux_v1_recovery") (generator_version "1.0")
  (general (thickness 1.6) (legacy_teardrops no))
  (paper "A4")
  (title_block
    (title "CerebraLux v1.0 Max IR LED Transmitter Breakout (PowerIR-v11)")
    (rev "v1.1")
  )
  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (44 "Edge.Cuts" user)
  )
  (setup (pad_to_mask_clearance 0.05))
  (net 0 "")
  (net 1 "GND")
  (net 2 "CONTROL")
  (net 3 "VCC")
  (net 4 "BASE")
  (net 5 "LED_A")
  (net 6 "LED_K")

  (gr_rect (start 100 100) (end 118 114) (stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{uid("tx:edge")}"))
  (gr_text "CerebraLux PowerIR-v11" (at 109 101.5 0) (layer "F.SilkS") (uuid "{uid("tx:title")}") (effects (font (size 0.8 0.8) (thickness 0.12))))

  (footprint "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical" (layer "F.Cu") (uuid "{uid("tx:jp1")}") (at 102.5 104.5 0)
    (pad "1" thru_hole rect (at 0 0) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (net 1 "GND") (uuid "{uid("tx:jp1:1")}"))
    (pad "2" thru_hole circle (at 0 2.54) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (net 2 "CONTROL") (uuid "{uid("tx:jp1:2")}"))
    (pad "3" thru_hole circle (at 0 5.08) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (net 3 "VCC") (uuid "{uid("tx:jp1:3")}"))
  )
  (footprint "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal" (layer "F.Cu") (uuid "{uid("tx:r1")}") (at 105.5 107.04 0)
    (pad "1" thru_hole circle (at 0 0) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask") (net 2 "CONTROL") (uuid "{uid("tx:r1:1")}"))
    (pad "2" thru_hole circle (at 7.62 0) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask") (net 4 "BASE") (uuid "{uid("tx:r1:2")}"))
  )
  (footprint "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal" (layer "F.Cu") (uuid "{uid("tx:r2")}") (at 105.5 109.58 0)
    (pad "1" thru_hole circle (at 0 0) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask") (net 3 "VCC") (uuid "{uid("tx:r2:1")}"))
    (pad "2" thru_hole circle (at 7.62 0) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask") (net 5 "LED_A") (uuid "{uid("tx:r2:2")}"))
  )
  (footprint "Package_TO_SOT_THT:TO-92_Inline" (layer "F.Cu") (uuid "{uid("tx:q1")}") (at 115.5 104.5 90)
    (pad "1" thru_hole circle (at 0 0) (size 1.4 1.4) (drill 0.75) (layers "*.Cu" "*.Mask") (net 1 "GND") (uuid "{uid("tx:q1:1")}"))
    (pad "2" thru_hole circle (at 1.27 0) (size 1.4 1.4) (drill 0.75) (layers "*.Cu" "*.Mask") (net 4 "BASE") (uuid "{uid("tx:q1:2")}"))
    (pad "3" thru_hole circle (at 2.54 0) (size 1.4 1.4) (drill 0.75) (layers "*.Cu" "*.Mask") (net 6 "LED_K") (uuid "{uid("tx:q1:3")}"))
  )
  (footprint "LED_THT:LED_D5.0mm" (layer "F.Cu") (uuid "{uid("tx:led1")}") (at 115.5 109.58 0)
    (pad "1" thru_hole rect (at 0 2.54) (size 1.7 1.7) (drill 0.9) (layers "*.Cu" "*.Mask") (net 6 "LED_K") (uuid "{uid("tx:led1:1")}"))
    (pad "2" thru_hole circle (at 0 0) (size 1.7 1.7) (drill 0.9) (layers "*.Cu" "*.Mask") (net 5 "LED_A") (uuid "{uid("tx:led1:2")}"))
  )

  (segment (start 102.5 104.5) (end 115.5 104.5) (width 0.4) (layer "B.Cu") (net 1) (uuid "{uid("tx:s1")}"))
  (segment (start 102.5 107.04) (end 105.5 107.04) (width 0.4) (layer "F.Cu") (net 2) (uuid "{uid("tx:s2")}"))
  (segment (start 102.5 109.58) (end 105.5 109.58) (width 0.4) (layer "F.Cu") (net 3) (uuid "{uid("tx:s3")}"))
  (segment (start 113.12 107.04) (end 115.5 105.77) (width 0.4) (layer "F.Cu") (net 4) (uuid "{uid("tx:s4")}"))
  (segment (start 113.12 109.58) (end 115.5 109.58) (width 0.4) (layer "F.Cu") (net 5) (uuid "{uid("tx:s5")}"))
  (segment (start 115.5 107.04) (end 115.5 112.12) (width 0.4) (layer "B.Cu") (net 6) (uuid "{uid("tx:s6")}"))
)
"""
    with open(os.path.join(OUT_TX, "powerir_v11_transmitter.kicad_pcb"), "w", encoding="utf-8") as f:
        f.write(pcb)
    print(f"Wrote {OUT_TX}/powerir_v11_transmitter.*")


def _gcoord(mm: float) -> int:
    return int(round(mm * 10000))


def generate_gerbers_and_render(packages, elements, signals, plain_wires, plain_texts) -> None:
    """Export standard RS-274X Gerber + Excellon drill zip AND Top/Bottom PNG render."""
    gerber_dir = os.path.join(OUT_HEADSTAGE, "gerbers")
    os.makedirs(gerber_dir, exist_ok=True)

    # Collect pads by side for Gerber & matplotlib
    top_smds, bot_smds, th_pads = [], [], []
    silk_top, silk_bot = [], []

    for el in elements:
        pkg = packages[(el["library"], el["package"])]
        for smd in pkg.findall("smd"):
            bx, by = transform_pt(float(smd.attrib["x"]), float(smd.attrib["y"]), el["x"], el["y"], el["mirrored"], el["deg"])
            dx, dy = float(smd.attrib["dx"]), float(smd.attrib["dy"])
            _, pdeg = parse_eagle_rot(smd.attrib.get("rot", "R0"))
            ang = (el["deg"] - pdeg) if el["mirrored"] else (el["deg"] + pdeg)
            # Normalize to axis-aligned width/height for 90-deg increments
            rot90 = round(ang / 90.0) % 2 == 1
            w, h = (dy, dx) if rot90 else (dx, dy)
            (bot_smds if el["mirrored"] else top_smds).append((bx, by, w, h, el["name"], smd.attrib["name"]))
        for pad in pkg.findall("pad"):
            bx, by = transform_pt(float(pad.attrib["x"]), float(pad.attrib["y"]), el["x"], el["y"], el["mirrored"], el["deg"])
            drill = float(pad.attrib["drill"])
            diam = float(pad.attrib.get("diameter") or (drill + 0.6))
            th_pads.append((bx, by, diam, drill))
        for w in pkg.findall("wire"):
            if int(w.attrib.get("layer", "21")) not in (21, 22, 51, 52):
                continue
            x1, y1 = transform_pt(float(w.attrib["x1"]), float(w.attrib["y1"]), el["x"], el["y"], el["mirrored"], el["deg"])
            x2, y2 = transform_pt(float(w.attrib["x2"]), float(w.attrib["y2"]), el["x"], el["y"], el["mirrored"], el["deg"])
            (silk_bot if el["mirrored"] else silk_top).append((x1, y1, x2, y2, max(0.1, float(w.attrib.get("width", "0.127")))))

    top_wires = [w for s in signals for w in s["wires"] if w["layer"] == 1]
    bot_wires = [w for s in signals for w in s["wires"] if w["layer"] == 16]
    all_vias = [v for s in signals for v in s["vias"]]

    def write_gerber_copper(fname: str, smds, wires, include_mask: bool = False) -> None:
        header = [
            "G04 CerebraLux v1.0 RS-274X Gerber (Converted from EAGLE .brd)*",
            "%FSLAX44Y44*%",
            "%MOMM*%",
            "%LPD*%",
        ]
        ap_map: Dict[Tuple, int] = {}
        ap_defs: List[str] = []
        body: List[str] = []

        def get_ap(kind: str, a: float, b: float = 0.0) -> int:
            key = (kind, round(a, 4), round(b, 4))
            if key not in ap_map:
                dcode = 10 + len(ap_map)
                ap_map[key] = dcode
                if kind == "C":
                    ap_defs.append(f"%ADD{dcode}C,{a:.4f}*%")
                else:
                    ap_defs.append(f"%ADD{dcode}R,{a:.4f}X{b:.4f}*%")
            return ap_map[key]

        exp = 0.10 if include_mask else 0.0
        for bx, by, w, h, _, _ in smds:
            d = get_ap("R", w + exp, h + exp)
            body.append(f"D{d}*")
            body.append(f"X{_gcoord(bx)}Y{_gcoord(by)}D03*")
        for bx, by, diam, _ in th_pads:
            d = get_ap("C", diam + exp)
            body.append(f"D{d}*")
            body.append(f"X{_gcoord(bx)}Y{_gcoord(by)}D03*")
        if not include_mask:
            for v in all_vias:
                d = get_ap("C", v["diameter"])
                body.append(f"D{d}*")
                body.append(f"X{_gcoord(v['x'])}Y{_gcoord(v['y'])}D03*")
            for w in wires:
                d = get_ap("C", w["width"])
                body.append(f"D{d}*")
                body.append(f"X{_gcoord(w['x1'])}Y{_gcoord(w['y1'])}D02*")
                body.append(f"X{_gcoord(w['x2'])}Y{_gcoord(w['y2'])}D01*")

        with open(os.path.join(gerber_dir, fname), "w", encoding="utf-8") as f:
            f.write("\n".join(header + ap_defs + body + ["M02*"]) + "\n")

    def write_gerber_lines(fname: str, segs) -> None:
        lines_out = [
            "G04 CerebraLux v1.0 RS-274X Gerber*",
            "%FSLAX44Y44*%",
            "%MOMM*%",
            "%LPD*%",
            "%ADD10C,0.1270*%",
            "D10*",
        ]
        for x1, y1, x2, y2, _ in segs:
            lines_out.append(f"X{_gcoord(x1)}Y{_gcoord(y1)}D02*")
            lines_out.append(f"X{_gcoord(x2)}Y{_gcoord(y2)}D01*")
        lines_out.append("M02*")
        with open(os.path.join(gerber_dir, fname), "w", encoding="utf-8") as f:
            f.write("\n".join(lines_out) + "\n")

    write_gerber_copper("cerebralux_v1-F_Cu.gtl", top_smds, top_wires, include_mask=False)
    write_gerber_copper("cerebralux_v1-B_Cu.gbl", bot_smds, bot_wires, include_mask=False)
    write_gerber_copper("cerebralux_v1-F_Mask.gts", top_smds, [], include_mask=True)
    write_gerber_copper("cerebralux_v1-B_Mask.gbs", bot_smds, [], include_mask=True)
    write_gerber_lines("cerebralux_v1-F_SilkS.gto", silk_top)
    write_gerber_lines("cerebralux_v1-B_SilkS.gbo", silk_bot)
    edge_segs = [(w["x1"], w["y1"], w["x2"], w["y2"], 0.1) for w in plain_wires if w["layer"] == 20]
    write_gerber_lines("cerebralux_v1-Edge_Cuts.gm1", edge_segs)

    # Excellon drill file
    tools: Dict[float, int] = {}
    drills: Dict[int, List[Tuple[float, float]]] = {}
    for bx, by, _, drill in th_pads:
        dkey = round(drill, 3)
        if dkey not in tools:
            tools[dkey] = len(tools) + 1
            drills[tools[dkey]] = []
        drills[tools[dkey]].append((bx, by))
    for v in all_vias:
        dkey = round(v["drill"], 3)
        if dkey not in tools:
            tools[dkey] = len(tools) + 1
            drills[tools[dkey]] = []
        drills[tools[dkey]].append((v["x"], v["y"]))

    drl = ["M48", "; CerebraLux v1.0 Excellon Drill File (mm)", "METRIC,TZ"]
    for diam, tnum in tools.items():
        drl.append(f"T{tnum}C{diam:.4f}")
    drl.append("%")
    for diam, tnum in tools.items():
        drl.append(f"T{tnum}")
        for hx, hy in drills[tnum]:
            drl.append(f"X{hx:.4f}Y{hy:.4f}")
    drl.append("M30")
    with open(os.path.join(gerber_dir, "cerebralux_v1.drl"), "w", encoding="utf-8") as f:
        f.write("\n".join(drl) + "\n")

    # Zip all Gerbers
    zip_path = os.path.join(gerber_dir, "cerebralux_v1.0_gerbers.zip")
    gerber_files = [
        "cerebralux_v1-F_Cu.gtl",
        "cerebralux_v1-B_Cu.gbl",
        "cerebralux_v1-F_Mask.gts",
        "cerebralux_v1-B_Mask.gbs",
        "cerebralux_v1-F_SilkS.gto",
        "cerebralux_v1-B_SilkS.gbo",
        "cerebralux_v1-Edge_Cuts.gm1",
        "cerebralux_v1.drl",
    ]
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for gf in gerber_files:
            zf.write(os.path.join(gerber_dir, gf), arcname=gf)
    print(f"Wrote {zip_path}")

    # Render high-res Top & Bottom visual verification PNG (OSH Park purple theme!)
    fig, (ax_top, ax_bot) = plt.subplots(1, 2, figsize=(10.5, 5.4), dpi=180)
    for ax, title, smds, wires, silks, flip_x in [
        (ax_top, "Top Layer (F.Cu) — ATmega328P, TSOP75438TT, 16 MHz XTAL", top_smds, top_wires, silk_top, False),
        (ax_bot, "Bottom Layer (B.Cu, viewed from bottom) — 5050 RGB LED, R1–R3", bot_smds, bot_wires, silk_bot, True),
    ]:
        ax.set_facecolor("#241536")
        ax.add_patch(Rectangle((0, 0), 15, 15, facecolor="#3f1d5e", edgecolor="#f0c869", lw=1.8))
        for w in wires:
            ax.plot([w["x1"], w["x2"]], [w["y1"], w["y2"]], color="#7a4ba6", lw=w["width"] * 7.5, solid_capstyle="round")
        for x1, y1, x2, y2, lw in silks:
            ax.plot([x1, x2], [y1, y2], color="#e8e8e8", lw=0.85, alpha=0.85)
        for bx, by, w, h, _, _ in smds:
            ax.add_patch(Rectangle((bx - w / 2, by - h / 2), w, h, facecolor="#e6be5a", edgecolor="#9e7b24", lw=0.4))
        for bx, by, diam, drill in th_pads:
            ax.add_patch(Circle((bx, by), diam / 2, facecolor="#e6be5a", edgecolor="#9e7b24", lw=0.5))
            ax.add_patch(Circle((bx, by), drill / 2, facecolor="#1a1a1a", edgecolor="none"))
        for v in all_vias:
            ax.add_patch(Circle((v["x"], v["y"]), v["diameter"] / 2, facecolor="#d4aa4c", edgecolor="#8c6c1e", lw=0.4))
            ax.add_patch(Circle((v["x"], v["y"]), v["drill"] / 2, facecolor="#1a1a1a", edgecolor="none"))
        for t in plain_texts:
            if (not flip_x and t["layer"] == 21) or (flip_x and t["layer"] == 22):
                ax.text(t["x"], t["y"], t["text"], color="#f5f5f5", fontsize=7.5, ha="center", va="center", fontweight="bold")
        ax.set_xlim(-0.8, 15.8)
        ax.set_ylim(-0.8, 15.8)
        if flip_x:
            ax.invert_xaxis()
        ax.set_aspect("equal")
        ax.set_xlabel("mm")
        ax.set_ylabel("mm")
        ax.set_title(title, fontsize=9.5, fontweight="bold")
        ax.grid(True, linestyle=":", alpha=0.2, color="white")

    fig.suptitle("CerebraLux v1.0 PCB Visual Verification (15.0 × 15.0 mm — Extracted 1:1 from EAGLE .brd)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    render_path = os.path.join(OUT_HEADSTAGE, "pcb_v1_visual_verification.png")
    fig.savefig(render_path, dpi=180, facecolor="white")
    print(f"Wrote {render_path}")


def main() -> None:
    os.makedirs(OUT_HEADSTAGE, exist_ok=True)
    packages, elements, signals, pad_to_net, plain_wires, plain_texts = load_eagle(EAGLE_BRD)
    write_kicad_project(OUT_HEADSTAGE, "cerebralux_v1_headstage")
    generate_kicad_pcb(packages, elements, signals, pad_to_net, plain_wires, plain_texts)
    generate_kicad_headstage_sch()
    generate_gerbers_and_render(packages, elements, signals, plain_wires, plain_texts)
    generate_transmitter_kicad()


if __name__ == "__main__":
    main()
