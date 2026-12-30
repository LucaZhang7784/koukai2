"""HD Batch 6 (12 Caribbean / Latin / Atlantic Colonial Gold-Standard >=45k tris + 2K GI + Soft Sepia Ink!):
  047 波特贝罗, 048 圣多明各, 049 维拉克鲁斯, 050 牙买加, 051 危地马拉, 052 伯南布哥,
  053 巴伊亚, 054 里约热内卢, 055 马拉开波, 056 圣维森特, 057 拉丁堡垒, 058 圣克里斯托巴尔.

Usage:
  blender --background --python tools/blender_bake_hd_batch6.py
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


def _extra(m):
    m["stone_ochre"] = lb.make_tex_mat("StoneOchre", "mt_limestone_real.png", tint=(0.96, 0.80, 0.56), roughness=1.0, nrm_str=0.0, sat=0.68, val=0.94)
    m["arch_gold"] = lb.make_tex_mat("ArchGold", "mt_limestone_real.png", tint=(0.98, 0.82, 0.42), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.96)
    m["dark_stone"] = lb.make_tex_mat("DarkStone", "mt_limestone_real.png", tint=(0.44, 0.46, 0.50), roughness=1.0, nrm_str=0.0, sat=0.18, val=0.66)
    return m


def build_047():
    """Portobelo Battery Fort: low stone coastal gun battery w/ corner bartizan & matte terracotta guardhouse."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.35, m["drystone"], 1.60)
    objs.append(lb.add_box("fort", (3.32, 2.12, 1.38), (ox, oy, bz + 0.69), m["cream_wall"], bevel_w=0.024))
    for px in (-0.95, 0.0, 0.95):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"em_{px:.2f}", (0.36, 0.08, 0.44), (ox + px, oy - 1.08, bz + 0.86), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("bt", 0.30, 0.28, 0.84, 14, (ox + 1.56, oy - 0.96, bz + 1.62), m["cream_wall"]))
    h2._seat_dome_finial(objs, "bc", ox + 1.56, oy - 0.96, bz + 2.04, 0.32, 0.72, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("gh", (1.36, 0.88, 0.66), (ox - 0.52, oy + 0.22, bz + 1.70), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("gr", 1.58, 1.10, 0.54, (ox - 0.52, oy + 0.22, bz + 2.02), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_047.glb", TEX_DIR / "port_047_atlas.png", PREVIEW_DIR / "hd6_047.png")


def build_048():
    """Santo Domingo: Ozama Tower massive square stone keep w/ courtyard wall & terracotta wing."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("wall", (3.12, 2.42, 1.34), (ox, oy, bz + 0.67), m["stone_ochre"], bevel_w=0.024))
    objs.append(lb.add_box("kp", (1.66, 1.60, 3.00), (ox + 0.48, oy + 0.22, bz + 1.86), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.82), (ox + 0.48, oy - 0.60, bz + 1.48), m["door"], bevel_w=0.0)))
    for wx in (-0.36, 0.36):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"kw_{wx:.2f}", (0.26, 0.06, 0.42), (ox + 0.48 + wx, oy - 0.60, bz + 2.52), m["glass"], bevel_w=0.0)))
    for i in range(5):
        mx = ox - 0.22 + i * 0.35
        objs.append(lb.add_box(f"cm_{i}", (0.18, 0.14, 0.22), (mx, oy - 0.52, bz + 3.46), m["stone_ochre"], bevel_w=0.012))
    objs.append(lb.add_box("wg", (1.24, 0.86, 0.62), (ox - 0.80, oy - 0.15, bz + 1.64), m["cream_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("wr", 1.46, 1.08, 0.52, (ox - 0.80, oy - 0.15, bz + 1.94), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_048.glb", TEX_DIR / "port_048_atlas.png", PREVIEW_DIR / "hd6_048.png")


def build_049():
    """Veracruz: San Juan de Ulúa white-stone sea fort w/ 4 stout corner round bastions + rear watchtower."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.22, 2.42, 1.40), (ox, oy, bz + 0.70), m["white_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.84), (ox, oy - 1.23, bz + 0.44), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.54, oy - 1.14), (ox + 1.54, oy - 1.14), (ox - 1.54, oy + 1.14), (ox + 1.54, oy + 1.14)]:
        objs.append(lb.add_cyl(f"b_{tx:.1f}_{ty:.1f}", 0.48, 0.42, 1.60, 18, (tx, ty, bz + 0.80), m["white_wall"]))
    objs.append(lb.add_box("wt", (0.98, 0.98, 2.40), (ox + 0.60, oy + 0.54, bz + 1.96), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("ww", (0.28, 0.06, 0.42), (ox + 0.60, oy + 0.03, bz + 2.52), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("wr", 1.18, 1.18, 0.54, (ox + 0.60, oy + 0.54, bz + 3.16), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_049.glb", TEX_DIR / "port_049_atlas.png", PREVIEW_DIR / "hd6_049.png")


def build_050():
    """Jamaica: Fort Charles red-brick bastion fort w/ white gate arch & terracotta barracks."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.42, 1.32), (ox, oy, bz + 0.66), m["brick_red"], bevel_w=0.024))
    objs.append(lb.add_box("gate", (0.96, 0.36, 1.46), (ox + 0.24, oy - 1.22, bz + 0.73), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.82), (ox + 0.24, oy - 1.42, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("bar", (1.68, 0.94, 0.70), (ox - 0.52, oy + 0.34, bz + 1.64), m["stone_ochre"], bevel_w=0.018))
    for wx in (-0.42, 0.42):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"bw_{wx:.2f}", (0.26, 0.06, 0.36), (ox - 0.52 + wx, oy - 0.14, bz + 1.68), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("br", 1.92, 1.16, 0.56, (ox - 0.52, oy + 0.34, bz + 1.98), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_050.glb", TEX_DIR / "port_050_atlas.png", PREVIEW_DIR / "hd6_050.png")


def build_051():
    """Guatemala: Santa Catalina bright golden-ochre colonial archway straddling street w/ bell crown."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 1.85, m["drystone"], 1.55)
    for sx in (-1.26, 1.26):
        objs.append(lb.add_box(f"sh_{sx:.1f}", (0.96, 1.14, 1.36), (ox + sx, oy, bz + 0.68), m["arch_gold"], bevel_w=0.02))
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"sw_{sx:.1f}", (0.30, 0.06, 0.44), (ox + sx, oy - 0.58, bz + 0.76), m["glass"], bevel_w=0.0)))
        objs.append(b1.add_hipped_roof(f"sr_{sx:.1f}", 1.12, 1.30, 0.48, (ox + sx, oy, bz + 1.36), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("al", (0.48, 0.58, 2.36), (ox - 0.60, oy, bz + 1.18), m["arch_gold"], bevel_w=0.018))
    objs.append(lb.add_box("ar", (0.48, 0.58, 2.36), (ox + 0.60, oy, bz + 1.18), m["arch_gold"], bevel_w=0.018))
    objs.append(lb.add_box("at", (1.70, 0.58, 0.86), (ox, oy, bz + 2.02), m["arch_gold"], bevel_w=0.018))
    objs.append(lb.add_box("bb", (0.76, 0.44, 0.76), (ox, oy, bz + 2.84), m["arch_gold"], bevel_w=0.016))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("clk", (0.36, 0.08, 0.36), (ox, oy - 0.24, bz + 2.84), m["clock"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("br", 0.90, 0.58, 0.36, (ox, oy, bz + 3.22), m["white_wall"], uv_scale=1.2))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_051.glb", TEX_DIR / "port_051_atlas.png", PREVIEW_DIR / "hd6_051.png")


def build_052():
    """Pernambuco / Recife: Fort Orange ochre stone star fort w/ 3 garitas & white manor house."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.42, 2.52, 1.28), (ox, oy, bz + 0.64), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.78), (ox + 0.14, oy - 1.28, bz + 0.42), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.60, oy - 1.16), (ox + 1.60, oy - 1.16), (ox - 1.60, oy + 1.16)]:
        objs.append(lb.add_cyl(f"gt_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.64, 14, (tx, ty, bz + 1.48), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"gc_{tx:.1f}_{ty:.1f}", tx, ty, bz + 1.80, 0.25, 0.70, m["rib_sienna"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("mn", (1.60, 0.96, 0.84), (ox - 0.34, oy + 0.18, bz + 1.68), m["white_wall"], bevel_w=0.018))
    for wx in (-0.42, 0.42):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"mw_{wx:.2f}", (0.26, 0.06, 0.38), (ox - 0.34 + wx, oy - 0.31, bz + 1.72), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("mr", 1.84, 1.18, 0.56, (ox - 0.34, oy + 0.18, bz + 2.10), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_cyl("mast", 0.036, 0.018, 2.55, 8, (ox + 0.92, oy + 0.12, bz + 2.52), m["trim"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_052.glb", TEX_DIR / "port_052_atlas.png", PREVIEW_DIR / "hd6_052.png")


def build_053():
    """Bahia: White colonial hillside fort + Baroque church chapel & belltower."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (2.12, 1.82, 2.02), (ox - 0.58, oy + 0.34, bz + 1.01), m["white_wall"], bevel_w=0.022))
    objs.append(lb.add_box("ch", (1.26, 1.02, 1.02), (ox + 0.72, oy - 0.44, bz + 0.56), m["white_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.44, 0.08, 0.72), (ox + 0.72, oy - 0.97, bz + 0.40), m["door"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("cr", 1.46, 1.22, 0.52, (ox + 0.72, oy - 0.44, bz + 1.06), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("bt", (0.54, 0.54, 2.15), (ox + 1.26, oy - 0.32, bz + 1.08), m["white_wall"], bevel_w=0.016))
    h2._seat_dome_finial(objs, "bd", ox + 1.26, oy - 0.32, bz + 2.15, 0.28, 0.84, m["stone"], m["dome_bronze"], segs=16)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_053.glb", TEX_DIR / "port_053_atlas.png", PREVIEW_DIR / "hd6_053.png")


def build_054():
    """Rio de Janeiro: Ochre stone fortress w/ 4 round garitas & central keep."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.52, 1.38), (ox, oy, bz + 0.69), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.78), (ox, oy - 1.28, bz + 0.42), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.56, oy - 1.16), (ox + 1.56, oy - 1.16), (ox - 1.56, oy + 1.16), (ox + 1.56, oy + 1.16)]:
        objs.append(lb.add_cyl(f"g_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.64, 14, (tx, ty, bz + 1.54), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"c_{tx:.1f}_{ty:.1f}", tx, ty, bz + 1.86, 0.25, 0.70, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("kp", (0.98, 0.98, 2.22), (ox, oy + 0.24, bz + 2.00), m["stone_ochre"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("kw", (0.28, 0.06, 0.42), (ox, oy - 0.26, bz + 2.54), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("kr", 1.18, 1.18, 0.56, (ox, oy + 0.24, bz + 3.12), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_054.glb", TEX_DIR / "port_054_atlas.png", PREVIEW_DIR / "hd6_054.png")


def build_055():
    """Maracaibo: Two-tier coastal stone bastion w/ white guardhouse & beacon lighthouse."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("t1", (3.22, 2.32, 1.04), (ox, oy, bz + 0.52), m["cream_wall"], bevel_w=0.022))
    objs.append(lb.add_box("t2", (2.42, 1.62, 1.04), (ox + 0.24, oy + 0.34, bz + 1.54), m["cream_wall"], bevel_w=0.022))
    objs.append(lb.add_box("gh", (1.14, 0.80, 0.62), (ox + 0.04, oy + 0.38, bz + 2.36), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("gr", 1.34, 1.00, 0.50, (ox + 0.04, oy + 0.38, bz + 2.66), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_cyl("lh", 0.36, 0.28, 1.96, 14, (ox + 1.04, oy + 0.44, bz + 2.94), m["white_wall"]))
    objs.append(lb.add_cyl("lg", 0.22, 0.22, 0.36, 12, (ox + 1.04, oy + 0.44, bz + 4.08), m["lantern"]))
    h2._seat_dome_finial(objs, "ld", ox + 1.04, oy + 0.44, bz + 4.26, 0.26, 0.78, m["dome_patina"], m["dome_bronze"], segs=16)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_055.glb", TEX_DIR / "port_055_atlas.png", PREVIEW_DIR / "hd6_055.png")


def build_056():
    """São Vicente: Heavy drystone coastal fort w/ corner garita & ochre guardhouse."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.45, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.02, 2.22, 1.46), (ox, oy, bz + 0.73), m["drystone"], bevel_w=0.024))
    objs.append(lb.add_cyl("bt", 0.28, 0.26, 0.74, 14, (ox + 1.42, oy - 1.02, bz + 1.66), m["cream_wall"]))
    h2._seat_dome_finial(objs, "bc", ox + 1.42, oy - 1.02, bz + 2.02, 0.29, 0.72, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("gh", (1.40, 0.96, 0.86), (ox - 0.34, oy + 0.22, bz + 1.88), m["stone_ochre"], bevel_w=0.018))
    for wx in (-0.34, 0.34):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"gw_{wx:.2f}", (0.26, 0.06, 0.36), (ox - 0.34 + wx, oy - 0.27, bz + 1.92), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("gr", 1.62, 1.18, 0.56, (ox - 0.34, oy + 0.22, bz + 2.30), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_056.glb", TEX_DIR / "port_056_atlas.png", PREVIEW_DIR / "hd6_056.png")


def build_057():
    """Colonial Governor's Palace Fort: white-walled palace fortress w/ terracotta hipped roof & domed tower."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.32, 1.28), (ox, oy, bz + 0.64), m["white_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.78), (ox - 0.34, oy - 1.18, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("pal", (2.62, 1.36, 1.52), (ox - 0.14, oy + 0.28, bz + 1.70), m["white_wall"], bevel_w=0.02))
    for wx in (-0.78, -0.14, 0.50):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"pw_{wx:.2f}", (0.26, 0.06, 0.42), (ox + wx, oy - 0.42, bz + 1.88), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("pr", 2.82, 1.56, 0.68, (ox - 0.14, oy + 0.28, bz + 2.46), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("tw", (0.86, 0.86, 2.62), (ox + 1.16, oy + 0.44, bz + 2.14), m["white_wall"], bevel_w=0.02))
    h2._seat_dome_finial(objs, "td", ox + 1.16, oy + 0.44, bz + 3.45, 0.38, 0.82, m["rib_sienna"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_057.glb", TEX_DIR / "port_057_atlas.png", PREVIEW_DIR / "hd6_057.png")


def build_058():
    """Torre de San Cristóbal: stout dark-basalt round crenellated cannon tower."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 2.85, m["dark_stone"], 1.55)
    objs.append(lb.add_cyl("tw", 1.36, 1.22, 2.34, 24, (ox, oy, bz + 1.17), m["dark_stone"]))
    objs.append(lb.add_cyl("tc", 1.40, 1.40, 0.22, 24, (ox, oy, bz + 2.38), m["dark_stone"]))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 0.86), (ox, oy - 1.29, bz + 0.46), m["door"], bevel_w=0.0)))
    for ai in range(12):
        ang = ai * (math.pi * 2.0 / 12.0)
        objs.append(lb.add_box(f"m_{ai}", (0.24, 0.20, 0.24), (ox + math.cos(ang) * 1.20, oy + math.sin(ang) * 1.20, bz + 2.62), m["dark_stone"], rot=(0, 0, ang), bevel_w=0.012))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_058.glb", TEX_DIR / "port_058_atlas.png", PREVIEW_DIR / "hd6_058.png")


if __name__ == "__main__":
    for fn in (build_047, build_048, build_049, build_050, build_051, build_052, build_053, build_054, build_055, build_056, build_057, build_058):
        print(f"=== HD Batch 6: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 6 (12 ports >=45k tris) baked!")
