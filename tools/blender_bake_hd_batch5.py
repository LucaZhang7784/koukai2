"""HD Batch 5 (12 North Euro / Caribbean Colonial Gold-Standard >=45k tris + 2K GI + Soft Sepia Ink!):
  035 汉堡, 036 奥斯陆, 037 斯德哥尔摩, 038 卢卑克, 039 但泽, 040 里加,
  041 卑尔根, 042 卡拉卡斯, 043 卡塔赫纳, 044 哈瓦那, 045 马加里塔, 046 巴拿马.

Usage:
  blender --background --python tools/blender_bake_hd_batch5.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_batch1_bespoke as b1
import blender_bake_batch2_bespoke as b2
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _extra_mats(m):
    m["wood_red"] = lb.make_tex_mat("WoodRed", "mt_limestone_real.png", tint=(0.76, 0.30, 0.24), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.84)
    m["wood_sage"] = lb.make_tex_mat("WoodSage", "mt_limestone_real.png", tint=(0.56, 0.68, 0.56), roughness=1.0, nrm_str=0.0, sat=0.52, val=0.84)
    m["wood_ochre"] = lb.make_tex_mat("WoodOchre", "mt_limestone_real.png", tint=(0.88, 0.70, 0.38), roughness=1.0, nrm_str=0.0, sat=0.74, val=0.90)
    m["stone_ochre"] = lb.make_tex_mat("StoneOchre", "mt_limestone_real.png", tint=(0.96, 0.80, 0.56), roughness=1.0, nrm_str=0.0, sat=0.68, val=0.94)
    return m


def build_035():
    """Hamburg: St. Michaelis red-brick Baroque church w/ slate roof & tall copper clock lantern (NO Islamic dome!)."""
    objs, m = h2._add_village("north"); ox, oy = -0.78, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.25, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("nv", (2.68, 1.92, 1.88), (ox + 0.28, oy, bz + 0.94), m["brick_red"], bevel_w=0.022))
    for wx in (-0.42, 0.28, 0.98):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"nw_{wx:.2f}", (0.24, 0.06, 0.54), (ox + wx, oy - 0.98, bz + 1.02), m["glass"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.48, 0.08, 0.78), (ox + 0.28, oy - 0.98, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("rf", 2.86, 2.12, 0.82, (ox + 0.28, oy, bz + 1.88), m["slate_flat"], uv_scale=1.2))
    tx, ty = ox - 1.12, oy
    objs.append(lb.add_box("t1", (1.16, 1.16, 3.15), (tx, ty, bz + 1.58), m["brick_red"], bevel_w=0.022))
    objs.append(lb.add_box("c1", (1.32, 1.32, 0.14), (tx, ty, bz + 3.18), m["white_wall"], bevel_w=0.014))
    objs.append(lb.add_box("clkb", (1.04, 1.04, 0.88), (tx, ty, bz + 3.68), m["slate_flat"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("clk_f", (0.56, 0.08, 0.56), (tx, ty - 0.54, bz + 3.68), m["clock"], bevel_w=0.0)))
    objs.append(lb.add_cyl("lan", 0.42, 0.40, 0.78, 12, (tx, ty, bz + 4.52), m["dome_patina"]))
    h2._seat_dome_finial(objs, "ld", tx, ty, bz + 4.90, 0.44, 0.88, m["dome_patina"], m["dome_bronze"], segs=20)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_035.glb", TEX_DIR / "port_035_atlas.png", PREVIEW_DIR / "hd5_035.png")


def build_036():
    """Oslo: Akershus Fortress stone citadel w/ slate-roofed red-brick hall + tall square clock tower."""
    objs, m = h2._add_village("north"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.55, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("wall", (3.45, 2.35, 1.38), (ox, oy, bz + 0.69), m["stone_cool"], bevel_w=0.024))
    objs.append(lb.add_box("hall", (2.22, 1.24, 1.62), (ox - 0.36, oy + 0.34, bz + 1.52), m["brick_red"], bevel_w=0.02))
    for wx in (-0.98, -0.36, 0.26):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"hw_{wx:.2f}", (0.24, 0.06, 0.44), (ox + wx, oy - 0.30, bz + 1.78), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("hr", 2.42, 1.42, 0.80, (ox - 0.36, oy + 0.34, bz + 2.32), m["slate_flat"], uv_scale=1.2))
    tx, ty = ox + 1.06, oy + 0.24
    objs.append(lb.add_box("tw", (0.98, 0.98, 3.12), (tx, ty, bz + 1.56), m["stone_cool"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.44, 0.08, 0.72), (tx, ty - 0.51, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("clk", (0.46, 0.08, 0.46), (tx, ty - 0.51, bz + 2.48), m["clock"], bevel_w=0.0)))
    objs.append(lb.add_cyl("tc", 0.58, 0.04, 1.28, 4, (tx, ty, bz + 3.74), m["slate_flat"], rot=(0, 0, math.pi / 4)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_036.glb", TEX_DIR / "port_036_atlas.png", PREVIEW_DIR / "hd5_036.png")


def build_037():
    """Stockholm: Tre Kronor Castle walled courtyard w/ corner turrets + stout round red-brick keep & patina cone."""
    objs, m = h2._add_village("north"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone_cool"], 1.70)
    objs.append(lb.add_box("wall", (3.35, 2.55, 1.25), (ox, oy, bz + 0.62), m["stone_cool"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.78), (ox + 0.25, oy - 1.29, bz + 0.42), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.60, oy - 1.20), (ox + 1.60, oy - 1.20), (ox - 1.60, oy + 1.20), (ox + 1.60, oy + 1.20)]:
        objs.append(lb.add_box(f"tt_{tx:.1f}_{ty:.1f}", (0.62, 0.62, 1.62), (tx, ty, bz + 0.80), m["stone_cool"], bevel_w=0.018))
        objs.append(lb.add_cyl(f"tc_{tx:.1f}_{ty:.1f}", 0.44, 0.04, 0.58, 4, (tx, ty, bz + 1.88), m["dome_patina"], rot=(0, 0, math.pi / 4)))
    objs.append(lb.add_cyl("kb", 1.16, 1.12, 1.48, 22, (ox, oy, bz + 1.46), m["stone_cool"]))
    objs.append(lb.add_cyl("kr", 1.12, 1.10, 1.46, 22, (ox, oy, bz + 2.92), m["brick_red"]))
    for ai in range(8):
        ang = ai * (math.pi * 2.0 / 8.0)
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"kw_{ai}", (0.20, 0.06, 0.34), (ox + math.cos(ang) * 1.12, oy + math.sin(ang) * 1.12, bz + 2.94), m["glass"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.0)))
    objs.append(lb.add_cyl("kc", 1.22, 0.05, 1.62, 22, (ox, oy, bz + 4.44), m["dome_patina"]))
    objs.append(lb.add_cyl("kf", 0.032, 0.012, 0.56, 8, (ox, oy, bz + 5.52), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_037.glb", TEX_DIR / "port_037_atlas.png", PREVIEW_DIR / "hd5_037.png")


def build_038():
    """Lübeck: Holstentor twin fat red-brick round towers w/ tall slate cones + stepped-gable gate."""
    objs, m = h2._add_village("north"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.05, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("mid", (1.68, 1.16, 2.34), (ox, oy, bz + 1.17), m["brick_red"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.68, 0.08, 1.02), (ox, oy - 0.60, bz + 0.52), m["door"], bevel_w=0.0)))
    for wx in (-0.42, 0.0, 0.42):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"mw_{wx:.2f}", (0.20, 0.06, 0.34), (ox + wx, oy - 0.60, bz + 1.68), m["glass"], bevel_w=0.0)))
    for si in range(3):
        objs.append(lb.add_box(f"gs_{si}", (1.52 - si * 0.42, 0.36, 0.34), (ox, oy - 0.30, bz + 2.50 + si * 0.32), m["brick_red"], bevel_w=0.016))
    for tx in (ox - 1.18, ox + 1.18):
        objs.append(lb.add_cyl(f"t_{tx:.1f}", 0.90, 0.86, 2.66, 22, (tx, oy, bz + 1.33), m["brick_red"]))
        for ai in range(6):
            ang = ai * (math.pi * 2.0 / 6.0)
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"w_{tx:.1f}_{ai}", (0.20, 0.06, 0.34), (tx + math.cos(ang) * 0.88, oy + math.sin(ang) * 0.88, bz + 1.85), m["glass"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.0)))
        objs.append(lb.add_cyl(f"c_{tx:.1f}", 0.96, 0.05, 1.90, 22, (tx, oy, bz + 3.58), m["slate_flat"]))
        objs.append(lb.add_cyl(f"f_{tx:.1f}", 0.03, 0.012, 0.50, 8, (tx, oy, bz + 4.76), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_038.glb", TEX_DIR / "port_038_atlas.png", PREVIEW_DIR / "hd5_038.png")


def build_039():
    """Danzig (Gdańsk): Żuraw harbor crane gate between twin red-brick round towers."""
    objs, m = h2._add_village("north"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.05, m["drystone_cool"], 1.60)
    for tx in (ox - 1.04, ox + 1.04):
        objs.append(lb.add_cyl(f"t_{tx:.1f}", 0.72, 0.68, 2.34, 18, (tx, oy, bz + 1.17), m["brick_red"]))
        objs.append(lb.add_cyl(f"c_{tx:.1f}", 0.78, 0.06, 1.08, 18, (tx, oy, bz + 2.86), m["rib_sienna"]))
    objs.append(lb.add_box("cr", (1.28, 1.46, 3.60), (ox, oy - 0.22, bz + 1.80), m["cream_wall"], bevel_w=0.02))
    for sx in (-0.61, 0.61):
        objs.append(lb.add_box(f"crp_{sx:.2f}", (0.10, 0.08, 3.60), (ox + sx, oy - 0.96, bz + 1.80), m["trim"], bevel_w=0.008))
    for hz in (1.24, 2.38, 3.55):
        objs.append(lb.add_box(f"crb_{hz:.2f}", (1.36, 1.54, 0.10), (ox, oy - 0.22, bz + hz), m["trim"], bevel_w=0.01))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.64, 0.08, 0.94), (ox, oy - 0.97, bz + 0.48), m["door"], bevel_w=0.0)))
    for wz in (1.72, 2.68):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"cw_{wz:.2f}", (0.34, 0.06, 0.42), (ox, oy - 0.97, bz + wz), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("crf", 1.44, 1.72, 0.86, (ox, oy - 0.22, bz + 3.60), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_039.glb", TEX_DIR / "port_039_atlas.png", PREVIEW_DIR / "hd5_039.png")


def build_040():
    """Riga: St. Peter's Church red-brick Gothic nave w/ soaring green-copper multi-tier spire."""
    objs, m = h2._add_village("north"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.15, m["drystone_cool"], 1.60)
    objs.append(lb.add_box("nv", (2.42, 1.80, 1.84), (ox - 0.24, oy, bz + 0.92), m["brick_red"], bevel_w=0.022))
    for wx in (-0.88, -0.24, 0.40):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"nw_{wx:.2f}", (0.24, 0.06, 0.56), (ox + wx, oy - 0.92, bz + 1.00), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("rf", 2.60, 1.98, 0.80, (ox - 0.24, oy, bz + 1.84), m["slate_flat"], uv_scale=1.2))
    tx, ty = ox + 1.00, oy
    objs.append(lb.add_box("t1", (1.02, 1.02, 2.92), (tx, ty, bz + 1.46), m["brick_red"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.46, 0.08, 0.82), (tx, ty - 0.53, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("g1", 0.48, 0.42, 0.86, 12, (tx, ty, bz + 3.34), m["dome_patina"]))
    objs.append(lb.add_cyl("g2", 0.34, 0.04, 2.22, 12, (tx, ty, bz + 4.88), m["dome_patina"]))
    objs.append(lb.add_cyl("fn", 0.03, 0.012, 0.52, 8, (tx, ty, bz + 6.22), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_040.glb", TEX_DIR / "port_040_atlas.png", PREVIEW_DIR / "hd5_040.png")


def build_041():
    """Bergen: Bryggen Hanseatic Wharf — row of 4 colorful wooden gable houses w/ matte terracotta roofs."""
    objs, m = h2._add_village("north"); m = _extra_mats(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.85, 2.05, m["drystone_cool"], 1.55)
    for i, col in enumerate([m["wood_ochre"], m["wood_red"], m["wood_sage"], m["white_wall"]]):
        hx = ox - 1.38 + i * 0.92
        objs.append(lb.add_box(f"hb_{i}", (0.86, 1.62, 1.64), (hx, oy, bz + 0.82), col, bevel_w=0.018))
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"hd_{i}", (0.34, 0.08, 0.60), (hx, oy - 0.83, bz + 0.32), m["door"], bevel_w=0.0)))
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"hw_{i}", (0.28, 0.06, 0.40), (hx, oy - 0.83, bz + 1.16), m["glass"], bevel_w=0.0)))
        objs.append(b1.add_hipped_roof(f"hr_{i}", 0.94, 1.76, 0.72, (hx, oy, bz + 1.64), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_041.glb", TEX_DIR / "port_041_atlas.png", PREVIEW_DIR / "hd5_041.png")


def build_042():
    """Caracas: White Baroque colonial cathedral w/ matte terracotta nave & domed belltower."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.65, m["drystone"], 1.60)
    objs.append(lb.add_box("nv", (2.22, 2.30, 1.64), (ox - 0.24, oy, bz + 0.82), m["white_wall"], bevel_w=0.022))
    objs.append(b1.add_hipped_roof("rf", 2.40, 2.48, 0.76, (ox - 0.24, oy, bz + 1.64), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("fac", (2.36, 0.34, 2.12), (ox - 0.24, oy - 1.12, bz + 1.06), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.88), (ox - 0.24, oy - 1.31, bz + 0.46), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("rs", (0.48, 0.08, 0.48), (ox - 0.24, oy - 1.31, bz + 1.54), m["rose"], bevel_w=0.0)))
    objs.append(lb.add_box("bt", (1.02, 1.02, 2.82), (ox + 1.04, oy - 0.54, bz + 1.41), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("bw", (0.34, 0.06, 0.52), (ox + 1.04, oy - 1.06, bz + 2.18), m["glass"], bevel_w=0.0)))
    h2._seat_dome_finial(objs, "bd", ox + 1.04, oy - 0.54, bz + 2.82, 0.48, 0.86, m["rib_sienna"], m["dome_bronze"], segs=22)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_042.glb", TEX_DIR / "port_042_atlas.png", PREVIEW_DIR / "hd5_042.png")


def build_043():
    """Cartagena: Castillo San Felipe de Barajas stepped multi-tier ochre bastion fort."""
    objs, m = h2._add_village("med"); m = _extra_mats(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.70)
    objs.append(lb.add_box("t1", (3.42, 2.62, 1.06), (ox, oy, bz + 0.53), m["stone_ochre"], bevel_w=0.024))
    objs.append(lb.add_box("t2", (2.62, 1.96, 1.00), (ox, oy + 0.24, bz + 1.54), m["stone_ochre"], bevel_w=0.022))
    objs.append(lb.add_box("t3", (1.68, 1.24, 0.86), (ox + 0.24, oy + 0.40, bz + 2.46), m["cream_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.78), (ox - 0.24, oy - 1.33, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("gh", (1.16, 0.84, 0.62), (ox + 0.24, oy + 0.40, bz + 3.18), m["white_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("gw", (0.28, 0.06, 0.34), (ox + 0.24, oy - 0.03, bz + 3.20), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("gr", 1.38, 1.06, 0.52, (ox + 0.24, oy + 0.40, bz + 3.48), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_043.glb", TEX_DIR / "port_043_atlas.png", PREVIEW_DIR / "hd5_043.png")


def build_044():
    """Havana: El Morro Castle coastal fortress + twin garitas + octagonal lighthouse (NO Islamic dome!)."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.65, m["drystone"], 1.70)
    objs.append(lb.add_box("fort", (3.42, 2.42, 1.46), (ox, oy, bz + 0.73), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.78), (ox + 0.34, oy - 1.23, bz + 0.42), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.62, oy - 1.12), (ox + 1.62, oy - 1.12)]:
        objs.append(lb.add_cyl(f"gt_{tx:.1f}", 0.24, 0.22, 0.70, 14, (tx, ty, bz + 1.56), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"gc_{tx:.1f}", tx, ty, bz + 1.90, 0.25, 0.68, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("bar", (1.42, 0.90, 0.66), (ox - 0.52, oy + 0.12, bz + 1.78), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("brf", 1.64, 1.12, 0.54, (ox - 0.52, oy + 0.12, bz + 2.10), m["lisbon_sienna"], uv_scale=1.45))
    lx, ly = ox + 0.94, oy + 0.14
    objs.append(lb.add_cyl("lh", 0.48, 0.38, 2.62, 12, (lx, ly, bz + 2.74), m["cream_wall"]))
    objs.append(lb.add_cyl("lr", 0.46, 0.46, 0.14, 12, (lx, ly, bz + 4.08), m["stone"]))
    objs.append(lb.add_cyl("lg", 0.30, 0.30, 0.46, 12, (lx, ly, bz + 4.38), m["lantern"]))
    h2._seat_dome_finial(objs, "ld", lx, ly, bz + 4.60, 0.34, 0.78, m["dome_patina"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_044.glb", TEX_DIR / "port_044_atlas.png", PREVIEW_DIR / "hd5_044.png")


def build_045():
    """Margarita: Santa Rosa Star Fort square stone bastion w/ 4 round garitas & inner guardhouse."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.52, 1.38), (ox, oy, bz + 0.69), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.78), (ox, oy - 1.28, bz + 0.42), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.58, oy - 1.18), (ox + 1.58, oy - 1.18), (ox - 1.58, oy + 1.18), (ox + 1.58, oy + 1.18)]:
        objs.append(lb.add_cyl(f"gt_{tx:.1f}_{ty:.1f}", 0.26, 0.24, 0.68, 14, (tx, ty, bz + 1.56), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"gc_{tx:.1f}_{ty:.1f}", tx, ty, bz + 1.88, 0.27, 0.70, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("in", (1.68, 1.02, 0.68), (ox, oy + 0.12, bz + 1.72), m["white_wall"], bevel_w=0.018))
    for wx in (-0.42, 0.42):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"iw_{wx:.2f}", (0.26, 0.06, 0.34), (ox + wx, oy - 0.40, bz + 1.76), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("ir", 1.92, 1.24, 0.56, (ox, oy + 0.12, bz + 2.06), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_045.glb", TEX_DIR / "port_045_atlas.png", PREVIEW_DIR / "hd5_045.png")


def build_046():
    """Panama: Old Panama Cathedral Ruin tall ochre belltower + open ruined stone arch wall."""
    objs, m = h2._add_village("med"); m = _extra_mats(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.15, m["drystone"], 1.60)
    objs.append(lb.add_box("bt", (1.26, 1.26, 3.12), (ox - 0.86, oy, bz + 1.56), m["stone_ochre"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.48, 0.08, 0.82), (ox - 0.86, oy - 0.65, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("bw", (0.36, 0.06, 0.56), (ox - 0.86, oy - 0.65, bz + 2.24), m["glass"], bevel_w=0.0)))
    h2._seat_dome_finial(objs, "bd", ox - 0.86, oy, bz + 3.12, 0.54, 0.86, m["rib_sienna"], m["dome_bronze"], segs=22)
    for rx, rh in [(0.16, 2.12), (0.88, 1.70), (1.46, 1.24)]:
        objs.append(lb.add_box(f"rp_{rx:.2f}", (0.42, 0.36, rh), (ox + rx, oy + 0.12, bz + rh * 0.5), m["stone_ochre"], bevel_w=0.018))
    objs.append(lb.add_box("rtop", (1.06, 0.36, 0.30), (ox + 0.48, oy + 0.12, bz + 1.96), m["stone_ochre"], bevel_w=0.016))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_046.glb", TEX_DIR / "port_046_atlas.png", PREVIEW_DIR / "hd5_046.png")


if __name__ == "__main__":
    for fn in (build_035, build_036, build_037, build_038, build_039, build_040, build_041, build_042, build_043, build_044, build_045, build_046):
        print(f"=== HD Batch 5: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 5 (12 ports >=45k tris) baked!")
