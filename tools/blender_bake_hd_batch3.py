"""HD Batch 3 (12 Mediterranean / North European Gold-Standard 2K GI + Soft Sepia Ink Ports!):
  003 巴塞隆纳, 004 阿尔及耳, 005 突尼斯, 006 瓦伦西亚, 007 马赛, 011 锡腊库扎,
  014 拉古扎, 017 萨罗尼加, 019 雅法, 020 贝鲁特, 030 布里斯托尔, 031 都柏林.

Usage:
  blender --background --python tools/blender_bake_hd_batch3.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_regional_ports as rp
import blender_bake_batch2_bespoke as b2
import blender_bake_batch3_bespoke as b3
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def build_003():
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("nv", (2.68, 2.15, 2.25), (ox, oy, bz + 1.12), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.64, 0.08, 1.02), (ox, oy - 1.09, bz + 0.54), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("rs", (0.66, 0.08, 0.66), (ox, oy - 1.09, bz + 1.62), m["rose"], bevel_w=0.0)))
    for tx in (ox - 1.08, ox + 1.08):
        objs.append(lb.add_box(f"bt_{tx:.1f}", (0.76, 0.76, 3.15), (tx, oy - 0.68, bz + 1.58), m["cream_wall"], bevel_w=0.02))
        objs.append(lb.add_cyl(f"sp_{tx:.1f}", 0.36, 0.03, 2.25, 8, (tx, oy - 0.68, bz + 4.25), m["stone"]))
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"bw_{tx:.1f}", (0.24, 0.06, 0.46), (tx, oy - 1.08, bz + 2.48), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_003.glb", TEX_DIR / "port_003_atlas.png", PREVIEW_DIR / "hd3_003.png")


def build_004():
    objs, m = h2._add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("hl", (2.88, 2.08, 1.88), (ox, oy, bz + 0.94), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 0.92), (ox, oy - 1.06, bz + 0.48), m["door"], bevel_w=0.0)))
    for wx in (-0.82, 0.82):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"w_{wx:.1f}", (0.26, 0.06, 0.46), (ox + wx, oy - 1.06, bz + 1.08), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("dm_b", 0.78, 0.76, 0.48, 22, (ox, oy + 0.08, bz + 2.12), m["cream_wall"]))
    objs.append(rp.add_dome("dm", 0.80, (ox, oy + 0.08, bz + 2.34), m["dome_patina"], stretch_z=0.78, segs=26))
    for tx in (ox - 1.38, ox + 1.38):
        objs.append(lb.add_box(f"mb_{tx:.1f}", (0.52, 0.52, 2.45), (tx, oy - 0.72, bz + 1.22), m["cream_wall"], bevel_w=0.02))
        objs.append(lb.add_cyl(f"ms_{tx:.1f}", 0.22, 0.18, 1.35, 16, (tx, oy - 0.72, bz + 3.12), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"md_{tx:.1f}", tx, oy - 0.72, bz + 3.78, 0.22, 0.95, m["dome_patina"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_004.glb", TEX_DIR / "port_004_atlas.png", PREVIEW_DIR / "hd3_004.png")


def build_005():
    objs, m = h2._add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.65)
    objs.append(lb.add_box("ct", (3.25, 2.45, 1.18), (ox, oy, bz + 0.59), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.84), (ox - 0.22, oy - 1.24, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("mn", (0.86, 0.86, 3.85), (ox + 1.08, oy + 0.58, bz + 1.92), m["cream_wall"], bevel_w=0.022))
    objs.append(lb.add_box("mt", (0.62, 0.62, 0.72), (ox + 1.08, oy + 0.58, bz + 4.18), m["cream_wall"], bevel_w=0.018))
    h2._seat_dome_finial(objs, "md", ox + 1.08, oy + 0.58, bz + 4.54, 0.28, 0.92, m["dome_patina"], m["dome_bronze"], segs=18)
    objs.append(rp.add_dome("cd", 0.56, (ox - 0.62, oy + 0.42, bz + 1.22), m["cream_wall"], stretch_z=0.76, segs=22))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_005.glb", TEX_DIR / "port_005_atlas.png", PREVIEW_DIR / "hd3_005.png")


def build_006():
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.35, 2.35, m["drystone"], 1.65)
    objs.append(lb.add_cyl("tw", 1.02, 0.96, 4.15, 8, (ox, oy, bz + 2.08), m["cream_wall"]))
    for hz in (1.45, 2.85, 4.16):
        objs.append(lb.add_cyl(f"bl_{hz:.1f}", 1.10, 1.10, 0.14, 8, (ox, oy, bz + hz), m["stone"]))
    for k in range(8):
        ang = k * (2 * math.pi / 8)
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"bw_{k}", (0.28, 0.08, 0.54), (ox + math.cos(ang) * 0.94, oy + math.sin(ang) * 0.94, bz + 3.48), m["glass"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.0)))
    objs.append(lb.add_box("crv", (0.07, 0.07, 0.58), (ox, oy, bz + 4.52), m["dome_bronze"], bevel_w=0.008))
    objs.append(lb.add_box("crh", (0.34, 0.07, 0.07), (ox, oy, bz + 4.58), m["dome_bronze"], bevel_w=0.008))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_006.glb", TEX_DIR / "port_006_atlas.png", PREVIEW_DIR / "hd3_006.png")


def build_007():
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fw", (3.25, 2.35, 1.24), (ox, oy, bz + 0.62), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.84), (ox, oy - 1.19, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("kp", 0.88, 0.84, 2.25, 22, (ox, oy + 0.18, bz + 2.02), m["cream_wall"]))
    for k in range(10):
        ang = k * (2 * math.pi / 10)
        objs.append(lb.add_box(f"cm_{k}", (0.20, 0.14, 0.24), (ox + math.cos(ang) * 0.78, oy + 0.18 + math.sin(ang) * 0.78, bz + 3.24), m["stone"], rot=(0, 0, ang), bevel_w=0.012))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("kw", (0.24, 0.06, 0.38), (ox, oy - 0.68, bz + 2.35), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_007.glb", TEX_DIR / "port_007_atlas.png", PREVIEW_DIR / "hd3_007.png")


def build_011():
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fw", (3.25, 2.35, 1.48), (ox, oy, bz + 0.74), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.86), (ox, oy - 1.19, bz + 0.45), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.52, oy - 1.10), (ox + 1.52, oy - 1.10), (ox - 1.52, oy + 1.10), (ox + 1.52, oy + 1.10)]:
        objs.append(lb.add_cyl(f"gt_{tx:.1f}_{ty:.1f}", 0.34, 0.32, 0.82, 14, (tx, ty, bz + 1.72), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"gd_{tx:.1f}_{ty:.1f}", tx, ty, bz + 2.13, 0.34, 0.76, m["stone"], m["dome_bronze"], segs=16)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_011.glb", TEX_DIR / "port_011_atlas.png", PREVIEW_DIR / "hd3_011.png")


def build_014():
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.75)
    objs.append(lb.add_cyl("bst", 1.38, 1.28, 2.02, 22, (ox - 0.35, oy, bz + 1.01), m["cream_wall"]))
    objs.append(lb.add_box("hall", (2.15, 1.38, 1.35), (ox + 0.52, oy + 0.25, bz + 1.88), m["cream_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("hw", (0.28, 0.06, 0.42), (ox + 0.48, oy - 0.46, bz + 2.02), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("gr1", 0.28, 0.26, 0.72, 12, (ox - 1.52, oy - 0.48, bz + 2.18), m["stone"]))
    h2._seat_dome_finial(objs, "gc1", ox - 1.52, oy - 0.48, bz + 2.54, 0.28, 0.78, m["stone"], m["dome_bronze"], segs=14)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_014.glb", TEX_DIR / "port_014_atlas.png", PREVIEW_DIR / "hd3_014.png")


def build_017():
    objs, m = h2._add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.95, m["drystone"], 1.65)
    objs.append(lb.add_cyl("tw", 1.28, 1.22, 2.65, 26, (ox, oy, bz + 1.32), m["cream_wall"]))
    for k in range(12):
        ang = k * (2 * math.pi / 12)
        objs.append(lb.add_box(f"cm_{k}", (0.26, 0.16, 0.26), (ox + math.cos(ang) * 1.14, oy + math.sin(ang) * 1.14, bz + 2.74), m["stone"], rot=(0, 0, ang), bevel_w=0.014))
    for k in range(6):
        ang = k * (2 * math.pi / 6) - math.pi * 0.5
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"w_{k}", (0.22, 0.06, 0.36), (ox + math.cos(ang) * 1.25, oy + math.sin(ang) * 1.25, bz + 1.48), m["glass"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.0)))
    objs.append(lb.add_box("cap", (0.86, 0.86, 0.68), (ox, oy, bz + 2.98), m["cream_wall"], bevel_w=0.018))
    objs.append(lb.add_cyl("cr", 0.68, 0.06, 0.48, 4, (ox, oy, bz + 3.55), m["lisbon_sienna"], rot=(0, 0, math.pi * 0.25)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_017.glb", TEX_DIR / "port_017_atlas.png", PREVIEW_DIR / "hd3_017.png")


def build_019():
    objs, m = h2._add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.15, 2.15, m["drystone"], 1.65)
    objs.append(lb.add_box("t1", (1.28, 1.28, 1.68), (ox, oy, bz + 0.84), m["cream_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.48, 0.08, 0.86), (ox, oy - 0.66, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("t2", (1.16, 1.16, 1.48), (ox, oy, bz + 2.42), m["cream_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("w2", (0.28, 0.06, 0.52), (ox, oy - 0.60, bz + 2.42), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_box("t3", (1.06, 1.06, 1.02), (ox, oy, bz + 3.66), m["cream_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("clk", (0.58, 0.08, 0.58), (ox, oy - 0.55, bz + 3.68), m["clock"], bevel_w=0.0)))
    h2._seat_dome_finial(objs, "cp", ox, oy, bz + 4.18, 0.50, 0.88, m["dome_patina"], m["dome_bronze"], segs=22)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_019.glb", TEX_DIR / "port_019_atlas.png", PREVIEW_DIR / "hd3_019.png")


def build_020():
    objs, m = h2._add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("hl", (2.88, 2.12, 1.56), (ox, oy, bz + 0.78), m["cream_wall"], bevel_w=0.022))
    for i in range(4):
        ax = ox - 0.92 + i * 0.61
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"ar_{i}", (0.30, 0.08, 0.66), (ax, oy - 1.08, bz + 0.36), m["door"] if i == 1 else m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("dr_m", 0.88, 0.86, 0.48, 24, (ox, oy + 0.08, bz + 1.80), m["cream_wall"]))
    objs.append(rp.add_dome("dm", 0.90, (ox, oy + 0.08, bz + 2.02), m["dome_patina"], stretch_z=0.78, segs=26))
    objs.append(lb.add_cyl("mn", 0.18, 0.13, 3.65, 16, (ox + 1.28, oy + 0.68, bz + 2.52), m["cream_wall"]))
    objs.append(lb.add_cyl("mc", 0.15, 0.02, 0.96, 16, (ox + 1.28, oy + 0.68, bz + 4.82), m["dome_slate"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_020.glb", TEX_DIR / "port_020_atlas.png", PREVIEW_DIR / "hd3_020.png")


def build_030():
    objs, m = h2._add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.35, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("nv", (2.15, 1.48, 1.68), (ox - 0.52, oy, bz + 0.84), m["cream_wall"], bevel_w=0.022))
    for wx in (-1.08, -0.52, 0.04):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"nw_{wx:.2f}", (0.24, 0.06, 0.52), (ox + wx, oy - 0.76, bz + 0.92), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_box("tw", (0.96, 0.96, 2.85), (ox + 0.92, oy, bz + 1.42), m["brick_red"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.44, 0.08, 0.78), (ox + 0.92, oy - 0.50, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("sp", 0.48, 0.03, 2.35, 8, (ox + 0.92, oy, bz + 4.00), m["brick_red"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_030.glb", TEX_DIR / "port_030_atlas.png", PREVIEW_DIR / "hd3_030.png")


def build_031():
    objs, m = h2._add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.55, m["drystone_cool"], 1.65)
    objs.append(lb.add_cyl("tw", 1.12, 1.04, 2.48, 22, (ox - 0.78, oy, bz + 1.24), m["stone_cool"]))
    objs.append(lb.add_cyl("rf", 1.18, 0.06, 1.38, 22, (ox - 0.78, oy, bz + 3.16), m["slate_flat"]))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("tw_w", (0.24, 0.06, 0.42), (ox - 0.78, oy - 1.10, bz + 1.42), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_box("wing", (1.88, 1.35, 1.48), (ox + 0.68, oy + 0.12, bz + 0.74), m["brick_red"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.82), (ox + 0.42, oy - 0.58, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("ww", (0.26, 0.06, 0.42), (ox + 1.12, oy - 0.58, bz + 0.86), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_031.glb", TEX_DIR / "port_031_atlas.png", PREVIEW_DIR / "hd3_031.png")


if __name__ == "__main__":
    for fn in (build_003, build_004, build_005, build_006, build_007, build_011, build_014, build_017, build_019, build_020, build_030, build_031):
        print(f"=== HD Batch 3: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 3 (12 ports) baked!")
