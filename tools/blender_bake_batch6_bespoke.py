"""Batch 6 (24 bespoke ports — modeled 1:1 from REAL b6_refs_1.png & b6_refs_2.png!):
  053 里约热内卢, 054 马拉开波, 055 圣地亚哥, 056 开云, 057 马德拉韦, 058 圣克鲁斯,
  059 圣约鲁吉, 060 毕绍, 061 罗安达, 062 阿尔金岛, 063 巴得斯特, 064 廷巴克图,
  065 阿必尚, 066 索法拉, 067 马林迪, 068 摩加迪休, 069 蒙巴萨, 070 莫三比克,
  071 刻里马纳, 072 亚丁, 073 根布龙, 074 马沙华, 076 巴斯拉, 077 麦加.

Usage:
  blender --background --python tools/blender_bake_batch6_bespoke.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_regional_ports as rp
import blender_bake_iconic_ports as ip
import blender_bake_batch1_bespoke as b1
import blender_bake_batch2_bespoke as b2
import blender_bake_batch3_bespoke as b3


def mats_b6():
    m = b2.mats_b2()
    m["dark_stone"] = rp.make_tex_mat("DarkStone", "mt_drystone_real.png", tint=(0.44, 0.42, 0.40), sat=0.18, val=0.72)
    m["thatch"] = rp.make_tex_mat("Thatch", "mt_ochre_real.png", tint=(0.82, 0.68, 0.42), sat=0.62, val=0.88)
    m["kaaba"] = rp.make_tex_mat("Kaaba", "mt_drystone_real.png", tint=(0.14, 0.14, 0.16), sat=0.10, val=0.52)
    return m


def _setup(region: str):
    rp.clear_scene()
    if region == "islamic":
        rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    else:
        rp.setup_cycles(sun_col=(1.0, 0.92, 0.76), sky_col=(0.64, 0.74, 0.84))
    m = mats_b6()
    ground = m["sand"] if region == "islamic" else m["grass"]
    objs = rp.add_terrain_and_pier(ground, m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    if region == "islamic":
        b1.add_islamic_aux_house(objs, "h0", (2.32, 0.65, rp.hill_height(2.32, 0.65) - 0.16), -0.18, 1.14, 0.86, 0.80, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.88, m["fol"], m["trim"])
    else:
        b3.add_adobe_aux_house(objs, "h0", (2.35, 0.68, rp.hill_height(2.35, 0.68) - 0.14), -0.18, 1.12, 0.86, 0.76, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.95, m["fol"], m["trim"])
    return objs, m


def build_053():
    objs, m = _setup("adobe"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (2.15, 1.85, 2.05), (ox - 0.58, oy + 0.35, bz + 1.02), m["white_wall"]))
    objs += rp.add_pitched_house("ch", (ox + 0.72, oy - 0.45, bz + 0.05), 0.0, 1.28, 1.05, 0.92, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_box("bt", (0.52, 0.52, 2.15), (ox + 1.28, oy - 0.32, bz + 1.08), m["white_wall"]))
    objs.append(b3.add_round_dome("bd", 0.26, (ox + 1.28, oy - 0.32, bz + 2.16), m["stone"], stretch_z=0.85, segs=12))
    b1.export_named(objs, "port_053.glb")


def build_054():
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.55, 1.38), (ox, oy, bz + 0.68), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox, oy - 1.30, bz + 0.42), m["door"]))
    for tx, ty in [(ox - 1.58, oy - 1.18), (ox + 1.58, oy - 1.18), (ox - 1.58, oy + 1.18), (ox + 1.58, oy + 1.18)]:
        objs.append(rp.add_cyl(f"g_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.64, 12, (tx, ty, bz + 1.54), m["stone"]))
        objs.append(b3.add_round_dome(f"c_{tx:.1f}_{ty:.1f}", 0.26, (tx, ty, bz + 1.86), m["stone"], stretch_z=0.72, segs=14))
    objs.append(rp.add_box("kp", (0.98, 0.98, 2.25), (ox, oy + 0.25, bz + 2.02), m["ochre_brick"]))
    objs.append(b1.add_hipped_roof("kr", 1.12, 1.12, 0.56, (ox, oy + 0.25, bz + 3.14), m["roof_red"]))
    b1.export_named(objs, "port_054.glb")


def build_055():
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("t1", (3.25, 2.35, 1.05), (ox, oy, bz + 0.52), m["stone"]))
    objs.append(rp.add_box("t2", (2.45, 1.65, 1.05), (ox + 0.25, oy + 0.35, bz + 1.55), m["stone"]))
    objs += rp.add_pitched_house("gh", (ox + 0.05, oy + 0.38, bz + 2.04), 0.0, 1.15, 0.82, 0.56, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_cyl("lh", 0.36, 0.28, 1.98, 10, (ox + 1.05, oy + 0.45, bz + 2.95), m["white_wall"]))
    objs.append(rp.add_cyl("lg", 0.22, 0.22, 0.36, 10, (ox + 1.05, oy + 0.45, bz + 4.10), m["lantern"]))
    objs.append(b3.add_round_dome("ld", 0.26, (ox + 1.05, oy + 0.45, bz + 4.28), m["stone"], stretch_z=0.78, segs=14))
    b1.export_named(objs, "port_055.glb")


def build_056():
    objs, m = _setup("adobe"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.45, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.05, 2.25, 1.48), (ox, oy, bz + 0.74), m["drystone"]))
    objs.append(rp.add_cyl("bt", 0.28, 0.26, 0.74, 12, (ox + 1.45, oy - 1.05, bz + 1.66), m["stone"]))
    objs.append(b3.add_round_dome("bc", 0.30, (ox + 1.45, oy - 1.05, bz + 2.02), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("gh", (ox - 0.35, oy + 0.22, bz + 1.44), 0.0, 1.42, 0.98, 0.84, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_056.glb")


def build_057():
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.35, 1.28), (ox, oy, bz + 0.64), m["white_wall"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox - 0.35, oy - 1.19, bz + 0.42), m["door"]))
    objs.append(rp.add_box("pal", (2.65, 1.38, 1.55), (ox - 0.15, oy + 0.28, bz + 1.72), m["white_wall"]))
    ip.add_windows_on_box(objs, "pw", ox - 0.15, oy + 0.28, bz + 1.45, 2.65, 1.38, 0.85, 2, 3, m["trim"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("pr", 2.78, 1.50, 0.68, (ox - 0.15, oy + 0.28, bz + 2.50), m["roof_red"]))
    objs.append(rp.add_box("tw", (0.86, 0.86, 2.65), (ox + 1.18, oy + 0.45, bz + 2.15), m["white_wall"]))
    objs.append(b3.add_round_dome("td", 0.38, (ox + 1.18, oy + 0.45, bz + 3.48), m["roof_red"], stretch_z=0.82, segs=14))
    b1.export_named(objs, "port_057.glb")


def build_058():
    """Torre de San Cristóbal: stout dark-basalt round crenellated cannon tower!"""
    objs, m = _setup("adobe"); ox, oy = -0.82, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 2.85, m["dark_stone"], 1.55)
    objs.append(rp.add_cyl("tw", 1.38, 1.24, 2.35, 20, (ox, oy, bz + 1.18), m["dark_stone"]))
    objs.append(rp.add_cyl("tc", 1.42, 1.42, 0.24, 20, (ox, oy, bz + 2.40), m["dark_stone"]))
    objs.append(rp.add_box("door", (0.58, 0.08, 0.86), (ox, oy - 1.30, bz + 0.46), m["door"]))
    for ai in range(12):
        ang = ai * (math.pi * 2.0 / 12.0)
        objs.append(rp.add_box(f"m_{ai}", (0.24, 0.22, 0.26), (ox + math.cos(ang) * 1.22, oy + math.sin(ang) * 1.22, bz + 2.66), m["dark_stone"], rot=(0, 0, ang)))
    b1.export_named(objs, "port_058.glb")


def build_059():
    """Elmina Castle: bright white-cream coastal fortress w/ square central keep."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.45, 2.55, 1.42), (ox, oy, bz + 0.70), m["white_wall"]))
    objs.append(rp.add_box("door", (0.58, 0.08, 0.84), (ox, oy - 1.30, bz + 0.44), m["door"]))
    objs.append(rp.add_box("keep", (1.28, 1.28, 2.58), (ox - 0.52, oy + 0.35, bz + 1.88), m["white_wall"]))
    ip.add_windows_on_box(objs, "kw", ox - 0.52, oy + 0.35, bz + 1.98, 1.28, 1.28, 0.85, 1, 2, m["trim"], m["glass"], m["sill"])
    objs += rp.add_pitched_house("w1", (ox + 0.65, oy + 0.22, bz + 1.38), 0.0, 1.38, 0.88, 0.62, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_059.glb")


def build_060():
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.45, 1.28), (ox, oy, bz + 0.64), m["stone"]))
    objs.append(rp.add_box("door", (0.58, 0.08, 0.82), (ox, oy - 1.25, bz + 0.44), m["door"]))
    for tx, ty in [(ox - 1.58, oy - 1.15), (ox + 1.58, oy - 1.15), (ox - 1.58, oy + 1.15), (ox + 1.58, oy + 1.15)]:
        objs.append(rp.add_cyl(f"g_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.62, 12, (tx, ty, bz + 1.48), m["stone"]))
        objs.append(b3.add_round_dome(f"c_{tx:.1f}_{ty:.1f}", 0.26, (tx, ty, bz + 1.78), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("s1", (ox - 0.65, oy + 0.15, bz + 1.24), 0.0, 1.18, 0.82, 0.56, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_pitched_house("s2", (ox + 0.65, oy + 0.15, bz + 1.24), 0.0, 1.18, 0.82, 0.56, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_060.glb")


def build_061():
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.55, 1.38), (ox, oy, bz + 0.68), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.80), (ox, oy - 1.30, bz + 0.42), m["door"]))
    objs += rp.add_pitched_house("ch", (ox, oy + 0.18, bz + 1.34), 0.0, 1.62, 0.96, 0.72, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_box("bt", (0.48, 0.48, 1.28), (ox + 0.62, oy + 0.18, bz + 2.28), m["white_wall"]))
    objs.append(rp.add_cyl("cv", 0.03, 0.02, 0.40, 6, (ox + 0.62, oy + 0.18, bz + 3.08), m["gold"]))
    b1.export_named(objs, "port_061.glb")


def build_062():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.25, 2.45, 1.28), (ox, oy, bz + 0.64), m["ochre_brick"]))
    objs.append(rp.add_box("tw", (0.98, 0.98, 2.45), (ox - 1.15, oy + 0.48, bz + 1.48), m["ochre_brick"]))
    objs.append(b1.add_hipped_roof("tr", 1.12, 1.12, 0.46, (ox - 1.15, oy + 0.48, bz + 2.70), m["stone"]))
    b1.export_named(objs, "port_062.glb")


def build_063():
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.25, 2.35, 1.22), (ox, oy, bz + 0.60), m["red_brick"]))
    objs.append(rp.add_cyl("bt", 0.28, 0.26, 0.72, 12, (ox + 1.55, oy - 1.08, bz + 1.42), m["stone"]))
    objs.append(b3.add_round_dome("bc", 0.30, (ox + 1.55, oy - 1.08, bz + 1.78), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("sh", (ox - 0.55, oy + 0.28, bz + 1.18), 0.0, 1.42, 0.92, 0.62, m["white_wall"], m["thatch"], m["trim"], m["glass"], corrugated=False)
    b1.export_named(objs, "port_063.glb")


def build_064():
    """Great Mosque of Djenné (Timbuktu): iconic mud-brick tapered towers w/ protruding wooden toron beams!"""
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("body", (3.25, 2.35, 1.85), (ox, oy, bz + 0.92), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.58, 0.08, 0.92), (ox, oy - 1.20, bz + 0.48), m["door"]))
    # 3 iconic tapered mud-brick minaret towers w/ protruding wooden toron beams!
    for tx, th in [(ox - 1.12, 2.65), (ox, 3.55), (ox + 1.12, 2.65)]:
        objs.append(rp.add_cyl(f"mt_{tx:.2f}", 0.56, 0.28, th, 4, (tx, oy - 0.85, bz + th * 0.5), m["ochre_brick"], rot=(0, 0, math.pi / 4)))
        for zi in range(4):
            objs.append(rp.add_box(f"tr_{tx:.2f}_{zi}", (0.72, 0.06, 0.06), (tx, oy - 1.18, bz + 0.95 + zi * 0.52), m["trim"]))
    b1.export_named(objs, "port_064.glb")


def build_065():
    """Abidjan: conical thatched-roof clay village huts inside low ochre mud compound!"""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.55)
    objs.append(rp.add_box("wall", (3.25, 2.45, 0.88), (ox, oy, bz + 0.44), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.56, 0.08, 0.72), (ox - 0.15, oy - 1.24, bz + 0.38), m["door"]))
    for i, (hx, hy, hr) in enumerate([(-0.82, 0.25, 0.68), (0.58, 0.32, 0.76), (0.18, -0.35, 0.52)]):
        objs.append(rp.add_cyl(f"hw_{i}", hr, hr, 1.05, 16, (ox + hx, oy + hy, bz + 0.96), m["ochre_brick"]))
        objs.append(rp.add_cyl(f"hr_{i}", hr + 0.28, 0.06, 0.96, 16, (ox + hx, oy + hy, bz + 1.94), m["thatch"]))
    b1.export_named(objs, "port_065.glb")


def build_066():
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.25, 2.45, 1.32), (ox, oy, bz + 0.66), m["stone"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox, oy - 1.25, bz + 0.42), m["door"]))
    for tx, ty in [(ox - 1.55, oy - 1.15), (ox + 1.55, oy - 1.15), (ox - 1.55, oy + 1.15), (ox + 1.55, oy + 1.15)]:
        objs.append(rp.add_box(f"t_{tx:.1f}_{ty:.1f}", (0.62, 0.62, 1.85), (tx, ty, bz + 0.92), m["stone"]))
    objs += rp.add_pitched_house("in", (ox - 0.35, oy + 0.25, bz + 1.28), 0.0, 1.35, 0.88, 0.62, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_066.glb")


def build_067():
    """Malindi: Vasco da Gama white stone cross pillar beside small thatched stone chapel!"""
    objs, m = _setup("adobe"); ox, oy = -0.82, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.15, m["drystone"], 1.55)
    objs.append(rp.add_cyl("p1", 0.72, 0.42, 1.55, 8, (ox - 0.82, oy, bz + 0.78), m["white_wall"]))
    objs.append(rp.add_cyl("p2", 0.34, 0.24, 1.48, 8, (ox - 0.82, oy, bz + 2.28), m["white_wall"]))
    objs.append(rp.add_cyl("cv", 0.06, 0.05, 0.78, 6, (ox - 0.82, oy, bz + 3.38), m["stone"]))
    objs.append(rp.add_box("ch", (0.52, 0.10, 0.12), (ox - 0.82, oy, bz + 3.48), m["stone"]))
    objs += rp.add_pitched_house("chap", (ox + 0.78, oy, bz + 0.05), 0.0, 1.42, 1.15, 0.86, m["white_wall"], m["thatch"], m["trim"], m["glass"], corrugated=False)
    b1.export_named(objs, "port_067.glb")


def build_068():
    objs, m = _setup("islamic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.05, 2.45, m["drystone"], 1.60)
    objs.append(rp.add_box("hall", (2.65, 2.05, 1.38), (ox, oy, bz + 0.68), m["white_wall"]))
    objs.append(rp.add_box("door", (0.52, 0.08, 0.82), (ox + 0.42, oy - 1.04, bz + 0.44), m["door"]))
    rp.add_islamic_dome_assembly(objs, "dm", 0.68, (ox + 0.42, oy + 0.12, bz + 1.38), m["white_wall"], m["stone"], m["glass"], m["gold"])
    objs.append(rp.add_cyl("mn", 0.38, 0.32, 3.85, 14, (ox - 0.92, oy + 0.15, bz + 2.15), m["white_wall"]))
    objs.append(rp.add_dome("md", 0.34, (ox - 0.92, oy + 0.15, bz + 4.10), m["white_wall"], stretch_z=0.95, segs=12))
    b1.export_named(objs, "port_068.glb")


def build_069():
    """Fort Jesus (Mombasa): reddish coral-stone bastion fort w/ white triumphal gate & garitas."""
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.45, 2.55, 1.48), (ox, oy, bz + 0.74), m["red_brick"]))
    objs.append(rp.add_box("gate", (0.98, 0.34, 1.56), (ox, oy - 1.29, bz + 0.78), m["white_wall"]))
    objs.append(rp.add_box("door", (0.52, 0.08, 0.82), (ox, oy - 1.48, bz + 0.44), m["door"]))
    for tx, ty in [(ox - 1.62, oy - 1.18), (ox + 1.62, oy - 1.18)]:
        objs.append(rp.add_cyl(f"g_{tx:.1f}", 0.28, 0.26, 0.72, 12, (tx, ty, bz + 1.62), m["stone"]))
        objs.append(b3.add_round_dome(f"c_{tx:.1f}", 0.30, (tx, ty, bz + 1.98), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("in", (ox - 0.15, oy + 0.32, bz + 1.42), 0.0, 1.75, 0.96, 0.68, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_069.glb")


def build_070():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.45, 2.55, 1.42), (ox, oy, bz + 0.70), m["white_wall"]))
    objs.append(rp.add_box("door", (0.56, 0.08, 0.82), (ox, oy - 1.30, bz + 0.44), m["door"]))
    objs += rp.add_pitched_house("ch", (ox, oy + 0.32, bz + 1.38), 0.0, 1.58, 0.96, 0.72, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_070.glb")


def build_071():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.35, m["drystone"], 1.60)
    objs.append(rp.add_box("ch", (2.88, 1.95, 1.38), (ox, oy, bz + 0.68), m["white_wall"]))
    objs.append(rp.add_box("door", (0.52, 0.08, 0.78), (ox, oy - 1.00, bz + 0.42), m["door"]))
    ip.add_windows_on_box(objs, "cw", ox, oy, bz + 0.45, 2.88, 1.95, 0.65, 1, 3, m["trim"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("rf", 3.02, 2.08, 0.86, (ox, oy, bz + 1.38), m["roof_red"]))
    objs.append(rp.add_box("bg", (0.64, 0.36, 0.68), (ox + 0.25, oy - 0.52, bz + 2.15), m["white_wall"]))
    b1.export_named(objs, "port_071.glb")


def build_072():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["dark_stone"], 1.70)
    objs.append(rp.add_box("rock", (3.25, 2.45, 1.38), (ox, oy, bz + 0.68), m["dark_stone"]))
    objs.append(rp.add_cyl("rb", 0.92, 0.86, 1.68, 16, (ox + 0.95, oy - 0.52, bz + 1.52), m["stone"]))
    objs.append(rp.add_box("kp", (1.28, 1.18, 2.25), (ox - 0.35, oy + 0.35, bz + 2.22), m["stone"]))
    ip.add_windows_on_box(objs, "kw", ox - 0.35, oy + 0.35, bz + 2.25, 1.28, 1.18, 0.72, 1, 2, m["trim"], m["glass"], m["sill"])
    b1.export_named(objs, "port_072.glb")


def build_073():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.45, 2.55, 1.38), (ox, oy, bz + 0.68), m["red_brick"]))
    objs.append(rp.add_box("gate", (0.98, 0.36, 1.52), (ox, oy - 1.29, bz + 0.76), m["stone"]))
    objs.append(rp.add_box("door", (0.52, 0.08, 0.80), (ox, oy - 1.48, bz + 0.44), m["door"]))
    objs.append(rp.add_box("wt", (0.96, 0.96, 2.25), (ox + 0.92, oy + 0.48, bz + 1.98), m["ochre_brick"]))
    rp.add_islamic_dome_assembly(objs, "wd", 0.44, (ox + 0.92, oy + 0.48, bz + 3.12), m["stone"], m["ochre_brick"], m["glass"], m["gold"])
    b1.export_named(objs, "port_073.glb")


def build_074():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("hall", (3.15, 2.25, 1.48), (ox, oy, bz + 0.74), m["white_wall"]))
    objs.append(rp.add_box("porch", (1.38, 0.72, 1.25), (ox + 0.72, oy - 1.28, bz + 0.64), m["wood"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.82), (ox - 0.55, oy - 1.15, bz + 0.44), m["door"]))
    rp.add_islamic_dome_assembly(objs, "dm", 0.64, (ox - 0.35, oy + 0.25, bz + 1.48), m["white_wall"], m["stone"], m["glass"], m["gold"])
    objs.append(rp.add_cyl("mn", 0.26, 0.22, 3.65, 12, (ox + 1.12, oy + 0.55, bz + 2.55), m["white_wall"]))
    objs.append(rp.add_dome("md", 0.26, (ox + 1.12, oy + 0.55, bz + 4.38), m["white_wall"], stretch_z=0.95, segs=12))
    b1.export_named(objs, "port_074.glb")


def build_076():
    """Basra: ochre courtyard house w/ dark-wood overhanging shanasheel bay balconies & palm!"""
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("body", (3.15, 2.45, 2.05), (ox, oy, bz + 1.02), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.86), (ox - 0.45, oy - 1.25, bz + 0.46), m["door"]))
    # Overhanging dark-wood shanasheel bay balconies!
    objs.append(rp.add_box("sh1", (1.38, 0.52, 0.96), (ox + 0.62, oy - 1.38, bz + 1.56), m["wood"]))
    objs.append(rp.add_box("sh2", (0.52, 1.38, 0.96), (ox - 1.68, oy - 0.15, bz + 1.56), m["wood"]))
    ip.add_windows_on_box(objs, "sw", ox, oy, bz + 0.65, 3.15, 2.45, 0.72, 1, 2, m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("pin", (ox + 0.35, oy + 0.25, bz + 1.98), 1.85, m["fol"], m["trim"])
    b1.export_named(objs, "port_076.glb")


def build_077():
    """Masjid al-Haram (Mecca): vast white arcade courtyard w/ black-and-gold Kaaba + slate domes + 4 minarets!"""
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.85, 3.25, m["drystone"], 1.65)
    objs.append(rp.add_box("floor", (3.65, 3.05, 0.24), (ox, oy, bz + 0.12), m["marble"]))
    # Iconic black-and-gold Kaaba at center of courtyard
    objs.append(rp.add_box("kaaba", (0.92, 0.92, 1.05), (ox, oy, bz + 0.76), m["kaaba"]))
    objs.append(rp.add_box("kband", (0.95, 0.95, 0.12), (ox, oy, bz + 1.05), m["gold"]))
    # Surrounding colonnade arcade walls w/ slate domes
    for wx, wy, sx, sy in [(0, -1.35, 3.55, 0.34), (0, 1.35, 3.55, 0.34), (-1.62, 0, 0.34, 2.85), (1.62, 0, 0.34, 2.85)]:
        objs.append(rp.add_box(f"cw_{wx:.1f}_{wy:.1f}", (sx, sy, 0.88), (ox + wx, oy + wy, bz + 0.56), m["white_wall"]))
    # Rear elevated prayer dome
    rp.add_islamic_dome_assembly(objs, "md", 0.72, (ox, oy + 1.15, bz + 1.08), m["dome_slate"], m["white_wall"], m["glass"], m["gold"])
    # 4 slender Ottoman minarets at the courtyard corners
    for mx, my in [(ox - 1.62, oy - 1.35), (ox + 1.62, oy - 1.35), (ox - 1.62, oy + 1.35), (ox + 1.62, oy + 1.35)]:
        objs.append(rp.add_cyl(f"mn_{mx:.1f}_{my:.1f}", 0.16, 0.13, 3.65, 10, (mx, my, bz + 2.02), m["white_wall"]))
        objs.append(rp.add_cyl(f"mc_{mx:.1f}_{my:.1f}", 0.15, 0.02, 0.82, 10, (mx, my, bz + 4.22), m["dome_slate"]))
        objs.append(rp.add_cyl(f"mf_{mx:.1f}_{my:.1f}", 0.024, 0.008, 0.36, 8, (mx, my, bz + 4.78), m["gold"]))
    b1.export_named(objs, "port_077.glb")


if __name__ == "__main__":
    for fn in (
        build_053, build_054, build_055, build_056, build_057, build_058,
        build_059, build_060, build_061, build_062, build_063, build_064,
        build_065, build_066, build_067, build_068, build_069, build_070,
        build_071, build_072, build_073, build_074, build_076, build_077,
    ):
        print(f"=== Bespoke Batch 6: {fn.__name__} ===")
        fn()
    print("[DONE] Batch 6 (24 ports) baked!")
