#!/usr/bin/env python3
"""Generate pixel-calibrated orthographic overlay verification of HB_B10 against
the original 2016 engineering drawing, plus ready-to-print STL meshes (using a
high-resolution marching/layered voxel-to-surface or exact analytic extrusion
generator in pure Python + NumPy — no external CAD engine required).
"""

from __future__ import annotations

import math
import os
import struct
from typing import List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
import numpy as np
from PIL import Image

REF_DRAWING = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../reference/baseplate_HB_B10_drawing.png")
)
OUT_DIR = os.path.dirname(__file__)
STL_DIR = os.path.join(OUT_DIR, "stl")

# --- HB_B10 Exact Parameters (mm) ---
BODY_W = 7.03
BODY_L = 9.01
BODY_R = 0.60
FLANGE_H = 2.68
BOSS_H = 1.90
TOTAL_H = FLANGE_H + BOSS_H  # 4.58 mm
BOSS_L = 7.01

EAR_X = 4.31
EAR_R = 1.80                 # Total width = 2 * (4.31 + 1.80) = 12.22 mm
MAGNET_D = 1.61
MAGNET_DEPTH = 0.50

CAVITY_W = 5.01
LEAD_SLOT_L = 7.01
LEAD_SLOT_DEPTH = 0.80
LED_POCKET_L = 4.99
LED_POCKET_DEPTH = 1.30

FERRULE_CBORE_D = 2.08
FERRULE_BORE_H = 2.09
FERRULE_INNER_D = 1.28
FERRULE_X = (CAVITY_W / 2.0) - 1.75     # +0.755 mm
FERRULE_Y = (LED_POCKET_L / 2.0) - 2.00 # +0.495 mm


def rounded_rect_pts(w: float, l: float, r: float, segs: int = 8) -> List[Tuple[float, float]]:
    pts = []
    hw, hl = w / 2.0 - r, l / 2.0 - r
    corners = [(hw, hl, 0), (-hw, hl, 90), (-hw, -hl, 180), (hw, -hl, 270)]
    for cx, cy, start_deg in corners:
        for k in range(segs + 1):
            a = math.radians(start_deg + 90.0 * k / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def write_binary_stl(path: str, tris: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    header = b"CerebraLux v1.0 Parametric STL (mm) - Phase 1 Recovery".ljust(80, b"\0")[:80]
    with open(path, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            nlen = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            f.write(struct.pack("<12fH", nx / nlen, ny / nlen, nz / nlen, *a, *b, *c, 0))


def voxels_to_watertight_stl(occ: np.ndarray, x0: float, y0: float, z0: float, dx: float, dy: float, dz: float) -> List:
    """Convert a 3D boolean occupancy grid into a compact watertight manifold STL mesh
    using 1D run-length quad merging on each face direction."""
    p = np.pad(occ, 1, mode="constant", constant_values=False)
    nx_g, ny_g, nz_g = occ.shape
    tris = []

    def add_quad(v0, v1, v2, v3):
        tris.append((v0, v1, v2))
        tris.append((v0, v2, v3))

    def runs_1d(mask_1d: np.ndarray):
        idx = np.flatnonzero(mask_1d)
        if idx.size == 0:
            return []
        splits = np.where(np.diff(idx) > 1)[0] + 1
        groups = np.split(idx, splits)
        return [(int(g[0]), int(g[-1]) + 1) for g in groups]

    # +X and -X faces: merge along Y runs
    px_mask = p[1:-1, 1:-1, 1:-1] & ~p[2:, 1:-1, 1:-1]
    mx_mask = p[1:-1, 1:-1, 1:-1] & ~p[:-2, 1:-1, 1:-1]
    for i in range(nx_g):
        for k in range(nz_g):
            z1, z2 = z0 + k * dz, z0 + (k + 1) * dz
            if px_mask[i, :, k].any():
                x = x0 + (i + 1) * dx
                for j1, j2 in runs_1d(px_mask[i, :, k]):
                    y1, y2 = y0 + j1 * dy, y0 + j2 * dy
                    add_quad((x, y1, z1), (x, y2, z1), (x, y2, z2), (x, y1, z2))
            if mx_mask[i, :, k].any():
                x = x0 + i * dx
                for j1, j2 in runs_1d(mx_mask[i, :, k]):
                    y1, y2 = y0 + j1 * dy, y0 + j2 * dy
                    add_quad((x, y2, z1), (x, y1, z1), (x, y1, z2), (x, y2, z2))

    # +Y and -Y faces: merge along X runs
    py_mask = p[1:-1, 1:-1, 1:-1] & ~p[1:-1, 2:, 1:-1]
    my_mask = p[1:-1, 1:-1, 1:-1] & ~p[1:-1, :-2, 1:-1]
    for j in range(ny_g):
        for k in range(nz_g):
            z1, z2 = z0 + k * dz, z0 + (k + 1) * dz
            if py_mask[:, j, k].any():
                y = y0 + (j + 1) * dy
                for i1, i2 in runs_1d(py_mask[:, j, k]):
                    x1, x2 = x0 + i1 * dx, x0 + i2 * dx
                    add_quad((x2, y, z1), (x1, y, z1), (x1, y, z2), (x2, y, z2))
            if my_mask[:, j, k].any():
                y = y0 + j * dy
                for i1, i2 in runs_1d(my_mask[:, j, k]):
                    x1, x2 = x0 + i1 * dx, x0 + i2 * dx
                    add_quad((x1, y, z1), (x2, y, z1), (x2, y, z2), (x1, y, z2))

    # +Z and -Z faces: merge along X runs
    pz_mask = p[1:-1, 1:-1, 1:-1] & ~p[1:-1, 1:-1, 2:]
    mz_mask = p[1:-1, 1:-1, 1:-1] & ~p[1:-1, 1:-1, :-2]
    for k in range(nz_g):
        for j in range(ny_g):
            y1, y2 = y0 + j * dy, y0 + (j + 1) * dy
            if pz_mask[:, j, k].any():
                z = z0 + (k + 1) * dz
                for i1, i2 in runs_1d(pz_mask[:, j, k]):
                    x1, x2 = x0 + i1 * dx, x0 + i2 * dx
                    add_quad((x1, y1, z), (x2, y1, z), (x2, y2, z), (x1, y2, z))
            if mz_mask[:, j, k].any():
                z = z0 + k * dz
                for i1, i2 in runs_1d(mz_mask[:, j, k]):
                    x1, x2 = x0 + i1 * dx, x0 + i2 * dx
                    add_quad((x1, y2, z), (x2, y2, z), (x2, y1, z), (x1, y1, z))

    return tris


def in_rounded_rect(X: np.ndarray, Y: np.ndarray, w: float, l: float, r: float) -> np.ndarray:
    qx = np.maximum(np.abs(X) - (w / 2.0 - r), 0.0)
    qy = np.maximum(np.abs(Y) - (l / 2.0 - r), 0.0)
    return (qx * qx + qy * qy) <= (r * r)


def in_hb_b10_top(X: np.ndarray, Y: np.ndarray, clearance: float = 0.0) -> np.ndarray:
    body = in_rounded_rect(X, Y, BODY_W + 2 * clearance, BODY_L + 2 * clearance, BODY_R)
    ear_l = ((X + EAR_X) ** 2 + Y ** 2) <= ((EAR_R + clearance) ** 2)
    ear_r = ((X - EAR_X) ** 2 + Y ** 2) <= ((EAR_R + clearance) ** 2)
    bridge = (np.abs(X) <= EAR_X) & (np.abs(Y) <= (EAR_R + clearance))
    return body | ear_l | ear_r | bridge


def generate_stls() -> None:
    # 1. Baseplate HB_B10 (0.08 mm grid -> ~0.04 mm accuracy, watertight manifold)
    dx = dy = 0.08
    dz = 0.08
    xs = np.arange(-6.20, 6.20 + dx / 2, dx)
    ys = np.arange(-4.60, 4.60 + dy / 2, dy)
    zs = np.arange(0.0, TOTAL_H + dz / 2, dz)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")

    lower = in_rounded_rect(X, Y, BODY_W, BOSS_L, BODY_R) & (Z < BOSS_H)
    upper = in_hb_b10_top(X, Y, 0.0) & (Z >= BOSS_H) & (Z <= TOTAL_H)
    occ = lower | upper

    # Subtract lead slot (depth 0.80 from top) & LED pocket (depth 1.30 from top)
    lead_cut = (np.abs(X) <= CAVITY_W / 2.0) & (np.abs(Y) <= LEAD_SLOT_L / 2.0) & (Z >= TOTAL_H - LEAD_SLOT_DEPTH)
    led_cut = (np.abs(X) <= CAVITY_W / 2.0) & (np.abs(Y) <= LED_POCKET_L / 2.0) & (Z >= TOTAL_H - LED_POCKET_DEPTH)

    # Subtract magnet pockets
    mag_l = (((X + EAR_X) ** 2 + Y ** 2) <= (MAGNET_D / 2.0) ** 2) & (Z >= TOTAL_H - MAGNET_DEPTH)
    mag_r = (((X - EAR_X) ** 2 + Y ** 2) <= (MAGNET_D / 2.0) ** 2) & (Z >= TOTAL_H - MAGNET_DEPTH)

    # Subtract ferrule through-hole & bottom counterbore
    r2_ferrule = (X - FERRULE_X) ** 2 + (Y - FERRULE_Y) ** 2
    fer_thru = r2_ferrule <= (FERRULE_INNER_D / 2.0) ** 2
    fer_cbore = (r2_ferrule <= (FERRULE_CBORE_D / 2.0) ** 2) & (Z <= FERRULE_BORE_H)

    occ = occ & ~(lead_cut | led_cut | mag_l | mag_r | fer_thru | fer_cbore)

    # Verify exact bounding box of occupied voxels
    ix, iy, iz = np.where(occ)
    bw = (xs[ix.max()] - xs[ix.min()]) + dx
    bl = (ys[iy.max()] - ys[iy.min()]) + dy
    bh = (zs[iz.max()] - zs[iz.min()]) + dz
    print(f"HB_B10 STL bounding box: {bw:.2f} x {bl:.2f} x {bh:.2f} mm (target: 12.22 x 9.01 x 4.58 mm)")
    tris = voxels_to_watertight_stl(occ, xs[0] - dx / 2, ys[0] - dy / 2, zs[0] - dz / 2, dx, dy, dz)
    write_binary_stl(os.path.join(STL_DIR, "cerebralux_v1_baseplate_HB_B10.stl"), tris)
    print(f"Wrote cerebralux_v1_baseplate_HB_B10.stl ({len(tris):,} triangles)")

    # 2. Stereotaxic Adapter (0.15 mm grid)
    dx2 = dy2 = dz2 = 0.15
    xs2 = np.arange(-6.3, 6.3 + dx2 / 2, dx2)
    ys2 = np.arange(-4.65, 4.65 + dy2 / 2, dy2)
    zs2 = np.arange(0.0, 23.0 + dz2 / 2, dz2)
    X2, Y2, Z2 = np.meshgrid(xs2, ys2, zs2, indexing="ij")
    key = (np.abs(X2) <= 4.85 / 2.0) & (np.abs(Y2) <= 4.85 / 2.0) & (Z2 < 1.0)
    cap = in_rounded_rect(X2, Y2, 12.22, 9.01, 1.5) & (Z2 >= 1.0) & (Z2 < 5.0)
    shaft = ((X2 ** 2 + Y2 ** 2) <= (6.35 / 2.0) ** 2) & (Z2 >= 5.0) & (Z2 <= 23.0)
    mags = ((((X2 + EAR_X) ** 2 + Y2 ** 2) <= (MAGNET_D / 2.0) ** 2) | (((X2 - EAR_X) ** 2 + Y2 ** 2) <= (MAGNET_D / 2.0) ** 2)) & (Z2 >= 1.0) & (Z2 < 2.1)
    occ2 = (key | cap | shaft) & ~mags
    tris2 = voxels_to_watertight_stl(occ2, xs2[0] - dx2 / 2, ys2[0] - dy2 / 2, zs2[0] - dz2 / 2, dx2, dy2, dz2)
    write_binary_stl(os.path.join(STL_DIR, "cerebralux_v1_stereotaxic_adapter.stl"), tris2)
    print(f"Wrote cerebralux_v1_stereotaxic_adapter.stl ({len(tris2):,} triangles)")

    # 3. Spoilholder CNC Fixture (0.25 mm grid)
    dx3 = dy3 = dz3 = 0.25
    xs3 = np.arange(-15.0, 15.0 + dx3 / 2, dx3)
    ys3 = np.arange(-32.5, 32.5 + dy3 / 2, dy3)
    zs3 = np.arange(0.0, 12.75 + dz3 / 2, dz3)
    X3, Y3, Z3 = np.meshgrid(xs3, ys3, zs3, indexing="ij")
    blk = (np.abs(X3) <= 29.97 / 2.0) & (np.abs(Y3) <= 64.97 / 2.0) & (Z3 <= 12.70)
    pocket = in_hb_b10_top(X3, Y3, 0.08) & (Z3 >= 12.70 - 2.75)
    holes = ((X3 ** 2 + (Y3 - 20.0) ** 2) <= 2.75 ** 2) | ((X3 ** 2 + (Y3 + 20.0) ** 2) <= 2.75 ** 2)
    occ3 = blk & ~(pocket | holes)
    tris3 = voxels_to_watertight_stl(occ3, xs3[0] - dx3 / 2, ys3[0] - dy3 / 2, zs3[0] - dz3 / 2, dx3, dy3, dz3)
    write_binary_stl(os.path.join(STL_DIR, "cerebralux_v1_spoilholder.stl"), tris3)
    print(f"Wrote cerebralux_v1_spoilholder.stl ({len(tris3):,} triangles)")


def generate_overlay_verification() -> None:
    """Overlay parametric HB_B10 geometry on the original 2D drawing to verify fit."""
    img = Image.open(REF_DRAWING).convert("RGB")
    fig, ax = plt.subplots(figsize=(11, 7.8), dpi=160)
    ax.imshow(img)

    # TOP VIEW calibrated origin & scale (measured earlier from pixel profiles):
    # center_x = 917.0, center_y = 384.5, scale = 29.706 px/mm
    cx, cy, s = 917.0, 384.5, 29.706

    def top_pt(mx: float, my: float) -> Tuple[float, float]:
        return cx + mx * s, cy - my * s

    # Outer main body
    body_poly = [top_pt(x, y) for x, y in rounded_rect_pts(BODY_W, BODY_L, BODY_R)]
    ax.add_patch(Polygon(body_poly, closed=True, fill=False, edgecolor="#00b4d8", lw=1.8, label="Reconstructed HB_B10"))
    # Ears & magnet holes
    for sx in (-EAR_X, EAR_X):
        ex, ey = top_pt(sx, 0.0)
        ax.add_patch(Circle((ex, ey), EAR_R * s, fill=False, edgecolor="#00b4d8", lw=1.6, ls="--"))
        ax.add_patch(Circle((ex, ey), (MAGNET_D / 2.0) * s, fill=False, edgecolor="#e63946", lw=1.6))
    # Lead slot & central LED pocket
    lx, ly = top_pt(-CAVITY_W / 2.0, LEAD_SLOT_L / 2.0)
    ax.add_patch(Rectangle((lx, ly), CAVITY_W * s, LEAD_SLOT_L * s, fill=False, edgecolor="#e63946", lw=1.5))
    px, py = top_pt(-CAVITY_W / 2.0, LED_POCKET_L / 2.0)
    ax.add_patch(Rectangle((px, py), CAVITY_W * s, LED_POCKET_L * s, fill=False, edgecolor="#2a9d8f", lw=1.4))
    # Ferrule inner & counterbore
    fx, fy = top_pt(FERRULE_X, FERRULE_Y)
    ax.add_patch(Circle((fx, fy), (FERRULE_CBORE_D / 2.0) * s, fill=False, edgecolor="#e63946", lw=1.6))
    ax.add_patch(Circle((fx, fy), (FERRULE_INNER_D / 2.0) * s, fill=False, edgecolor="#2a9d8f", lw=1.5))

    # SIDE VIEW calibrated origin & scale:
    # center_x = 342.0, top_y = 154.5, scale = 20.961 px/mm
    scx, sty, ss = 342.0, 154.5, 20.961
    total_w = 2.0 * (EAR_X + EAR_R)
    ax.add_patch(Rectangle((scx - (total_w / 2.0) * ss, sty), total_w * ss, FLANGE_H * ss, fill=False, edgecolor="#00b4d8", lw=1.8))
    ax.add_patch(Rectangle((scx - (BODY_W / 2.0) * ss, sty + FLANGE_H * ss), BODY_W * ss, BOSS_H * ss, fill=False, edgecolor="#00b4d8", lw=1.8))
    ax.add_patch(Rectangle((scx - (CAVITY_W / 2.0) * ss, sty), CAVITY_W * ss, LED_POCKET_DEPTH * ss, fill=False, edgecolor="#2a9d8f", lw=1.4, ls="--"))
    ax.add_patch(Rectangle((scx - (CAVITY_W / 2.0) * ss, sty), CAVITY_W * ss, LEAD_SLOT_DEPTH * ss, fill=False, edgecolor="#e63946", lw=1.2, ls=":"))

    ax.set_title(
        "HB_B10 Parametric CAD Verification Overlay (Cyan/Red/Green = Reconstructed Model over Original 2016 Drawing)\n"
        "Outer Envelope: 12.22 × 9.01 × 4.58 mm | Magnet Spacing: 8.62 mm | Ferrule Offset: (2.00, 1.75) mm",
        fontsize=10,
        fontweight="bold",
    )
    ax.axis("off")
    fig.tight_layout()
    out_img = os.path.join(OUT_DIR, "hb_b10_overlay_verification.png")
    fig.savefig(out_img, dpi=160, facecolor="white")
    print(f"Wrote {out_img}")


if __name__ == "__main__":
    generate_stls()
    generate_overlay_verification()
