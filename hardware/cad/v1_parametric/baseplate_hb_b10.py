#!/usr/bin/env python3
"""Parametric CadQuery model for CerebraLux v1.0 Baseplate (HB_B10).

Reconstructed from:
  - hardware/cad/reference/baseplate_HB_B10_drawing.png (2D orthographic callouts)
  - Verified v1.0 outer envelope: 12.22 x 9.01 x 4.58 mm

Requires CadQuery (`pip install cadquery`) to export B-Rep STEP and STL:
  python3 baseplate_hb_b10.py
"""

from __future__ import annotations

import os
import cadquery as cq

# --- Parametric Dimensions (mm) ---
# Outer envelope (12.22 x 9.01 x 4.58 mm)
BODY_W = 7.03            # Main rectangular body width (5.01 cavity + 2 * 1.01 wall)
BODY_L = 9.01            # Main rectangular body length (7.01 cavity + 2 * 1.00 wall)
BODY_FILLET = 0.60       # Outer corner fillet radius (mm)
TOTAL_H = 4.58           # Total height (upper flange 2.68 + lower boss 1.90)
FLANGE_H = 2.68          # Upper flange thickness (with magnet ears)
BOSS_H = 1.90            # Lower boss height protruding below flange
BOSS_L = 7.01            # Lower boss length (matches cavity length in bottom view)

# Magnet alignment ears (1/16" = 1.5875 mm diameter magnets)
EAR_CENTER_X = 4.31      # Distance from center to each magnet axis (spacing = 8.62 mm)
EAR_OUTER_R = 1.80       # Outer ear radius -> 2 * (4.31 + 1.80) = 12.22 mm total width
MAGNET_DIA = 1.61        # Magnet pocket diameter (drawing callout Ø1.61)
MAGNET_DEPTH = 0.50      # Magnet pocket depth from top face (drawing callout 0.5)

# Top-side LED & lead recesses (Kingbright AAAF5051-04 5050 SMD LED)
CAVITY_W = 5.01          # LED cavity width (drawing callout 5.01)
LEAD_SLOT_L = 7.01       # Total lead-to-lead slot length (drawing callout 7.01)
LEAD_SLOT_DEPTH = 0.80   # Lead recess depth from top face (drawing callout 0.8)
LED_POCKET_L = 4.99      # Central square LED pocket length (7.01 - 2 * 1.01)
LED_POCKET_DEPTH = 1.30  # Central LED pocket depth from top face (drawing callout 1.3)

# Optical ferrule channel (aligned with Blue diode of AAAF5051-04)
FERRULE_CBORE_DIA = 2.08 # Counterbore diameter (drawing callout Ø2.08)
FERRULE_BORE_H = 2.09    # Bottom bore height (drawing callout 2.09)
FERRULE_INNER_DIA = 1.28 # Slip-fit diameter for 1.25-1.27 mm zirconia ferrule (tunable)
# Ferrule offset from inner LED square pocket corners (drawing callouts: 2.00 top, 1.75 right)
FERRULE_X = (CAVITY_W / 2.0) - 1.75     # +0.755 mm from X center
FERRULE_Y = (LED_POCKET_L / 2.0) - 2.00 # +0.495 mm from Y center


def build_baseplate() -> cq.Workplane:
    # 1. Upper flange: central rounded rectangle + two circular magnet ears
    main_flange = (
        cq.Workplane("XY")
        .rect(BODY_W, BODY_L)
        .extrude(FLANGE_H)
        .edges("|Z")
        .fillet(BODY_FILLET)
    )
    ears = (
        cq.Workplane("XY")
        .pushPoints([(-EAR_CENTER_X, 0.0), (EAR_CENTER_X, 0.0)])
        .circle(EAR_OUTER_R)
        .extrude(FLANGE_H)
    )
    # Bridge ears cleanly into body
    ear_bridge = (
        cq.Workplane("XY")
        .rect(EAR_CENTER_X * 2.0, EAR_OUTER_R * 2.0)
        .extrude(FLANGE_H)
    )
    upper = main_flange.union(ears).union(ear_bridge)

    # 2. Lower boss extending downward (-Z) from flange bottom (Z = 0 down to -BOSS_H)
    lower_boss = (
        cq.Workplane("XY")
        .workplane(offset=-BOSS_H)
        .rect(BODY_W, BOSS_L)
        .extrude(BOSS_H)
        .edges("|Z")
        .fillet(BODY_FILLET)
    )
    part = upper.union(lower_boss)

    # 3. Cut top lead recesses (depth 0.80 mm) and deeper central LED pocket (depth 1.30 mm)
    part = (
        part.faces(">Z").workplane()
        .rect(CAVITY_W, LEAD_SLOT_L)
        .cutBlind(-LEAD_SLOT_DEPTH)
    )
    part = (
        part.faces(">Z").workplane()
        .rect(CAVITY_W, LED_POCKET_L)
        .cutBlind(-LED_POCKET_DEPTH)
    )

    # 4. Cut magnet pockets on top face (Ø1.61 mm, depth 0.50 mm)
    part = (
        part.faces(">Z").workplane()
        .pushPoints([(-EAR_CENTER_X, 0.0), (EAR_CENTER_X, 0.0)])
        .hole(MAGNET_DIA, MAGNET_DEPTH)
    )

    # 5. Cut ferrule through-hole (Ø1.28 mm) and bottom counterbore (Ø2.08 mm)
    part = (
        part.faces(">Z").workplane()
        .center(FERRULE_X, FERRULE_Y)
        .hole(FERRULE_INNER_DIA)
    )
    part = (
        part.faces("<Z").workplane()
        .center(FERRULE_X, FERRULE_Y)
        .hole(FERRULE_CBORE_DIA, FERRULE_BORE_H)
    )
    return part


if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "step")
    os.makedirs(out_dir, exist_ok=True)
    bp = build_baseplate()
    cq.exporters.export(bp, os.path.join(out_dir, "cerebralux_v1_baseplate_HB_B10.step"))
    cq.exporters.export(bp, os.path.join(out_dir, "cerebralux_v1_baseplate_HB_B10.stl"))
    print("Exported HB_B10 STEP and STL.")
