# CerebraLux v1.0 Parametric CAD Recovery

Parametric reconstructions of all three missing v1.0 mechanical parts, calibrated directly against [`../reference/baseplate_HB_B10_drawing.png`](../reference/baseplate_HB_B10_drawing.png) and the verified `12.22 × 9.01 × 4.58 mm` outer envelope.

## Files

* **Ready-to-print watertight STLs (`stl/`):**
  * `stl/cerebralux_v1_baseplate_HB_B10.stl` (`12.22 × 9.01 × 4.58 mm`)
  * `stl/cerebralux_v1_spoilholder.stl` (`29.97 × 64.97 × 12.70 mm` Othermill fixture)
  * `stl/cerebralux_v1_stereotaxic_adapter.stl` (Kopf `1766-AP` magnetic holder)
* **Editable CadQuery Python scripts (for native B-Rep `.step` export):**
  * [`baseplate_hb_b10.py`](baseplate_hb_b10.py)
  * [`spoilholder.py`](spoilholder.py)
  * [`stereotaxic_adapter.py`](stereotaxic_adapter.py)
* **Editable OpenSCAD unified model:** [`cerebralux_v1.scad`](cerebralux_v1.scad)
* **Overlay Verification:** [`hb_b10_overlay_verification.png`](hb_b10_overlay_verification.png) — Orthographic overlay of reconstructed geometry on the original 2016 engineering drawing.

## Modern Fabrication Alternative (Black SLA Resin vs. 2-Sided HDPE CNC)

While the 2017 paper CNC-milled white/black HDPE on an Othermill (~1 hr per part using the spoilholder), modern **black SLA/DLP resin 3D printers** (e.g., Formlabs Black v4/v5 or Siraya Tech Blu Black at `25 µm` layer height) can print **20+ baseplates in ~20 minutes** at `~$0.30–0.50` each with built-in light-blocking opacity (eliminating the white-HDPE light scatter noted in Fig. 8B).

## Pre-Implantation Caliper Fit Checklist

Because outer ear fillet radii and inner ferrule clearance were pixel-calibrated rather than explicitly dimensioned on the 2016 drawing, verify one test print with digital calipers before surgical use:

1. **5050 LED fit:** `Kingbright AAAF5051-04` seats cleanly face-down into the `5.01 × 4.99 mm` pocket without forcing leads.
2. **Ferrule fit:** `1.25–1.27 mm` zirconia ferrule slides cleanly into `FERRULE_INNER_D` (`1.28 mm` default; tweak `±0.03 mm` for resin shrinkage).
3. **Magnet polarity & press fit:** Two `1/16"` (`1.5875 mm`) magnets seat flush in the `Ø1.61 × 0.50 mm` pockets with opposing polarities.
4. **Blue die optical alignment:** Power the blue LED (`D9`) at low brightness and confirm peak transmission through the ferrule tip.
