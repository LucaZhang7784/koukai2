"""HD Batch 8 (12 Red Sea / Persian Gulf / India Gold-Standard >=45k tris + 2K GI + Soft Sepia Ink!):
  071, 072, 073, 074, 076 巴士拉, 077 麦加(禁寺天房),
  078, 079 波斯清真寺, 080, 081 第乌(无伊斯兰穹顶!), 082 科钦, 083 锡兰(白塔不悬浮!).
  (Skips already-completed 075 Cairo.)

Usage:
  blender --background --python tools/blender_bake_hd_batch8.py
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
    m["dark_stone"] = lb.make_tex_mat("DarkStone", "mt_limestone_real.png", tint=(0.44, 0.46, 0.50), roughness=1.0, nrm_str=0.0, sat=0.18, val=0.66)
    m["kaaba"] = lb.make_solid_mat("KaabaBlack", (0.10, 0.10, 0.12), roughness=0.92)
    return m


def build_071():
    objs, m = h2._add_village("islamic"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.35, m["drystone"], 1.60)
    objs.append(lb.add_box("ch", (2.86, 1.92, 1.36), (ox, oy, bz + 0.68), m["white_wall"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.80), (ox, oy - 0.98, bz + 0.42), m["door"], bevel_w=0.0)))
    for wx in (-0.82, 0.82):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"cw_{wx:.2f}", (0.26, 0.06, 0.42), (ox + wx, oy - 0.98, bz + 0.72), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("rf", 3.06, 2.12, 0.82, (ox, oy, bz + 1.36), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("bg", (0.64, 0.36, 0.66), (ox + 0.24, oy - 0.50, bz + 2.12), m["white_wall"], bevel_w=0.016))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_071.glb", TEX_DIR / "port_071_atlas.png", PREVIEW_DIR / "hd8_071.png")


def build_072():
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["dark_stone"], 1.70)
    objs.append(lb.add_box("rock", (3.22, 2.42, 1.36), (ox, oy, bz + 0.68), m["dark_stone"], bevel_w=0.024))
    objs.append(lb.add_cyl("rb", 0.90, 0.84, 1.66, 20, (ox + 0.94, oy - 0.50, bz + 1.50), m["cream_wall"]))
    objs.append(lb.add_box("kp", (1.26, 1.16, 2.22), (ox - 0.34, oy + 0.34, bz + 2.20), m["cream_wall"], bevel_w=0.022))
    for wx in (-0.30, 0.30):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"kw_{wx:.2f}", (0.24, 0.06, 0.38), (ox - 0.34 + wx, oy - 0.25, bz + 2.52), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_072.glb", TEX_DIR / "port_072_atlas.png", PREVIEW_DIR / "hd8_072.png")


def build_073():
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.42, 2.52, 1.36), (ox, oy, bz + 0.68), m["brick_red"], bevel_w=0.024))
    objs.append(lb.add_box("gate", (0.98, 0.36, 1.50), (ox, oy - 1.28, bz + 0.75), m["cream_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.80), (ox, oy - 1.47, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("wt", (0.96, 0.96, 2.22), (ox + 0.90, oy + 0.46, bz + 1.96), m["stone_ochre"], bevel_w=0.02))
    objs.append(lb.add_cyl("drum", 0.42, 0.40, 0.32, 18, (ox + 0.90, oy + 0.46, bz + 3.20), m["cream_wall"]))
    h2._seat_dome_finial(objs, "wd", ox + 0.90, oy + 0.46, bz + 3.34, 0.44, 0.84, m["dome_patina"], m["dome_bronze"], segs=22)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_073.glb", TEX_DIR / "port_073_atlas.png", PREVIEW_DIR / "hd8_073.png")


def build_074():
    objs, m = h2._add_village("islamic"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("hall", (3.12, 2.22, 1.46), (ox, oy, bz + 0.73), m["white_wall"], bevel_w=0.022))
    # Open colonnaded wooden entrance porch (4 slender walnut posts + canopy roof + oak doorway!)
    for px in (0.14, 0.56, 0.98, 1.32):
        objs.append(lb.add_cyl(f"pp_{px:.2f}", 0.048, 0.044, 1.12, 8, (ox + px, oy - 1.56, bz + 0.56), m["trim"]))
    objs.append(lb.add_box("p_rf", (1.38, 0.68, 0.12), (ox + 0.72, oy - 1.38, bz + 1.16), m["trim"], bevel_w=0.014))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("p_dr", (0.48, 0.08, 0.80), (ox + 0.72, oy - 1.13, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.82), (ox - 0.54, oy - 1.13, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("drum", 0.62, 0.60, 0.42, 20, (ox - 0.34, oy + 0.24, bz + 1.66), m["white_wall"]))
    h2._seat_dome_finial(objs, "dm", ox - 0.34, oy + 0.24, bz + 1.85, 0.64, 0.82, m["dome_patina"], m["dome_bronze"], segs=24)
    objs.append(lb.add_cyl("mn", 0.26, 0.22, 3.60, 16, (ox + 1.10, oy + 0.54, bz + 2.52), m["white_wall"]))
    h2._seat_dome_finial(objs, "md", ox + 1.10, oy + 0.54, bz + 4.30, 0.26, 0.92, m["dome_patina"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_074.glb", TEX_DIR / "port_074_atlas.png", PREVIEW_DIR / "hd8_074.png")


def build_076():
    """Basra: ochre courtyard house w/ overhanging dark-wood shanasheel bay balconies."""
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("bd", (3.12, 2.42, 2.02), (ox, oy, bz + 1.01), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.86), (ox - 0.44, oy - 1.23, bz + 0.46), m["door"], bevel_w=0.0)))
    # Textured carved-wood shanasheel bay balconies with walnut frames & leaded windows on BOTH bays!
    wood_oak = lb.make_tex_mat("WoodOak", "ship_oak.png", tint=(0.68, 0.48, 0.30), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.80)
    objs.append(lb.add_box("sh1", (1.36, 0.48, 0.94), (ox + 0.60, oy - 1.36, bz + 1.54), wood_oak, bevel_w=0.016))
    objs.append(lb.add_box("sh1_t", (1.44, 0.56, 0.08), (ox + 0.60, oy - 1.38, bz + 2.04), m["trim"], bevel_w=0.01))
    objs.append(lb.add_box("sh1_b", (1.44, 0.56, 0.08), (ox + 0.60, oy - 1.38, bz + 1.04), m["trim"], bevel_w=0.01))
    for wx in (0.34, 0.86):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"sw1_{wx:.2f}", (0.34, 0.06, 0.46), (ox + wx, oy - 1.61, bz + 1.56), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_box("sh2", (0.48, 1.36, 0.94), (ox - 1.66, oy - 0.14, bz + 1.54), wood_oak, bevel_w=0.016))
    objs.append(lb.add_box("sh2_t", (0.56, 1.44, 0.08), (ox - 1.68, oy - 0.14, bz + 2.04), m["trim"], bevel_w=0.01))
    objs.append(lb.add_box("sh2_b", (0.56, 1.44, 0.08), (ox - 1.68, oy - 0.14, bz + 1.04), m["trim"], bevel_w=0.01))
    for wy in (-0.42, 0.14):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"sw2_{wy:.2f}", (0.06, 0.34, 0.46), (ox - 1.91, oy + wy, bz + 1.56), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_076.glb", TEX_DIR / "port_076_atlas.png", PREVIEW_DIR / "hd8_076.png")


def build_077():
    """Mecca: Masjid al-Haram white arcade courtyard w/ black-and-gold Kaaba & 4 slender minarets."""
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.85, 3.25, m["drystone"], 1.65)
    objs.append(lb.add_box("fl", (3.62, 3.02, 0.24), (ox, oy, bz + 0.12), m["white_wall"], bevel_w=0.018))
    objs.append(lb.add_box("kb", (0.92, 0.92, 1.04), (ox, oy, bz + 0.76), m["kaaba"], bevel_w=0.016))
    objs.append(lb.add_box("kg", (0.96, 0.96, 0.12), (ox, oy, bz + 1.04), m["dome_bronze"], bevel_w=0.01))
    for wx, wy, sx, sy in [(0, -1.34, 3.52, 0.34), (0, 1.34, 3.52, 0.34), (-1.60, 0, 0.34, 2.82), (1.60, 0, 0.34, 2.82)]:
        objs.append(lb.add_box(f"cw_{wx:.1f}_{wy:.1f}", (sx, sy, 0.86), (ox + wx, oy + wy, bz + 0.56), m["white_wall"], bevel_w=0.018))
    objs.append(lb.add_cyl("drum", 0.68, 0.66, 0.42, 20, (ox, oy + 1.14, bz + 1.24), m["white_wall"]))
    h2._seat_dome_finial(objs, "md", ox, oy + 1.14, bz + 1.44, 0.70, 0.82, m["dome_slate"], m["dome_bronze"], segs=24)
    for mx, my in [(ox - 1.60, oy - 1.34), (ox + 1.60, oy - 1.34), (ox - 1.60, oy + 1.34), (ox + 1.60, oy + 1.34)]:
        objs.append(lb.add_cyl(f"mn_{mx:.1f}_{my:.1f}", 0.16, 0.13, 3.60, 14, (mx, my, bz + 2.00), m["white_wall"]))
        h2._seat_dome_finial(objs, f"mc_{mx:.1f}_{my:.1f}", mx, my, bz + 3.78, 0.16, 0.92, m["dome_patina"], m["dome_bronze"], segs=14)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_077.glb", TEX_DIR / "port_077_atlas.png", PREVIEW_DIR / "hd8_077.png")


def build_078():
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.12, 2.32, 1.46), (ox, oy, bz + 0.73), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.82), (ox + 0.44, oy - 1.18, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("lt", 0.76, 0.62, 2.52, 20, (ox - 1.12, oy - 0.34, bz + 1.26), m["stone_ochre"]))
    objs.append(lb.add_box("kt", (0.96, 0.96, 1.96), (ox + 0.96, oy + 0.54, bz + 1.46), m["stone_ochre"], bevel_w=0.02))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_078.glb", TEX_DIR / "port_078_atlas.png", PREVIEW_DIR / "hd8_078.png")


def build_079():
    """Persian turquoise-domed mosque w/ grand iwan portal & twin minarets."""
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("hall", (3.02, 2.22, 1.60), (ox, oy, bz + 0.80), m["stone_ochre"], bevel_w=0.024))
    objs.append(lb.add_box("iw", (1.26, 0.36, 1.96), (ox, oy - 1.13, bz + 0.98), m["dome_patina"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.88), (ox, oy - 1.32, bz + 0.48), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("drum", 0.82, 0.80, 0.46, 22, (ox, oy + 0.14, bz + 1.82), m["cream_wall"]))
    h2._seat_dome_finial(objs, "dm", ox, oy + 0.14, bz + 2.02, 0.86, 0.84, m["dome_patina"], m["dome_bronze"], segs=28)
    for mx in (ox - 1.30, ox + 1.30):
        objs.append(lb.add_cyl(f"mn_{mx:.1f}", 0.18, 0.15, 3.40, 16, (mx, oy - 0.86, bz + 2.36), m["dome_patina"]))
        h2._seat_dome_finial(objs, f"md_{mx:.1f}", mx, oy - 0.86, bz + 4.04, 0.19, 1.02, m["dome_patina"], m["dome_bronze"], segs=16)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_079.glb", TEX_DIR / "port_079_atlas.png", PREVIEW_DIR / "hd8_079.png")


def build_080():
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["dark_stone"], 1.70)
    objs.append(lb.add_box("rock", (3.32, 2.32, 1.16), (ox, oy, bz + 0.58), m["dark_stone"], bevel_w=0.024))
    objs.append(lb.add_box("fort", (2.82, 1.82, 1.46), (ox, oy + 0.12, bz + 1.76), m["stone_ochre"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.84), (ox, oy - 0.81, bz + 1.50), m["door"], bevel_w=0.0)))
    for wx in (-0.72, 0.72):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"fw_{wx:.2f}", (0.28, 0.06, 0.42), (ox + wx, oy - 0.81, bz + 1.86), m["glass"], bevel_w=0.0)))
    for tx in (ox - 1.24, ox + 1.24):
        objs.append(lb.add_cyl(f"t_{tx:.1f}", 0.48, 0.44, 2.12, 18, (tx, oy, bz + 2.00), m["stone_ochre"]))
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"tw_{tx:.1f}", (0.22, 0.06, 0.34), (tx, oy - 0.46, bz + 2.36), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_080.glb", TEX_DIR / "port_080_atlas.png", PREVIEW_DIR / "hd8_080.png")


def build_081():
    """Diu: sea fortress + white chapel + European slate-domed lighthouse (NO Islamic dome!)."""
    objs, m = h2._add_village("india"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.70)
    objs.append(lb.add_box("fort", (3.42, 2.52, 1.40), (ox, oy, bz + 0.70), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.84), (ox + 0.25, oy - 1.28, bz + 0.44), m["door"], bevel_w=0.0)))
    for wx in (-0.64, 1.08):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"fw_{wx:.2f}", (0.28, 0.06, 0.42), (ox + wx, oy - 1.28, bz + 0.74), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("bt", 0.34, 0.30, 0.94, 16, (ox - 1.52, oy - 1.12, bz + 1.54), m["stone_ochre"]))
    h2._seat_dome_finial(objs, "bc", ox - 1.52, oy - 1.12, bz + 2.00, 0.36, 0.72, m["stone"], m["dome_bronze"], segs=18)
    objs.append(lb.add_box("ch", (1.52, 0.94, 0.80), (ox + 0.34, oy + 0.06, bz + 1.76), m["white_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("cdr", (0.38, 0.08, 0.62), (ox + 0.34, oy - 0.42, bz + 1.66), m["door"], bevel_w=0.0)))
    for wx in (-0.12, 0.80):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"cw_{wx:.2f}", (0.22, 0.06, 0.34), (ox + wx, oy - 0.42, bz + 1.78), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("cr", 1.74, 1.16, 0.56, (ox + 0.34, oy + 0.06, bz + 2.16), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_cyl("lh", 0.44, 0.36, 2.52, 12, (ox - 0.94, oy + 0.64, bz + 2.60), m["cream_wall"]))
    objs.append(lb.add_cyl("lg", 0.28, 0.28, 0.42, 12, (ox - 0.94, oy + 0.64, bz + 4.06), m["lantern"]))
    h2._seat_dome_finial(objs, "ld", ox - 0.94, oy + 0.64, bz + 4.26, 0.32, 0.78, m["dome_slate"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_081.glb", TEX_DIR / "port_081_atlas.png", PREVIEW_DIR / "hd8_081.png")


def build_082():
    """Cochin: St. Francis Church bright white stepped Baroque chapel w/ terracotta roof & cross."""
    objs, m = h2._add_village("india"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.55, 3.15, m["drystone"], 1.60)
    objs.append(lb.add_box("nv", (2.22, 2.72, 1.66), (ox, oy + 0.18, bz + 0.83), m["white_wall"], bevel_w=0.022))
    objs.append(b1.add_hipped_roof("rf", 2.40, 2.90, 0.92, (ox, oy + 0.18, bz + 1.66), m["lisbon_sienna"], uv_scale=1.45))
    fy = oy - 1.22
    objs.append(lb.add_box("f1", (2.40, 0.36, 2.02), (ox, fy, bz + 1.01), m["white_wall"], bevel_w=0.02))
    objs.append(lb.add_box("f2", (1.40, 0.34, 0.76), (ox, fy, bz + 2.38), m["white_wall"], bevel_w=0.018))
    objs.append(lb.add_box("f3", (0.74, 0.32, 0.54), (ox, fy, bz + 3.02), m["white_wall"], bevel_w=0.016))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.88), (ox, fy - 0.19, bz + 0.48), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("w1", (0.34, 0.06, 0.52), (ox, fy - 0.19, bz + 1.50), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("cv", 0.032, 0.020, 0.46, 8, (ox, fy, bz + 3.52), m["dome_bronze"]))
    objs.append(lb.add_box("ch", (0.28, 0.045, 0.055), (ox, fy, bz + 3.60), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_082.glb", TEX_DIR / "port_082_atlas.png", PREVIEW_DIR / "hd8_082.png")


def build_083():
    """Ceylon: Ruwanwelisaya Great White Stupa — harmika & golden spire seated FIRMLY inside dome crown."""
    objs, m = h2._add_village("india"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 3.15, m["drystone"], 1.65)
    objs.append(lb.add_cyl("t1", 1.90, 1.86, 0.50, 16, (ox, oy, bz + 0.25), m["white_wall"]))
    objs.append(lb.add_cyl("t2", 1.66, 1.62, 0.34, 16, (ox, oy, bz + 0.64), m["cream_wall"]))
    objs.append(lb.add_box("gt", (0.76, 0.34, 1.02), (ox, oy - 1.60, bz + 0.51), m["white_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("gd", (0.36, 0.08, 0.60), (ox, oy - 1.79, bz + 0.38), m["door"], bevel_w=0.0)))
    import blender_bake_batch3_bespoke as b3
    dm_z, dm_r, sz = bz + 0.78, 1.50, 0.88
    objs.append(b3.add_round_dome("dm", dm_r, (ox, oy, dm_z), m["white_wall"], stretch_z=sz, segs=32, rings=16))
    crown_z = dm_z + dm_r * sz
    objs.append(lb.add_box("hm", (0.76, 0.76, 0.56), (ox, oy, crown_z - 0.02), m["white_wall"], bevel_w=0.018))
    objs.append(lb.add_box("hc", (0.86, 0.86, 0.10), (ox, oy, crown_z + 0.28), m["stone"], bevel_w=0.012))
    objs.append(lb.add_cyl("sp", 0.34, 0.04, 1.18, 16, (ox, oy, crown_z + 0.88), m["dome_bronze"]))
    objs.append(b3.add_round_dome("gtp", 0.09, (ox, oy, crown_z + 1.44), m["dome_bronze"], stretch_z=1.0, segs=12, rings=6))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_083.glb", TEX_DIR / "port_083_atlas.png", PREVIEW_DIR / "hd8_083.png")


if __name__ == "__main__":
    for fn in (build_071, build_072, build_073, build_074, build_076, build_077, build_078, build_079, build_080, build_081, build_082, build_083):
        print(f"=== HD Batch 8: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 8 (12 ports >=45k tris) baked!")
