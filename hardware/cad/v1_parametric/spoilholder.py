#!/usr/bin/env python3
"""Parametric CadQuery model for CerebraLux v1.0 Spoilholder CNC Fixture.

Matches Manual Sec. A1.3.2.d.7 stock dimensions (29.97 x 64.97 mm) and holds
the HB_B10 baseplate upside-down for bottom-side CNC milling on an Othermill.
"""

from __future__ import annotations

import os
import cadquery as cq

BLOCK_W = 29.97
BLOCK_L = 64.97
BLOCK_H = 12.70          # Standard 1/2" HDPE stock
SCREW_SPACING = 40.0     # Mounting holes to Othermill aluminum bed
SCREW_HOLE_DIA = 5.5     # Clearance for M5 / #10 hold-down bolts
CLEARANCE = 0.08         # Slip-fit radial clearance around inverted baseplate

# Inverted HB_B10 top pocket dimensions + clearance
POCKET_BODY_W = 7.03 + 2 * CLEARANCE
POCKET_BODY_L = 9.01 + 2 * CLEARANCE
POCKET_EAR_X = 4.31
POCKET_EAR_R = 1.80 + CLEARANCE
POCKET_DEPTH = 2.75      # Seats upper 2.68 mm flange cleanly, exposing lower boss


def build_spoilholder() -> cq.Workplane:
    block = cq.Workplane("XY").box(BLOCK_W, BLOCK_L, BLOCK_H)

    # Mounting screw through-holes
    block = (
        block.faces(">Z").workplane()
        .pushPoints([(0.0, -SCREW_SPACING / 2.0), (0.0, SCREW_SPACING / 2.0)])
        .hole(SCREW_HOLE_DIA)
    )

    # Cut inverted baseplate silhouette pocket in center
    pocket_body = (
        cq.Workplane("XY")
        .workplane(offset=BLOCK_H / 2.0 - POCKET_DEPTH)
        .rect(POCKET_BODY_W, POCKET_BODY_L)
        .extrude(POCKET_DEPTH + 1.0)
        .edges("|Z")
        .fillet(0.65)
    )
    pocket_ears = (
        cq.Workplane("XY")
        .workplane(offset=BLOCK_H / 2.0 - POCKET_DEPTH)
        .pushPoints([(-POCKET_EAR_X, 0.0), (POCKET_EAR_X, 0.0)])
        .circle(POCKET_EAR_R)
        .extrude(POCKET_DEPTH + 1.0)
    )
    pocket_bridge = (
        cq.Workplane("XY")
        .workplane(offset=BLOCK_H / 2.0 - POCKET_DEPTH)
        .rect(POCKET_EAR_X * 2.0, POCKET_EAR_R * 2.0)
        .extrude(POCKET_DEPTH + 1.0)
    )
    pocket = pocket_body.union(pocket_ears).union(pocket_bridge)
    return block.cut(pocket)


if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "step")
    os.makedirs(out_dir, exist_ok=True)
    sh = build_spoilholder()
    cq.exporters.export(sh, os.path.join(out_dir, "cerebralux_v1_spoilholder.step"))
    cq.exporters.export(sh, os.path.join(out_dir, "cerebralux_v1_spoilholder.stl"))
    print("Exported Spoilholder STEP and STL.")
