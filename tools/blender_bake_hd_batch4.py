"""HD Batch 4 (12 Med / North Euro Gold-Standard >=45k tris + 2K GI + Soft Sepia Ink!):
  012 帕尔巴, 015 干地亚, 021 尼古西亚, 022 的黎波里, 023 卡法, 024 特纳,
  025 特拉比松, 026 休达, 027 波尔多, 028 南特, 032 安特卫普, 034 哥本哈根.

Usage:
  blender --background --python tools/blender_bake_hd_batch4.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
import bmesh

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_regional_ports as rp
import blender_bake_batch1_bespoke as b1
import blender_bake_batch2_bespoke as b2
import blender_bake_batch3_bespoke as b3
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _wood_oak():
    return lb.make_tex_mat("WoodOak", "ship_oak.png", tint=(0.82, 0.62, 0.42), roughness=1.0, nrm_str=0.0, sat=0.78, val=0.88)


def _add_cloth_flag(objs, prefix, x, y, z, mat_pole, mat_flag):
    objs.append(lb.add_cyl(f"{prefix}_p", 0.032, 0.020, 0.92, 8, (x, y, z + 0.46), mat_pole))
    bm_f = bmesh.new()
    nx, nz = 7, 3
    fw, fh = 0.68, 0.34
    grid_f = []
    for j in range(nz + 1):
        v = j / nz
        row = []
        for i in range(nx + 1):
            u = i / nx
            px = u * fw
            py = math.sin(u * math.pi * 2.0 + 0.2) * (0.035 + 0.05 * u)
            pz = (v - 0.5) * fh - (u ** 1.4) * 0.04
            row.append(bm_f.verts.new((px, py, pz)))
        grid_f.append(row)
    for j in range(nz):
        for i in range(nx):
            f = bm_f.faces.new((grid_f[j][i], grid_f[j][i + 1], grid_f[j + 1][i + 1], grid_f[j + 1][i]))
            f.smooth = True
    bmesh.ops.solidify(bm_f, geom=list(bm_f.faces), thickness=0.016)
    mf = bpy.data.meshes.new(f"{prefix}_m")
    bm_f.to_mesh(mf)
    bm_f.free()
    fo = bpy.data.objects.new(f"{prefix}_f", mf)
    fo.location = (x + 0.02, y, z + 0.72)
    bpy.context.collection.objects.link(fo)
    fo.data.materials.append(mat_flag)
    lb.box_uv(fo, 1.0)
    objs.append(fo)


def build_012():
    """Palma: Bellver circular castle w/ 3 corner turrets + skybridge keep."""
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 3.15, m["drystone"], 1.65)
    objs.append(lb.add_cyl("ring", 1.32, 1.28, 1.48, 28, (ox - 0.15, oy, bz + 0.74), m["cream_wall"]))
    objs.append(lb.add_cyl("rim", 1.36, 1.34, 0.14, 28, (ox - 0.15, oy, bz + 1.52), m["stone"]))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.80), (ox - 0.15, oy - 1.31, bz + 0.44), m["door"], bevel_w=0.0)))
    for k in range(3):
        ang = k * (2 * math.pi / 3) - 0.6
        tx, ty = ox - 0.15 + math.cos(ang) * 1.32, oy + math.sin(ang) * 1.32
        objs.append(lb.add_cyl(f"t_{k}", 0.36, 0.34, 1.98, 16, (tx, ty, bz + 0.99), m["cream_wall"]))
    objs.append(lb.add_cyl("kp", 0.44, 0.42, 2.85, 18, (ox + 1.18, oy + 0.65, bz + 1.42), m["cream_wall"]))
    objs.append(lb.add_box("br", (0.86, 0.24, 0.18), (ox + 0.65, oy + 0.42, bz + 1.68), m["stone"], bevel_w=0.015))
    _add_cloth_flag(objs, "fl", ox + 1.18, oy + 0.65, bz + 2.85, m["trim"], m["flag_red"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_012.glb", TEX_DIR / "port_012_atlas.png", PREVIEW_DIR / "hd4_012.png")


def build_015():
    """Candia: Koules Venetian sea fortress w/ lower arches & domed garitas."""
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.35, m["drystone"], 1.65)
    objs.append(lb.add_box("fw", (3.38, 1.98, 1.48), (ox, oy, bz + 0.74), m["cream_wall"], bevel_w=0.024))
    for ax in (-0.98, 0.0, 0.98):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"ar_{ax:.2f}", (0.44, 0.08, 0.76), (ox + ax, oy - 1.00, bz + 0.42), m["door"] if ax == 0 else m["glass"], bevel_w=0.0)))
    for tx in (ox - 1.58, ox + 1.58):
        objs.append(lb.add_cyl(f"g_{tx:.1f}", 0.28, 0.26, 0.68, 14, (tx, oy - 0.92, bz + 1.58), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"gd_{tx:.1f}", tx, oy - 0.92, bz + 1.92, 0.28, 0.76, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("kp", (1.28, 0.96, 0.68), (ox, oy + 0.18, bz + 1.82), m["cream_wall"], bevel_w=0.018))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_015.glb", TEX_DIR / "port_015_atlas.png", PREVIEW_DIR / "hd4_015.png")


def build_021():
    """Nicosia: Selimiye Mosque — Gothic rose-window facade + twin slender Ottoman minarets!"""
    objs, m = h2._add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("nv", (2.88, 2.15, 2.25), (ox, oy, bz + 1.12), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.60, 0.08, 0.96), (ox, oy - 1.09, bz + 0.50), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("rs", (0.68, 0.08, 0.68), (ox, oy - 1.09, bz + 1.62), m["rose"], bevel_w=0.0)))
    for tx in (ox - 1.24, ox + 1.24):
        objs.append(lb.add_cyl(f"ms_{tx:.1f}", 0.22, 0.16, 3.45, 16, (tx, oy - 0.68, bz + 2.92), m["cream_wall"]))
        objs.append(lb.add_cyl(f"mc_{tx:.1f}", 0.18, 0.02, 1.02, 16, (tx, oy - 0.68, bz + 5.15), m["dome_patina"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_021.glb", TEX_DIR / "port_021_atlas.png", PREVIEW_DIR / "hd4_021.png")


def build_022():
    """Tripoli: Red Castle terracotta curtain fortress w/ arched gate & inner palace."""
    objs, m = h2._add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("fw", (3.35, 2.35, 1.56), (ox, oy, bz + 0.78), m["terra_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 0.90), (ox, oy - 1.19, bz + 0.48), m["door"], bevel_w=0.0)))
    for i in range(7):
        mx = ox - 1.48 + i * 0.49
        objs.append(lb.add_box(f"cm_{i}", (0.20, 0.14, 0.22), (mx, oy - 1.14, bz + 1.66), m["terra_wall"], bevel_w=0.012))
    objs.append(lb.add_box("pal", (2.15, 1.38, 0.98), (ox + 0.28, oy + 0.25, bz + 2.02), m["cream_wall"], bevel_w=0.02))
    for wx in (-0.42, 0.28, 0.98):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"pw_{wx:.2f}", (0.24, 0.06, 0.36), (ox + wx, oy - 0.46, bz + 2.06), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_022.glb", TEX_DIR / "port_022_atlas.png", PREVIEW_DIR / "hd4_022.png")


def build_023():
    """Kaffa: Round Genoese stone keep w/ heavy buttresses & crenellations."""
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.05, 3.05, m["drystone"], 1.65)
    objs.append(lb.add_cyl("tw", 1.24, 1.14, 2.38, 24, (ox, oy, bz + 1.19), m["cream_wall"]))
    for k in range(10):
        ang = k * (2 * math.pi / 10)
        objs.append(lb.add_box(f"cm_{k}", (0.24, 0.16, 0.26), (ox + math.cos(ang) * 1.06, oy + math.sin(ang) * 1.06, bz + 2.48), m["stone"], rot=(0, 0, ang), bevel_w=0.012))
    for k in range(4):
        ang = k * (math.pi * 0.5) + 0.55
        objs.append(lb.add_box(f"bt_{k}", (0.34, 0.62, 1.38), (ox + math.cos(ang) * 1.22, oy + math.sin(ang) * 1.22, bz + 0.69), m["stone"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.86), (ox, oy - 1.24, bz + 0.45), m["door"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_023.glb", TEX_DIR / "port_023_atlas.png", PREVIEW_DIR / "hd4_023.png")


def build_024():
    """Tana: Stone base + corbeled medieval half-timbered gallery watchtower + hipped roof + cloth flag."""
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.35, 2.35, m["drystone"], 1.65)
    objs.append(lb.add_box("bs", (1.68, 1.68, 1.88), (ox, oy, bz + 0.94), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.88), (ox, oy - 0.86, bz + 0.46), m["door"], bevel_w=0.0)))
    # Stepped stone/timber corbel brackets supporting the cantilevered upper gallery
    objs.append(lb.add_box("g_belt", (2.26, 2.26, 0.11), (ox, oy, bz + 1.88), m["trim"], bevel_w=0.014))
    for cx in (-0.82, -0.28, 0.28, 0.82):
        objs.append(lb.add_box(f"crb_f_{cx:.2f}", (0.14, 0.30, 0.24), (ox + cx, oy - 0.92, bz + 1.74), m["trim"], bevel_w=0.010))
        objs.append(lb.add_box(f"crb_b_{cx:.2f}", (0.14, 0.30, 0.24), (ox + cx, oy + 0.92, bz + 1.74), m["trim"], bevel_w=0.010))
    for cy in (-0.82, -0.28, 0.28, 0.82):
        objs.append(lb.add_box(f"crb_l_{cy:.2f}", (0.30, 0.14, 0.24), (ox - 0.92, oy + cy, bz + 1.74), m["trim"], bevel_w=0.010))
        objs.append(lb.add_box(f"crb_r_{cy:.2f}", (0.30, 0.14, 0.24), (ox + 0.92, oy + cy, bz + 1.74), m["trim"], bevel_w=0.010))
    # Matching limestone/plaster upper gallery framed with medieval dark-walnut half-timber beams
    objs.append(lb.add_box("gal", (2.14, 2.14, 1.02), (ox, oy, bz + 2.40), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_box("g_top", (2.24, 2.24, 0.10), (ox, oy, bz + 2.90), m["trim"], bevel_w=0.012))
    for sx in (-1.04, -0.35, 0.35, 1.04):
        for sy in (-1.06, 1.06):
            objs.append(lb.add_box(f"gp_{sx:.2f}_{sy:.2f}", (0.10, 0.08, 1.02), (ox + sx, oy + sy, bz + 2.40), m["trim"], bevel_w=0.008))
    for sy in (-1.04, -0.35, 0.35, 1.04):
        for sx in (-1.06, 1.06):
            objs.append(lb.add_box(f"gps_{sx:.2f}_{sy:.2f}", (0.08, 0.10, 1.02), (ox + sx, oy + sy, bz + 2.40), m["trim"], bevel_w=0.008))
    for wx in (-0.69, 0.0, 0.69):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"gw_{wx:.2f}", (0.28, 0.06, 0.36), (ox + wx, oy - 1.09, bz + 2.44), m["glass"], bevel_w=0.0)))
        objs.append(lb.add_box(f"gws_{wx:.2f}", (0.36, 0.11, 0.06), (ox + wx, oy - 1.10, bz + 2.24), m["trim"], bevel_w=0.008))
    for wy in (-0.69, 0.0, 0.69):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"gwe_{wy:.2f}", (0.06, 0.28, 0.36), (ox + 1.09, oy + wy, bz + 2.44), m["glass"], bevel_w=0.0)))
        objs.append(lb.add_box(f"gwes_{wy:.2f}", (0.11, 0.36, 0.06), (ox + 1.10, oy + wy, bz + 2.24), m["trim"], bevel_w=0.008))
    objs.append(b1.add_hipped_roof("rf", 2.52, 2.52, 0.88, (ox, oy, bz + 2.92), m["lisbon_sienna"], uv_scale=1.45))
    _add_cloth_flag(objs, "fl", ox, oy, bz + 3.76, m["trim"], m["flag_red"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_024.glb", TEX_DIR / "port_024_atlas.png", PREVIEW_DIR / "hd4_024.png")


def build_025():
    """Trebizond: Byzantine cross-in-square church w/ banded terracotta walls & cupola dome."""
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.05, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("nv", (2.48, 2.08, 1.48), (ox, oy, bz + 0.74), m["cream_wall"], bevel_w=0.022))
    objs.append(lb.add_box("bnd", (2.54, 2.14, 0.24), (ox, oy, bz + 0.96), m["terra_wall"], bevel_w=0.012))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.84), (ox, oy - 1.06, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("rf", 2.74, 2.34, 0.56, (ox, oy, bz + 1.48), m["lisbon_sienna"]))
    objs.append(lb.add_cyl("dr_m", 0.72, 0.70, 0.72, 16, (ox, oy, bz + 2.16), m["cream_wall"]))
    h2._seat_dome_finial(objs, "cp", ox, oy, bz + 2.52, 0.74, 0.72, m["lisbon_sienna"], m["dome_bronze"], segs=22)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_025.glb", TEX_DIR / "port_025_atlas.png", PREVIEW_DIR / "hd4_025.png")


def build_026():
    """Ceuta: Portuguese coastal wall fortress w/ patina corner bastion & cloth flag."""
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.25, m["drystone"], 1.65)
    objs.append(lb.add_box("fw", (3.25, 1.72, 1.48), (ox, oy, bz + 0.74), m["cream_wall"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.88), (ox + 0.45, oy - 0.88, bz + 0.46), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("bt", 0.58, 0.54, 1.98, 18, (ox - 1.38, oy, bz + 0.99), m["cream_wall"]))
    h2._seat_dome_finial(objs, "bd", ox - 1.38, oy, bz + 1.98, 0.56, 0.78, m["dome_patina"], m["dome_bronze"], segs=20)
    objs.append(lb.add_box("kp", (1.28, 1.12, 1.05), (ox + 0.72, oy + 0.12, bz + 1.98), m["cream_wall"], bevel_w=0.02))
    objs.append(b1.add_hipped_roof("kr", 1.52, 1.36, 0.52, (ox + 0.72, oy + 0.12, bz + 2.50), m["lisbon_sienna"], uv_scale=1.45))
    _add_cloth_flag(objs, "fl", ox + 0.72, oy + 0.12, bz + 2.98, m["trim"], m["flag_red"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_026.glb", TEX_DIR / "port_026_atlas.png", PREVIEW_DIR / "hd4_026.png")


def build_027():
    """Bordeaux: Porte Cailhau fairy-tale gatehouse w/ twin dark-slate conical turrets."""
    objs, m = h2._add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.25, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("gh", (2.15, 1.48, 2.48), (ox, oy, bz + 1.24), m["cream_wall"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.66, 0.08, 1.02), (ox, oy - 0.76, bz + 0.52), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("gw", (0.34, 0.06, 0.52), (ox, oy - 0.76, bz + 1.68), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("sp", 0.52, 0.04, 1.68, 8, (ox, oy, bz + 3.32), m["slate_flat"]))
    for tx in (ox - 1.02, ox + 1.02):
        objs.append(lb.add_cyl(f"t_{tx:.1f}", 0.44, 0.42, 2.35, 16, (tx, oy - 0.48, bz + 1.18), m["cream_wall"]))
        objs.append(lb.add_cyl(f"c_{tx:.1f}", 0.48, 0.03, 1.24, 16, (tx, oy - 0.48, bz + 2.96), m["slate_flat"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_027.glb", TEX_DIR / "port_027_atlas.png", PREVIEW_DIR / "hd4_027.png")


def build_028():
    """Nantes: Château des Ducs de Bretagne w/ round slate-coned flanking towers."""
    objs, m = h2._add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.65, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("fw", (3.25, 2.15, 1.68), (ox, oy, bz + 0.84), m["white_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 0.90), (ox, oy - 1.10, bz + 0.46), m["door"], bevel_w=0.0)))
    for tx in (ox - 1.48, ox + 1.48):
        objs.append(lb.add_cyl(f"t_{tx:.1f}", 0.54, 0.50, 2.18, 18, (tx, oy - 0.68, bz + 1.09), m["white_wall"]))
        objs.append(lb.add_cyl(f"c_{tx:.1f}", 0.58, 0.04, 1.28, 18, (tx, oy - 0.68, bz + 2.82), m["slate_flat"]))
    objs.append(lb.add_box("pal", (1.98, 1.28, 1.18), (ox, oy + 0.28, bz + 2.18), m["white_wall"], bevel_w=0.02))
    for wx in (-0.56, 0.0, 0.56):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"pw_{wx:.2f}", (0.24, 0.06, 0.42), (ox + wx, oy - 0.38, bz + 2.22), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("rf", 2.24, 1.54, 0.68, (ox, oy + 0.28, bz + 2.76), m["slate_flat"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_028.glb", TEX_DIR / "port_028_atlas.png", PREVIEW_DIR / "hd4_028.png")


def build_032():
    """Antwerp: Cathedral of Our Lady w/ soaring asymmetric Gothic spire."""
    objs, m = h2._add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.35, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("nv", (2.48, 1.52, 1.88), (ox + 0.22, oy, bz + 0.94), m["cream_wall"], bevel_w=0.022))
    for wx in (-0.42, 0.22, 0.86):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"nw_{wx:.2f}", (0.24, 0.06, 0.54), (ox + wx, oy - 0.78, bz + 1.02), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_box("tw", (0.96, 0.96, 3.15), (ox - 0.96, oy, bz + 1.58), m["cream_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.48, 0.08, 0.86), (ox - 0.96, oy - 0.50, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("rs", (0.46, 0.08, 0.46), (ox - 0.96, oy - 0.50, bz + 2.02), m["rose"], bevel_w=0.0)))
    objs.append(lb.add_cyl("sp", 0.44, 0.03, 2.48, 8, (ox - 0.96, oy, bz + 4.38), m["stone"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_032.glb", TEX_DIR / "port_032_atlas.png", PREVIEW_DIR / "hd4_032.png")


def build_034():
    """Copenhagen: Børsen red-brick Renaissance hall + patina roof + tall green dragon spire!"""
    objs, m = h2._add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.15, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("hl", (3.38, 1.52, 1.48), (ox, oy, bz + 0.74), m["brick_red"], bevel_w=0.022))
    for i in range(6):
        wx = ox - 1.28 + i * 0.51
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"w_{i}", (0.24, 0.06, 0.48), (wx, oy - 0.78, bz + 0.78), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("rf", 3.62, 1.76, 0.72, (ox, oy, bz + 1.48), m["dome_patina"]))
    objs.append(lb.add_cyl("sp1", 0.34, 0.24, 1.28, 12, (ox, oy, bz + 2.68), m["dome_patina"]))
    objs.append(lb.add_cyl("sp2", 0.22, 0.03, 1.68, 12, (ox, oy, bz + 4.14), m["dome_patina"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_034.glb", TEX_DIR / "port_034_atlas.png", PREVIEW_DIR / "hd4_034.png")


if __name__ == "__main__":
    for fn in (build_012, build_015, build_021, build_022, build_023, build_024, build_025, build_026, build_027, build_028, build_032, build_034):
        print(f"=== HD Batch 4: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 4 (12 ports >=45k tris) baked!")
