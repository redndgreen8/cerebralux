# CerebraLux Mechanical & CAD Hardware

The original Fusion 360 (`.f3d`) CAD/CAM files for the baseplate (`HB_B10`), spoilholder, and stereotaxic adapter were not included in the recovered source archive. **Parametric reconstructions and ready-to-print watertight STLs are available in [`v1_parametric/`](v1_parametric/README.md).**

## Surviving Reference Assets (`reference/`)

* [`reference/baseplate_HB_B10_drawing.png`](reference/baseplate_HB_B10_drawing.png) — High-resolution (`1244 × 878`) 2D orthographic engineering drawing (`Cerebralux Base Plate HB_B10`, units in mm) from the published manual (Fig. 12).
* [`reference/spoilholder_render.png`](reference/spoilholder_render.png) — 3D CAD render of the `29.97 × 64.97 mm` double-sided CNC fixturing spoilholder (Fig. 11).
* [`reference/stereotaxic_adapter_photo.png`](reference/stereotaxic_adapter_photo.png) — Photo of the 3D-printed stereotaxic adapter mating the magnetic baseplate to a Kopf `1766-AP` cannula holder (Fig. 13).

## Extracted Known Dimensions (`HB_B10`)

| Feature | Dimension (mm) | Source |
| :--- | :--- | :--- |
| Overall bounding box (W × L × H) | `12.22 × 9.01 × 4.58` | Verified v1.0 outer envelope |
| LED cavity width | `5.01` | `HB_B10` drawing (Top View) |
| Total LED + lead recess length | `7.01` (`1.01` lead shelf each end) | `HB_B10` drawing (Top View) |
| Magnet pocket diameter × depth | `Ø1.61 × 0.50` (for `1/16"` magnets) | `HB_B10` drawing |
| Lead recess depth / LED pocket depth | `0.80` / `1.30` | `HB_B10` drawing (Side View) |
| Lower boss height | `1.90` | `HB_B10` drawing (Side View) |
| Ferrule counterbore diameter × bore height | `Ø2.08 × 2.09` (inner fit for `1.25–1.27 mm` ferrule) | `HB_B10` drawing |
| Ferrule center offset from LED inner corner | `2.00` (Y) × `1.75` (X) | `HB_B10` drawing (Top View) |

See [`docs/implementation_plan/phase-1-v1-recovery.md`](../../docs/implementation_plan/phase-1-v1-recovery.md) for the parametric CAD reconstruction plan (CadQuery / OpenSCAD → `.step` & `.stl`).
