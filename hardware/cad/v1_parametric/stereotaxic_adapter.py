#!/usr/bin/env python3
"""Parametric CadQuery model for CerebraLux v1.0 Stereotaxic Adapter.

Mates magnetically to the HB_B10 baseplate (matching 8.62 mm magnet center spacing
with opposing-polarity 1/16" magnet pockets) and clamps into a Kopf Model 1766-AP
stereotaxic cannula holder via a cylindrical top shaft (default Ø6.35 mm / 1/4").
"""

from __future__ import annotations

import os
import cadquery as cq

CAP_W = 12.22
CAP_L = 9.01
CAP_H = 4.00
EAR_CENTER_X = 4.31
MAGNET_DIA = 1.61
MAGNET_DEPTH = 1.00
CENTER_KEY_W = 4.85      # Slight clearance key engaging HB_B10 5.01 mm LED slot
CENTER_KEY_L = 4.85
CENTER_KEY_H = 1.00
SHAFT_DIA = 6.35         # Standard 1/4" (6.35 mm) stereotaxic holder shaft (tunable)
SHAFT_H = 18.00


def build_stereotaxic_adapter() -> cq.Workplane:
    # Base cap matching HB_B10 footprint
    cap = (
        cq.Workplane("XY")
        .rect(CAP_W, CAP_L)
        .extrude(CAP_H)
        .edges("|Z")
        .fillet(1.5)
    )
    # Alignment boss on bottom face that seats into HB_B10 LED slot
    key = (
        cq.Workplane("XY")
        .workplane(offset=-CENTER_KEY_H)
        .rect(CENTER_KEY_W, CENTER_KEY_L)
        .extrude(CENTER_KEY_H)
    )
    # Vertical cylindrical mounting post for Kopf 1766-AP clamp
    shaft = (
        cq.Workplane("XY")
        .workplane(offset=CAP_H)
        .circle(SHAFT_DIA / 2.0)
        .extrude(SHAFT_H)
    )
    part = cap.union(key).union(shaft)

    # Magnet pockets on bottom face
    part = (
        part.faces("<Z").workplane(offset=CENTER_KEY_H)
        .pushPoints([(-EAR_CENTER_X, 0.0), (EAR_CENTER_X, 0.0)])
        .hole(MAGNET_DIA, MAGNET_DEPTH)
    )
    return part


if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "step")
    os.makedirs(out_dir, exist_ok=True)
    sa = build_stereotaxic_adapter()
    cq.exporters.export(sa, os.path.join(out_dir, "cerebralux_v1_stereotaxic_adapter.step"))
    cq.exporters.export(sa, os.path.join(out_dir, "cerebralux_v1_stereotaxic_adapter.stl"))
    print("Exported Stereotaxic Adapter STEP and STL.")
