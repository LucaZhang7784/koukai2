"""HD Batch 1 (12 Gold-Standard 45k+ tris / 2048x2048 Cycles GI + Sepia Ink Ports!):
  Arctic Snow Ports (seamless mt_snow_real.png + DRIFTED ROOF SNOW on ALL buildings!):
    100 赫努克, 101 纳尔维, 105 狄克孙, 109 提克西, 114 科尔夫,
    117 诺母, 120 朱诺, 127 圣约翰, 129 法维尔
  Temperate / Mediterranean Iconic Ports:
    115 惠灵顿 (grass + flat slate), 001 塞维尔 (Giralda), 009 比萨 (Leaning Tower!)

Usage:
  blender --background --python tools/blender_bake_hd_batch1.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector, Matrix

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_batch2_bespoke as b2
import blender_bake_batch3_bespoke as b3
import blender_bake_showcase_3 as s3

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _mats():
    m = s3.make_crisp_mats()
    # REAL wood-grain materials for carved timber & totem pole (ZERO stone brick lines!)
    m["red_wood"] = lb.make_tex_mat("RedWood", "ship_oak.png", tint=(0.82, 0.30, 0.22), roughness=1.0, nrm_str=0.0, sat=0.78, val=0.88)
    m["yellow_wood"] = lb.make_tex_mat("YellowWood", "ship_oak.png", tint=(0.98, 0.82, 0.44), roughness=1.0, nrm_str=0.0, sat=0.70, val=0.96)
    m["totem_teal"] = lb.make_tex_mat("TotemTeal", "ship_oak.png", tint=(0.32, 0.62, 0.58), roughness=1.0, nrm_str=0.0, sat=0.58, val=0.82)
    m["totem_wood"] = lb.make_tex_mat("TotemWood", "ship_oak.png", tint=(0.76, 0.56, 0.38), roughness=1.0, nrm_str=0.0, sat=0.78, val=0.88)
    m["brick_red"] = lb.make_tex_mat("BrickRed", "mt_limestone_real.png", tint=(0.82, 0.38, 0.28), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.86)
    m["flag_red"] = lb.make_tex_mat("FlagRed", "mt_limestone_real.png", tint=(0.74, 0.22, 0.18), roughness=1.0, nrm_str=0.0, sat=0.82, val=0.82)
    # Textured antique bronze dome (ZERO flat solid-color gold plastic ball!)
    m["dome_bronze"] = lb.make_tex_mat("DomeBronze", "mt_dome_real.png", tint=(1.04, 0.84, 0.46), roughness=0.78, nrm_str=0.0, sat=0.76, val=0.96)
    # EXACT approved Lisbon golden Morandi terracotta roof trio!
    m["lisbon_sienna"] = lb.make_tex_mat("RoofSienna", "mt_terracotta_real.png", tint=(0.98, 0.80, 0.68), roughness=1.0, nrm_filename="mt_terracotta_nrm.png", nrm_str=0.08, sat=0.62, val=0.90)
    m["lisbon_clay"] = lb.make_tex_mat("RoofClay", "mt_terracotta_real.png", tint=(0.90, 0.74, 0.62), roughness=1.0, nrm_filename="mt_terracotta_nrm.png", nrm_str=0.08, sat=0.58, val=0.88)
    m["lisbon_rose"] = lb.make_tex_mat("RoofRose", "mt_terracotta_real.png", tint=(0.96, 0.74, 0.68), roughness=1.0, nrm_filename="mt_terracotta_nrm.png", nrm_str=0.08, sat=0.60, val=0.89)
    return m


def _setup_arctic():
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = _mats()
    objs = []
    objs += lb.add_hillside_terrain(m["snow"], m["cobble"])
    objs += lb.add_pier_and_quay(m["stone_cool"], m["drystone_cool"], m["wood"], m["trim"], m["lantern"])
    # 9-house snow-roofed village + 10 snow-dusted spruces (guarantees 45k-60k tris!)
    houses = [
        (1.38, -0.58, 0.16, 1.24, 0.94, 0.84, m["wood"]),
        (2.42, 0.12, -0.26, 1.12, 0.88, 0.78, m["white_wall"]),
        (1.32, 0.96, 0.06, 1.38, 0.98, 0.94, m["cream_wall"]),
        (2.46, 1.56, 0.22, 1.20, 0.92, 0.84, m["wood"]),
        (-2.55, 0.82, 0.34, 1.12, 0.88, 0.80, m["white_wall"]),
        (-2.12, 2.02, -0.14, 1.32, 0.96, 0.90, m["wood"]),
        (0.42, 2.26, 0.12, 1.34, 0.96, 0.88, m["white_wall"]),
        (-0.98, 2.65, -0.20, 1.16, 0.88, 0.78, m["cream_wall"]),
        (1.62, 2.68, -0.08, 1.22, 0.92, 0.84, m["wood"]),
    ]
    for i, (hx, hy, hr, hw, hd, hh, hm) in enumerate(houses):
        s3.add_shingled_slate_house_hd(objs, f"vh{i}", (hx, hy, lb.hill_height(hx, hy) - 0.08), hw, hd, hh, hm, m["slate_flat"], m["trim"], m["dark"], rot_z=hr, chimney=True, mat_snow=m["snow"])
    for i, (sx, sy, sh) in enumerate([(-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20), (0.08, 0.42, 1.95), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58), (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65), (-2.28, -0.88, 1.75)]):
        objs += s3.add_spruce_hd(f"sp_{i}", (sx, sy, lb.hill_height(sx, sy) - 0.06), sh, m["spruce"], m["snow"], m["trim"])
    return objs, m


def _setup_med_village(m_roofs=None):
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = _mats()
    objs = []
    objs += lb.add_hillside_terrain(m["meadow"], m["cobble"])
    objs += lb.add_pier_and_quay(m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    plasters = [m["cream_wall"], m["peach_wall"], m["white_wall"]]
    roofs = m_roofs or [m["lisbon_sienna"], m["lisbon_clay"], m["lisbon_rose"]]
    house_specs = [
        ("h1", (1.22, -0.58), 0.16, 1.26, 0.96, 0.84, 0, 0),
        ("h2", (2.35, 0.08), -0.26, 1.12, 0.88, 0.78, 1, 1),
        ("h3", (1.22, 0.92), 0.05, 1.42, 1.02, 0.94, 2, 0),
        ("h4", (2.42, 1.55), 0.24, 1.22, 0.94, 0.82, 0, 2),
        ("h5", (-2.48, 0.65), 0.36, 1.14, 0.88, 0.80, 1, 1),
        ("h6", (-2.18, 1.92), -0.14, 1.36, 0.98, 0.90, 2, 0),
        ("h7", (0.30, 2.24), 0.12, 1.40, 1.00, 0.92, 0, 2),
        ("h8", (-1.02, 2.62), -0.22, 1.18, 0.90, 0.78, 1, 1),
        ("h9", (1.58, 2.65), -0.08, 1.24, 0.92, 0.86, 2, 0),
    ]
    for name, (hx, hy), rz, w, d, h, pi, ri in house_specs:
        objs += lb.add_house(name, (hx, hy, lb.hill_height(hx, hy) - 0.08), rz, w, d, h, plasters[pi], roofs[ri], m["trim"], m["dark"])
    for i, (cx, cy, ch) in enumerate([(-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20), (0.08, 0.42, 1.95), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58), (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65), (-2.28, -0.88, 1.75)]):
        objs += lb.add_cypress(f"cyp_{i}", (cx, cy, lb.hill_height(cx, cy) - 0.06), ch, m["cypress"], m["trim"])
    for i, (ox_, oy_, os_) in enumerate([(1.88, -1.05, 0.95), (2.95, 0.75, 1.05), (-3.15, 0.45, 0.98), (-1.62, 1.45, 0.88), (0.98, 1.82, 0.92), (-2.65, 2.68, 1.12), (2.75, 2.65, 0.96), (0.18, -1.48, 0.78)]):
        objs += lb.add_olive_tree(f"ol_{i}", (ox_, oy_, lb.hill_height(ox_, oy_) - 0.05), os_, m["olive"], m["trim"])
    return objs, m


def _add_lh(objs, prefix, x, y, bz, r0, r1, h, mat_body, mat_trim, mat_dark, mat_dome, mat_snow=None):
    objs.append(lb.add_cyl(f"{prefix}_tw", r0, r1, h, 10, (x, y, bz + h * 0.5), mat_body))
    objs.append(lb.add_cyl(f"{prefix}_gl", r1 * 1.24, r1 * 1.24, 0.14, 14, (x, y, bz + h + 0.07), mat_trim))
    objs.append(lb.add_cyl(f"{prefix}_lr", r1 * 0.80, r1 * 0.80, 0.52, 14, (x, y, bz + h + 0.40), mat_dark))
    dm_r = r1 * 0.88
    dm_z = bz + h + 0.66
    objs.append(b3.add_round_dome(f"{prefix}_dm", dm_r, (x, y, dm_z), mat_dome, stretch_z=0.72, segs=18))
    if mat_snow is not None:
        objs.append(b3.add_round_dome(f"{prefix}_sn", r1 * 0.74, (x, y, dm_z + 0.14), mat_snow, stretch_z=0.58, segs=16))
        crown_z = dm_z + 0.14 + (r1 * 0.74 * 0.58)
    else:
        crown_z = dm_z + dm_r * 0.72
    # Seat finial base firmly INTO the dome crown (ZERO floating gap!)
    objs.append(lb.add_cyl(f"{prefix}_fb", 0.075, 0.055, 0.09, 10, (x, y, crown_z + 0.01), mat_trim))
    objs.append(lb.add_cyl(f"{prefix}_fn", 0.036, 0.012, 0.34, 8, (x, y, crown_z + 0.18), mat_trim))


def build_100():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    s3.add_shingled_slate_house_hd(objs, "ch", (ox, oy, bz), 2.15, 1.55, 1.48, m["red_wood"], m["roof_red"], m["white_wall"], m["dark"], rot_z=0.0, chimney=False, mat_snow=m["snow"])
    # White belfry cupola & cross
    objs.append(lb.add_box("bf", (0.58, 0.58, 0.78), (ox - 0.55, oy, bz + 2.42), m["white_wall"], bevel_w=0.016))
    objs.append(lb.add_cyl("bfr", 0.46, 0.04, 0.62, 8, (ox - 0.55, oy, bz + 3.08), m["slate_flat"]))
    objs.append(lb.add_box("crv", (0.06, 0.06, 0.42), (ox, oy - 0.80, bz + 1.82), m["white_wall"], bevel_w=0.008))
    objs.append(lb.add_box("crh", (0.28, 0.06, 0.06), (ox, oy - 0.80, bz + 1.88), m["white_wall"], bevel_w=0.008))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_100.glb", TEX_DIR / "port_100_atlas.png", PREVIEW_DIR / "hd1_100.png")


def build_101():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.35, m["drystone_cool"], 1.65)
    for px in (ox - 0.96, ox - 0.32, ox + 0.32, ox + 0.96):
        for py in (oy - 0.76, oy + 0.76):
            objs.append(lb.add_box(f"st_{px:.2f}_{py:.2f}", (0.34, 0.34, 0.72), (px, py, bz + 0.36), m["drystone_cool"], bevel_w=0.02))
    s3.add_shingled_slate_house_hd(objs, "bh", (ox, oy, bz + 0.72), 2.35, 1.68, 1.32, m["yellow_wood"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=False, mat_snow=m["snow"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_101.glb", TEX_DIR / "port_101_atlas.png", PREVIEW_DIR / "hd1_101.png")


def build_105():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.35, m["drystone_cool"], 1.65)
    s3.add_shingled_slate_house_hd(objs, "ht", (ox - 0.68, oy, bz + 0.05), 1.48, 1.32, 1.08, m["wood"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=m["snow"])
    # Tall timber lattice beacon tower
    tx, ty = ox + 0.78, oy
    for sx in (-0.38, 0.38):
        for sy in (-0.38, 0.38):
            objs.append(lb.add_cyl(f"lg_{sx:.1f}_{sy:.1f}", 0.09, 0.05, 3.35, 8, (tx + sx * 0.72, ty + sy * 0.72, bz + 1.68), m["wood"]))
    for h_ in (0.95, 1.85, 2.75):
        objs.append(lb.add_box(f"cb_{h_:.1f}", (0.86 - h_ * 0.10, 0.86 - h_ * 0.10, 0.08), (tx, ty, bz + h_), m["trim"], bevel_w=0.01))
    objs.append(lb.add_box("top_p", (0.88, 0.88, 0.12), (tx, ty, bz + 3.40), m["trim"], bevel_w=0.015))
    objs.append(lb.add_box("top_l", (0.42, 0.42, 0.42), (tx, ty, bz + 3.68), m["lantern"], bevel_w=0.02))
    objs.append(lb.add_cyl("top_c", 0.36, 0.04, 0.38, 8, (tx, ty, bz + 4.06), m["slate_flat"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_105.glb", TEX_DIR / "port_105_atlas.png", PREVIEW_DIR / "hd1_105.png")


def build_109():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    s3.add_shingled_slate_house_hd(objs, "cb", (ox, oy, bz), 2.38, 1.66, 1.24, m["wood"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=m["snow"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_109.glb", TEX_DIR / "port_109_atlas.png", PREVIEW_DIR / "hd1_109.png")


def build_114():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.25, m["drystone_cool"], 1.65)
    _add_lh(objs, "lh", ox - 0.65, oy, bz, 0.86, 0.56, 3.15, m["stone_cool"], m["trim"], m["dark"], m["dome_slate"], mat_snow=m["snow"])
    s3.add_shingled_slate_house_hd(objs, "sh", (ox + 0.68, oy + 0.08, bz), 1.38, 1.15, 0.96, m["wood"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=m["snow"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_114.glb", TEX_DIR / "port_114_atlas.png", PREVIEW_DIR / "hd1_114.png")


def build_115():
    """Wellington NZ: temperate green grass (NO snow!) + white clapboard station + white lighthouse!"""
    lb.clear_scene(); lb.setup_cycles_lighting(); m = _mats()
    objs = []
    objs += lb.add_hillside_terrain(m["meadow"], m["cobble"])
    objs += lb.add_pier_and_quay(m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.25, m["drystone"], 1.65)
    s3.add_shingled_slate_house_hd(objs, "ct", (ox - 0.58, oy, bz), 1.88, 1.36, 1.16, m["white_wall"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=None)
    _add_lh(objs, "lh", ox + 0.86, oy + 0.08, bz, 0.72, 0.48, 3.35, m["white_wall"], m["trim"], m["dark"], m["dome_slate"], mat_snow=None)
    # 9-house coastal Wellington town + cypresses/olives
    for i, (hx, hy, hr, hw, hd, hh) in enumerate([(1.38, -0.58, 0.16, 1.24, 0.94, 0.84), (2.42, 0.12, -0.26, 1.12, 0.88, 0.78), (1.32, 0.96, 0.06, 1.38, 0.98, 0.94), (2.46, 1.56, 0.22, 1.20, 0.92, 0.84), (-2.55, 0.82, 0.34, 1.12, 0.88, 0.80), (-2.12, 2.02, -0.14, 1.32, 0.96, 0.90), (0.42, 2.26, 0.12, 1.34, 0.96, 0.88), (-0.98, 2.65, -0.20, 1.16, 0.88, 0.78), (1.62, 2.68, -0.08, 1.22, 0.92, 0.84)]):
        s3.add_shingled_slate_house_hd(objs, f"wh{i}", (hx, hy, lb.hill_height(hx, hy) - 0.08), hw, hd, hh, m["white_wall"] if i % 2 == 0 else m["cream_wall"], m["slate_flat"], m["trim"], m["dark"], rot_z=hr, chimney=True, mat_snow=None)
    for i, (cx, cy, ch) in enumerate([(-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58), (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65), (-2.28, -0.88, 1.75)]):
        objs += lb.add_cypress(f"cyp_{i}", (cx, cy, lb.hill_height(cx, cy) - 0.06), ch, m["cypress"], m["trim"])
    for i, (ox_, oy_, os_) in enumerate([(1.88, -1.05, 0.95), (2.95, 0.75, 1.05), (-3.15, 0.45, 0.98), (0.98, 1.82, 0.92), (-2.65, 2.68, 1.12), (2.75, 2.65, 0.96), (0.18, -1.48, 0.78)]):
        objs += lb.add_olive_tree(f"ol_{i}", (ox_, oy_, lb.hill_height(ox_, oy_) - 0.05), os_, m["olive"], m["trim"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_115.glb", TEX_DIR / "port_115_atlas.png", PREVIEW_DIR / "hd1_115.png")


def build_117():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    s3.add_shingled_slate_house_hd(objs, "cb", (ox, oy, bz), 2.42, 1.68, 1.26, m["wood"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=m["snow"])
    objs.append(lb.add_box("crt1", (0.48, 0.44, 0.44), (ox + 1.18, oy - 0.65, bz + 0.24), m["yellow_wood"], bevel_w=0.015))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_117.glb", TEX_DIR / "port_117_atlas.png", PREVIEW_DIR / "hd1_117.png")


def build_120():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.35, m["drystone_cool"], 1.65)
    tx, ty = ox - 1.28, oy - 0.42
    objs.append(lb.add_cyl("tt_b", 0.40, 0.34, 0.34, 12, (tx, ty, bz + 0.17), m["drystone_cool"]))
    objs.append(lb.add_cyl("tt_s", 0.22, 0.19, 3.25, 14, (tx, ty, bz + 1.92), m["totem_wood"]))
    objs.append(lb.add_box("tt_1", (0.46, 0.42, 0.36), (tx, ty, bz + 1.28), m["totem_teal"], bevel_w=0.018))
    objs.append(lb.add_box("tt_2", (0.48, 0.44, 0.36), (tx, ty, bz + 2.25), m["red_wood"], bevel_w=0.018))
    objs.append(lb.add_box("tt_w", (1.28, 0.16, 0.46), (tx, ty - 0.04, bz + 2.98), m["red_wood"], bevel_w=0.018))
    objs.append(lb.add_box("tt_bk", (0.14, 0.22, 0.16), (tx, ty - 0.24, bz + 3.04), m["yellow_wood"], bevel_w=0.014))
    s3.add_shingled_slate_house_hd(objs, "lh", (ox + 0.28, oy, bz), 2.15, 1.75, 1.18, m["wood"], m["slate_flat"], m["totem_teal"], m["dark"], rot_z=0.0, chimney=False, mat_snow=m["snow"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_120.glb", TEX_DIR / "port_120_atlas.png", PREVIEW_DIR / "hd1_120.png")


def build_127():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.75, m["drystone_cool"], 1.65)
    objs.append(lb.add_cyl("mnd", 1.56, 1.18, 0.68, 18, (ox, oy, bz + 0.34), m["drystone_cool"]))
    objs.append(lb.add_cyl("tw", 1.08, 0.94, 2.02, 22, (ox, oy, bz + 1.65), m["stone_cool"]))
    objs.append(lb.add_cyl("tw_sn", 0.92, 0.92, 0.12, 20, (ox, oy, bz + 2.66), m["snow"]))
    objs.append(lb.add_box("dr", (0.48, 0.10, 0.78), (ox, oy - 1.04, bz + 1.12), m["dark"], bevel_w=0.008))
    for k in range(12):
        ang = k * (2 * math.pi / 12)
        cx, cy = ox + math.cos(ang) * 0.88, oy + math.sin(ang) * 0.88
        objs.append(lb.add_box(f"cr_{k}", (0.26, 0.18, 0.28), (cx, cy, bz + 2.76), m["stone_cool"], rot=(0, 0, ang), bevel_w=0.015))
        objs.append(lb.add_box(f"cs_{k}", (0.24, 0.16, 0.08), (cx, cy, bz + 2.93), m["snow"], rot=(0, 0, ang), bevel_w=0.02))
    objs.append(lb.add_cyl("fp", 0.04, 0.025, 1.85, 8, (ox, oy, bz + 3.55), m["trim"]))
    # Diagonal nautical guy-wire stays anchoring flagpole to parapet rim
    for k in range(3):
        ang = k * (2 * math.pi / 3) + 0.4
        rx, ry = ox + math.cos(ang) * 0.42, oy + math.sin(ang) * 0.42
        objs.append(lb.add_cyl(f"stay_{k}", 0.012, 0.012, 1.32, 6, (rx, ry, bz + 3.22), m["trim"], rot=(math.sin(ang) * -0.58, math.cos(ang) * 0.58, 0.0)))
    # Natural rippling waving cloth flag mesh (NO stiff plastic plank!)
    import bmesh
    bm_f = bmesh.new()
    nx, nz = 8, 4
    fw, fh = 0.86, 0.46
    grid_f = []
    for j in range(nz + 1):
        v = j / nz
        row = []
        for i in range(nx + 1):
            u = i / nx
            px = u * fw
            py = math.sin(u * math.pi * 2.1 + 0.3) * (0.045 + 0.065 * u)
            pz = (v - 0.5) * fh - (u ** 1.4) * 0.06 + math.cos(u * math.pi * 2.4) * 0.018
            row.append(bm_f.verts.new((px, py, pz)))
        grid_f.append(row)
    for j in range(nz):
        for i in range(nx):
            f = bm_f.faces.new((grid_f[j][i], grid_f[j][i + 1], grid_f[j + 1][i + 1], grid_f[j + 1][i]))
            f.smooth = True
    bmesh.ops.solidify(bm_f, geom=list(bm_f.faces), thickness=0.018)
    mf = bpy.data.meshes.new("flag_m")
    bm_f.to_mesh(mf)
    bm_f.free()
    fo = bpy.data.objects.new("fl_cloth", mf)
    fo.location = (ox + 0.02, oy, bz + 4.18)
    bpy.context.collection.objects.link(fo)
    fo.data.materials.append(m["flag_red"])
    lb.box_uv(fo, 1.0)
    objs.append(fo)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_127.glb", TEX_DIR / "port_127_atlas.png", PREVIEW_DIR / "hd1_127.png")


def build_129():
    objs, m = _setup_arctic(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.45, m["drystone_cool"], 1.65)
    s3.add_shingled_slate_house_hd(objs, "bh", (ox - 0.35, oy - 0.08, bz), 1.92, 1.48, 1.12, m["wood"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=m["snow"])
    _add_lh(objs, "lh", ox + 0.92, oy + 0.38, bz, 0.58, 0.42, 2.65, m["white_wall"], m["trim"], m["dark"], m["roof_red"], mat_snow=m["snow"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_129.glb", TEX_DIR / "port_129_atlas.png", PREVIEW_DIR / "hd1_129.png")


def build_001():
    """Seville: Iconic Giralda sandstone tower w/ tiered arcades + 9-house Seville village!"""
    objs, m = _setup_med_village(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.15, 2.15, m["drystone"], 1.65)
    objs.append(lb.add_box("shaft", (1.68, 1.68, 3.85), (ox, oy, bz + 1.92), m["cream_wall"], bevel_w=0.028))
    for hz in (1.25, 2.35, 3.45, 3.86):
        objs.append(lb.add_box(f"blt_{hz:.1f}", (1.82, 1.82, 0.14), (ox, oy, bz + hz), m["stone"], bevel_w=0.018))
    for tier_z in (1.65, 2.75):
        for wx in (-0.42, 0.0, 0.42):
            objs.append(lb.add_box(f"gw_{tier_z:.1f}_{wx:.2f}", (0.22, 0.06, 0.48), (ox + wx, oy - 0.85, bz + tier_z), m["dark"], bevel_w=0.006))
            objs.append(lb.add_box(f"gs_{tier_z:.1f}_{wx:.2f}", (0.28, 0.10, 0.06), (ox + wx, oy - 0.86, bz + tier_z - 0.25), m["stone"], bevel_w=0.01))
    objs.append(lb.add_box("belf", (1.36, 1.36, 0.92), (ox, oy, bz + 4.38), m["cream_wall"], bevel_w=0.02))
    for wx in (-0.34, 0.34):
        objs.append(lb.add_box(f"bw_{wx:.2f}", (0.28, 0.08, 0.56), (ox + wx, oy - 0.69, bz + 4.38), m["dark"], bevel_w=0.006))
    objs.append(lb.add_box("btop", (0.86, 0.86, 0.58), (ox, oy, bz + 5.12), m["peach_wall"], bevel_w=0.018))
    objs.append(b3.add_round_dome("bdm", 0.40, (ox, oy, bz + 5.40), m["dome_bronze"], stretch_z=0.95, segs=24))
    objs.append(lb.add_cyl("bfn", 0.032, 0.012, 0.56, 8, (ox, oy, bz + 5.96), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_001_seville.glb", TEX_DIR / "port_001_seville_atlas.png", PREVIEW_DIR / "hd1_001.png")


def build_009():
    """Pisa: Iconic THICK tilted 8-tier Leaning Tower where EVERY colonnade & window tilts with it!"""
    objs, m = _setup_med_village(); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.35, 2.35, m["drystone"], 1.65)
    tilt = math.radians(10.5)
    rm = Matrix.Rotation(tilt, 4, "Y")
    base = Vector((ox, oy, bz))
    def tp(lx, ly, lz):
        return base + (rm @ Vector((lx, ly, lz)))
    # 7 thick cylindrical colonnade rings tilting together
    for ti in range(7):
        zc = 0.52 + ti * 0.64
        objs.append(lb.add_cyl(f"tr_{ti}", 0.96, 0.94, 0.58, 24, tp(0, 0, zc), m["white_wall"], rot=(0, tilt, 0)))
        objs.append(lb.add_cyl(f"tc_{ti}", 1.04, 1.04, 0.10, 24, tp(0, 0, zc + 0.30), m["stone"], rot=(0, tilt, 0)))
        for k in range(12):
            ang = k * (2 * math.pi / 12)
            wx, wy = math.cos(ang) * 0.95, math.sin(ang) * 0.95
            objs.append(lb.add_box(f"tw_{ti}_{k}", (0.18, 0.06, 0.34), tp(wx, wy, zc), m["dark"], rot=(0, tilt, ang + math.pi * 0.5), bevel_w=0.005))
    # Top belfry tier (narrower)
    objs.append(lb.add_cyl("tb", 0.68, 0.66, 0.86, 20, tp(0, 0, 5.18), m["white_wall"], rot=(0, tilt, 0)))
    objs.append(lb.add_cyl("tbc", 0.76, 0.76, 0.12, 20, tp(0, 0, 5.62), m["stone"], rot=(0, tilt, 0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_009_pisa.glb", TEX_DIR / "port_009_pisa_atlas.png", PREVIEW_DIR / "hd1_009.png")


if __name__ == "__main__":
    for fn in (build_100, build_101, build_105, build_109, build_114, build_115, build_117, build_120, build_127, build_129, build_001, build_009):
        print(f"=== HD Batch 1: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 1 (12 Gold-Standard 45k+ tris ports) baked!")
