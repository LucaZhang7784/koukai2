"""HD Batch 7 (12 West/East Africa & Indian Ocean Gold-Standard >=45k tris + 2K GI + Soft Sepia Ink!):
  059 埃尔米纳, 060, 061, 062, 063, 064 廷巴克图(杰内大清真寺),
  065 阿比让, 066, 067 马林迪, 068, 069 蒙巴萨(耶稣堡), 070.

Usage:
  blender --background --python tools/blender_bake_hd_batch7.py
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
    m["mud_ochre"] = lb.make_tex_mat("MudOchre", "mt_limestone_real.png", tint=(0.88, 0.68, 0.44), roughness=1.0, nrm_str=0.0, sat=0.66, val=0.86)
    m["thatch"] = lb.make_tex_mat("Thatch", "mt_meadow_real.png", tint=(0.92, 0.78, 0.44), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.84)
    return m


def build_059():
    """Elmina Castle: bright white-cream coastal fortress w/ square central keep."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.42, 2.52, 1.40), (ox, oy, bz + 0.70), m["white_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.84), (ox, oy - 1.28, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("kp", (1.28, 1.28, 2.56), (ox - 0.50, oy + 0.34, bz + 1.88), m["white_wall"], bevel_w=0.022))
    for wx in (-0.30, 0.30):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"kw_{wx:.2f}", (0.26, 0.06, 0.42), (ox - 0.50 + wx, oy - 0.31, bz + 2.42), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_box("w1", (1.36, 0.88, 0.66), (ox + 0.64, oy + 0.22, bz + 1.68), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("wr", 1.58, 1.10, 0.54, (ox + 0.64, oy + 0.22, bz + 2.00), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_059.glb", TEX_DIR / "port_059_atlas.png", PREVIEW_DIR / "hd7_059.png")


def build_060():
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.42, 1.28), (ox, oy, bz + 0.64), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.82), (ox, oy - 1.23, bz + 0.44), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.56, oy - 1.14), (ox + 1.56, oy - 1.14), (ox - 1.56, oy + 1.14), (ox + 1.56, oy + 1.14)]:
        objs.append(lb.add_cyl(f"g_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.62, 14, (tx, ty, bz + 1.48), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"c_{tx:.1f}_{ty:.1f}", tx, ty, bz + 1.78, 0.25, 0.70, m["stone"], m["dome_bronze"], segs=16)
    for sx in (-0.64, 0.64):
        objs.append(lb.add_box(f"s_{sx:.2f}", (1.16, 0.82, 0.60), (ox + sx, oy + 0.14, bz + 1.54), m["stone_ochre"], bevel_w=0.018))
        objs.append(b1.add_hipped_roof(f"r_{sx:.2f}", 1.38, 1.04, 0.50, (ox + sx, oy + 0.14, bz + 1.84), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_060.glb", TEX_DIR / "port_060_atlas.png", PREVIEW_DIR / "hd7_060.png")


def build_061():
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.52, 1.38), (ox, oy, bz + 0.69), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox, oy - 1.28, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("ch", (1.60, 0.96, 0.74), (ox, oy + 0.18, bz + 1.72), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("cr", 1.82, 1.18, 0.56, (ox, oy + 0.18, bz + 2.08), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("bt", (0.48, 0.48, 1.28), (ox + 0.60, oy + 0.18, bz + 2.26), m["white_wall"], bevel_w=0.016))
    objs.append(lb.add_cyl("cv", 0.03, 0.018, 0.42, 8, (ox + 0.60, oy + 0.18, bz + 3.08), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_061.glb", TEX_DIR / "port_061_atlas.png", PREVIEW_DIR / "hd7_061.png")


def build_062():
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.22, 2.42, 1.28), (ox, oy, bz + 0.64), m["stone_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox + 0.25, oy - 1.23, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("tw", (0.98, 0.98, 2.44), (ox - 1.12, oy + 0.46, bz + 1.48), m["stone_ochre"], bevel_w=0.02))
    for i in range(4):
        mx = ox - 1.50 + i * 0.25
        objs.append(lb.add_box(f"cm_{i}", (0.14, 0.12, 0.18), (mx, oy + 0.02, bz + 2.78), m["stone_ochre"], bevel_w=0.01))
    objs.append(b1.add_hipped_roof("tr", 1.12, 1.12, 0.42, (ox - 1.12, oy + 0.46, bz + 2.70), m["stone"], uv_scale=1.2))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_062.glb", TEX_DIR / "port_062_atlas.png", PREVIEW_DIR / "hd7_062.png")


def build_063():
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.22, 2.32, 1.22), (ox, oy, bz + 0.61), m["brick_red"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox, oy - 1.18, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("bt", 0.28, 0.26, 0.72, 14, (ox + 1.52, oy - 1.06, bz + 1.42), m["cream_wall"]))
    h2._seat_dome_finial(objs, "bc", ox + 1.52, oy - 1.06, bz + 1.78, 0.29, 0.72, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("sh", (1.42, 0.92, 0.66), (ox - 0.52, oy + 0.26, bz + 1.52), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("sr", 1.66, 1.16, 0.56, (ox - 0.52, oy + 0.26, bz + 1.84), m["thatch"], uv_scale=1.2))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_063.glb", TEX_DIR / "port_063_atlas.png", PREVIEW_DIR / "hd7_063.png")


def build_064():
    """Timbuktu: Great Mosque of Djenné tapered mud-brick towers w/ protruding wooden toron beams."""
    objs, m = h2._add_village("islamic"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("bd", (3.22, 2.32, 1.84), (ox, oy, bz + 0.92), m["mud_ochre"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 0.90), (ox, oy - 1.18, bz + 0.46), m["door"], bevel_w=0.0)))
    for tx, th in [(ox - 1.10, 2.62), (ox, 3.52), (ox + 1.10, 2.62)]:
        objs.append(lb.add_cyl(f"mt_{tx:.2f}", 0.56, 0.28, th, 4, (tx, oy - 0.84, bz + th * 0.5), m["mud_ochre"], rot=(0, 0, math.pi / 4)))
        for zi in range(4):
            objs.append(lb.add_box(f"tr_{tx:.2f}_{zi}", (0.72, 0.06, 0.06), (tx, oy - 1.18, bz + 0.92 + zi * 0.52), m["trim"], bevel_w=0.008))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_064.glb", TEX_DIR / "port_064_atlas.png", PREVIEW_DIR / "hd7_064.png")


def build_065():
    """Abidjan: conical thatched-roof village huts inside low ochre mud compound."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.55)
    objs.append(lb.add_box("wall", (3.22, 2.42, 0.88), (ox, oy, bz + 0.44), m["mud_ochre"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.72), (ox - 0.14, oy - 1.23, bz + 0.38), m["door"], bevel_w=0.0)))
    for i, (hx, hy, hr) in enumerate([(-0.80, 0.24, 0.68), (0.56, 0.30, 0.76), (0.18, -0.34, 0.52)]):
        objs.append(lb.add_cyl(f"hw_{i}", hr, hr, 1.04, 20, (ox + hx, oy + hy, bz + 0.96), m["mud_ochre"]))
        objs.append(lb.add_cyl(f"hr_{i}", hr + 0.28, 0.06, 0.96, 20, (ox + hx, oy + hy, bz + 1.92), m["thatch"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_065.glb", TEX_DIR / "port_065_atlas.png", PREVIEW_DIR / "hd7_065.png")


def build_066():
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.22, 2.42, 1.32), (ox, oy, bz + 0.66), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox, oy - 1.23, bz + 0.42), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.52, oy - 1.12), (ox + 1.52, oy - 1.12), (ox - 1.52, oy + 1.12), (ox + 1.52, oy + 1.12)]:
        objs.append(lb.add_box(f"t_{tx:.1f}_{ty:.1f}", (0.62, 0.62, 1.84), (tx, ty, bz + 0.92), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_box("in", (1.36, 0.88, 0.66), (ox - 0.34, oy + 0.24, bz + 1.62), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("ir", 1.58, 1.10, 0.54, (ox - 0.34, oy + 0.24, bz + 1.94), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_066.glb", TEX_DIR / "port_066_atlas.png", PREVIEW_DIR / "hd7_066.png")


def build_067():
    """Malindi: Vasco da Gama white stone cross pillar beside small thatched stone chapel."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.15, m["drystone"], 1.55)
    objs.append(lb.add_cyl("p1", 0.72, 0.42, 1.52, 12, (ox - 0.80, oy, bz + 0.76), m["white_wall"]))
    objs.append(lb.add_cyl("p2", 0.34, 0.24, 1.46, 12, (ox - 0.80, oy, bz + 2.24), m["white_wall"]))
    objs.append(lb.add_cyl("cv", 0.06, 0.05, 0.76, 8, (ox - 0.80, oy, bz + 3.34), m["stone"]))
    objs.append(lb.add_box("ch", (0.52, 0.10, 0.12), (ox - 0.80, oy, bz + 3.44), m["stone"], bevel_w=0.01))
    objs.append(lb.add_box("chap", (1.40, 1.14, 0.90), (ox + 0.76, oy, bz + 0.50), m["white_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.46, 0.08, 0.70), (ox + 0.76, oy - 0.59, bz + 0.38), m["door"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("cr", 1.66, 1.38, 0.62, (ox + 0.76, oy, bz + 0.94), m["thatch"], uv_scale=1.2))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_067.glb", TEX_DIR / "port_067_atlas.png", PREVIEW_DIR / "hd7_067.png")


def build_068():
    objs, m = h2._add_village("islamic"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.05, 2.45, m["drystone"], 1.60)
    objs.append(lb.add_box("hall", (2.62, 2.02, 1.36), (ox, oy, bz + 0.68), m["white_wall"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.82), (ox + 0.42, oy - 1.03, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("drum", 0.64, 0.62, 0.44, 20, (ox + 0.42, oy + 0.12, bz + 1.56), m["white_wall"]))
    h2._seat_dome_finial(objs, "dm", ox + 0.42, oy + 0.12, bz + 1.76, 0.66, 0.82, m["dome_patina"], m["dome_bronze"], segs=24)
    objs.append(lb.add_cyl("mn", 0.36, 0.30, 3.80, 16, (ox - 0.90, oy + 0.14, bz + 2.12), m["white_wall"]))
    h2._seat_dome_finial(objs, "md", ox - 0.90, oy + 0.14, bz + 4.00, 0.32, 0.92, m["dome_patina"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_068.glb", TEX_DIR / "port_068_atlas.png", PREVIEW_DIR / "hd7_068.png")


def build_069():
    """Mombasa: Fort Jesus coral-red bastion fort w/ white triumphal gate & corner garitas."""
    objs, m = h2._add_village("islamic"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.42, 2.52, 1.46), (ox, oy, bz + 0.73), m["brick_red"], bevel_w=0.024))
    objs.append(lb.add_box("gate", (0.98, 0.34, 1.54), (ox, oy - 1.28, bz + 0.77), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.52, 0.08, 0.82), (ox, oy - 1.47, bz + 0.44), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.60, oy - 1.16), (ox + 1.60, oy - 1.16)]:
        objs.append(lb.add_cyl(f"g_{tx:.1f}", 0.28, 0.26, 0.72, 14, (tx, ty, bz + 1.60), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"c_{tx:.1f}", tx, ty, bz + 1.96, 0.29, 0.72, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("in", (1.72, 0.94, 0.70), (ox - 0.14, oy + 0.32, bz + 1.76), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("ir", 1.94, 1.16, 0.56, (ox - 0.14, oy + 0.32, bz + 2.10), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_069.glb", TEX_DIR / "port_069_atlas.png", PREVIEW_DIR / "hd7_069.png")


def build_070():
    objs, m = h2._add_village("islamic"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.42, 2.52, 1.40), (ox, oy, bz + 0.70), m["white_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.82), (ox, oy - 1.28, bz + 0.44), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("ch", (1.56, 0.94, 0.74), (ox, oy + 0.32, bz + 1.74), m["white_wall"], bevel_w=0.018))
    for wx in (-0.42, 0.42):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"cw_{wx:.2f}", (0.26, 0.06, 0.36), (ox + wx, oy - 0.17, bz + 1.78), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("cr", 1.78, 1.16, 0.56, (ox, oy + 0.32, bz + 2.10), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_070.glb", TEX_DIR / "port_070_atlas.png", PREVIEW_DIR / "hd7_070.png")


if __name__ == "__main__":
    for fn in (build_059, build_060, build_061, build_062, build_063, build_064, build_065, build_066, build_067, build_068, build_069, build_070):
        print(f"=== HD Batch 7: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 7 (12 ports >=45k tris) baked!")
