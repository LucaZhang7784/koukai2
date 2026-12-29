"""Batch 7 (24 bespoke ports — modeled 1:1 from REAL b7_refs_1.png & b7_refs_2.png!):
  078 卡塔尔, 079 设拉福, 080 马斯开特, 084 安波那, 087 德那第, 088 班达,
  089 德利, 090 帕塞, 091 巽他, 092 科泽科德, 093 邦加, 100 赫努克,
  101 纳尔维, 102 开普敦, 103 贝尔格勒, 104 塔马达夫, 105 狄克孙, 106 旅顺,
  107 来巴求, 108 棉兰老, 109 提克西, 110 北海道, 111 季窿, 112 关岛.

Usage:
  blender --background --python tools/blender_bake_batch7_bespoke.py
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
import blender_bake_batch6_bespoke as b6


def mats_b7():
    m = b6.mats_b6()
    m["snow"] = rp.make_tex_mat("Snow", "mt_limestone_real.png", tint=(0.98, 0.99, 1.04), sat=0.06, val=1.06)
    m["wood_red"] = rp.make_tex_mat("WoodRed", "mt_limestone_real.png", tint=(0.76, 0.34, 0.28), sat=0.72, val=0.88)
    m["arch_gold"] = rp.make_tex_mat("ArchGold", "mt_limestone_real.png", tint=(1.00, 0.82, 0.44), sat=0.76, val=0.98)
    return m


def _setup(region: str):
    rp.clear_scene()
    if region == "arctic":
        rp.setup_cycles(sun_col=(0.92, 0.96, 1.04), sky_col=(0.66, 0.74, 0.86))
    elif region == "islamic":
        rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    else:
        rp.setup_cycles(sun_col=(1.0, 0.92, 0.76), sky_col=(0.64, 0.74, 0.84))
    m = mats_b7()
    ground = m["sand"] if region == "islamic" else (m["snow"] if region == "arctic" else m["grass"])
    objs = rp.add_terrain_and_pier(ground, m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    if region == "islamic":
        b1.add_islamic_aux_house(objs, "h0", (2.32, 0.65, rp.hill_height(2.32, 0.65) - 0.16), -0.18, 1.14, 0.86, 0.80, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.88, m["fol"], m["trim"])
    elif region == "india":
        b1.add_india_aux_house(objs, "h0", (2.32, 0.65, rp.hill_height(2.32, 0.65) - 0.14), -0.18, 1.14, 0.86, 0.78, m["red_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.95, m["fol"], m["trim"])
    elif region == "china":
        b1.add_chinese_aux_house(objs, "h0", (2.32, 0.65, rp.hill_height(2.32, 0.65) - 0.14), -0.18, 1.24, 0.88, 0.78, m["white_wall"], m["roof_dark"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.1, m["fol"], m["trim"])
    elif region == "japan":
        b2.add_japanese_aux_house(objs, "h0", (2.42, 0.72, rp.hill_height(2.42, 0.72) - 0.14), -0.18, 1.15, 0.88, 0.76, m["white_wall"], m["drystone"], m["roof_black"], m["trim"], m["glass"])
        objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.1, m["fol"], m["trim"])
    elif region == "arctic":
        b1.add_stepped_gable_house(objs, "h0", (2.35, 0.70, rp.hill_height(2.35, 0.70) - 0.14), -0.18, 1.08, 0.86, 0.90, m["wood"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.1, m["fol"], m["trim"])
    else:
        b3.add_adobe_aux_house(objs, "h0", (2.35, 0.68, rp.hill_height(2.35, 0.68) - 0.14), -0.18, 1.12, 0.86, 0.76, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.95, m["fol"], m["trim"])
    return objs, m


def build_078():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.15, 2.35, 1.48), (ox, oy, bz + 0.74), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.82), (ox + 0.45, oy - 1.19, bz + 0.44), m["door"]))
    objs.append(rp.add_cyl("lt", 0.78, 0.64, 2.55, 16, (ox - 1.15, oy - 0.35, bz + 1.28), m["ochre_brick"]))
    objs.append(rp.add_box("kt", (0.96, 0.96, 1.98), (ox + 0.98, oy + 0.55, bz + 1.48), m["ochre_brick"]))
    b1.export_named(objs, "port_078.glb")


def build_079():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("hall", (3.05, 2.25, 1.62), (ox, oy, bz + 0.80), m["ochre_brick"]))
    objs.append(rp.add_box("iwan", (1.28, 0.36, 1.98), (ox, oy - 1.15, bz + 0.98), m["dome_patina"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.88), (ox, oy - 1.35, bz + 0.48), m["door"]))
    rp.add_islamic_dome_assembly(objs, "dm", 0.92, (ox, oy + 0.15, bz + 1.62), m["dome_patina"], m["stone"], m["glass"], m["gold"])
    for mx in (ox - 1.32, ox + 1.32):
        objs.append(rp.add_cyl(f"mn_{mx:.1f}", 0.18, 0.15, 3.45, 12, (mx, oy - 0.88, bz + 2.38), m["dome_patina"]))
        objs.append(rp.add_dome(f"md_{mx:.1f}", 0.20, (mx, oy - 0.88, bz + 4.10), m["dome_patina"], stretch_z=1.05, segs=12))
    b1.export_named(objs, "port_079.glb")


def build_080():
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["dark_stone"], 1.70)
    objs.append(rp.add_box("rock", (3.35, 2.35, 1.18), (ox, oy, bz + 0.58), m["dark_stone"]))
    objs.append(rp.add_box("fort", (2.85, 1.85, 1.48), (ox, oy + 0.12, bz + 1.78), m["ochre_brick"]))
    for tx in (ox - 1.25, ox + 1.25):
        objs.append(rp.add_cyl(f"t_{tx:.1f}", 0.48, 0.44, 2.15, 14, (tx, oy, bz + 2.02), m["ochre_brick"]))
    b1.export_named(objs, "port_080.glb")


def build_084():
    objs, m = _setup("india"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.55, 1.38), (ox, oy, bz + 0.68), m["white_wall"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox, oy - 1.30, bz + 0.42), m["door"]))
    for tx, ty in [(ox - 1.58, oy - 1.18), (ox + 1.58, oy - 1.18), (ox - 1.58, oy + 1.18), (ox + 1.58, oy + 1.18)]:
        objs.append(rp.add_cyl(f"g_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.64, 12, (tx, ty, bz + 1.52), m["stone"]))
        objs.append(b3.add_round_dome(f"c_{tx:.1f}_{ty:.1f}", 0.26, (tx, ty, bz + 1.84), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("in", (ox, oy + 0.22, bz + 1.34), 0.0, 1.85, 1.05, 0.62, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_084.glb")


def build_087():
    objs, m = _setup("india"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["dark_stone"], 1.65)
    objs.append(rp.add_box("fort", (3.25, 2.45, 1.35), (ox, oy, bz + 0.68), m["dark_stone"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox, oy - 1.25, bz + 0.42), m["door"]))
    objs += rp.add_pitched_house("kp", (ox, oy + 0.15, bz + 1.32), 0.0, 1.15, 0.96, 0.96, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_087.glb")


def build_088():
    objs, m = _setup("india"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.55, 1.38), (ox, oy, bz + 0.68), m["stone"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox, oy - 1.30, bz + 0.42), m["door"]))
    for tx, ty in [(ox - 1.55, oy - 1.15), (ox + 1.55, oy - 1.15), (ox - 1.55, oy + 1.15), (ox + 1.55, oy + 1.15)]:
        objs.append(rp.add_cyl(f"t_{tx:.1f}_{ty:.1f}", 0.36, 0.32, 1.72, 14, (tx, ty, bz + 0.86), m["stone"]))
        objs.append(b3.add_round_dome(f"c_{tx:.1f}_{ty:.1f}", 0.36, (tx, ty, bz + 1.72), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("kp", (ox, oy + 0.12, bz + 1.34), 0.0, 1.12, 0.96, 0.82, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_088.glb")


def build_089():
    objs, m = _setup("india"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.45, m["drystone"], 1.60)
    objs += rp.add_pitched_house("mn", (ox - 0.38, oy, bz + 0.05), 0.0, 2.25, 1.55, 1.05, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_box("wt", (0.98, 0.98, 2.45), (ox + 1.08, oy + 0.25, bz + 1.22), m["white_wall"]))
    objs.append(b1.add_hipped_roof("wr", 1.18, 1.18, 0.62, (ox + 1.08, oy + 0.25, bz + 2.44), m["roof_red"]))
    b1.export_named(objs, "port_089.glb")


def build_090():
    """Pasai: 3-tier flaring wooden Sumatran/Javanese mosque!"""
    objs, m = _setup("india"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 2.85, m["drystone"], 1.55)
    objs.append(rp.add_box("base", (2.35, 2.35, 1.25), (ox, oy, bz + 0.62), m["wood"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.82), (ox, oy - 1.20, bz + 0.44), m["door"]))
    zc = bz + 1.25
    for i, (w, h) in enumerate([(2.75, 0.72), (2.05, 0.68), (1.35, 0.76)]):
        objs.append(b1.add_hipped_roof(f"r{i}", w, w, h, (ox, oy, zc), m["roof_dark"]))
        zc += h * 0.82
    objs.append(rp.add_cyl("fin", 0.04, 0.015, 0.48, 8, (ox, oy, zc + 0.28), m["gold"]))
    b1.export_named(objs, "port_090.glb")


def build_091():
    """Sunda: Open Javanese Pendopo pavilion w/ sweeping terracotta roof on carved timber pillars."""
    objs, m = _setup("india"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.05, 2.65, m["drystone"], 1.55)
    objs.append(rp.add_box("pl", (2.65, 2.15, 0.56), (ox, oy, bz + 0.28), m["red_brick"]))
    for px in (-0.98, 0.0, 0.98):
        for py in (-0.75, 0.75):
            objs.append(rp.add_cyl(f"p_{px:.1f}_{py:.1f}", 0.075, 0.07, 1.25, 8, (ox + px, oy + py, bz + 1.18), m["wood"]))
    objs.append(b1.add_hipped_roof("rf", 3.15, 2.65, 1.18, (ox, oy, bz + 1.78), m["roof_red"]))
    b1.export_named(objs, "port_091.glb")


def build_092():
    """Calicut: Kerala multi-tier wooden/terracotta carved temple gatehouse (Padippura)!"""
    objs, m = _setup("india"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.25, m["dark_stone"], 1.55)
    objs.append(rp.add_box("wl", (0.85, 1.35, 1.58), (ox - 0.82, oy, bz + 0.78), m["dark_stone"]))
    objs.append(rp.add_box("wr", (0.85, 1.35, 1.58), (ox + 0.82, oy, bz + 0.78), m["dark_stone"]))
    objs.append(rp.add_box("door", (0.72, 0.08, 1.15), (ox, oy - 0.62, bz + 0.58), m["door"]))
    zc = bz + 1.58
    for i, (w, d, h, rm) in enumerate([(2.95, 1.95, 0.58, m["roof_red"]), (2.35, 1.55, 0.56, m["roof_red"]), (1.72, 1.18, 0.62, m["dome_patina"])]):
        objs.append(b1.add_hipped_roof(f"r{i}", w, d, h, (ox, oy, zc), rm))
        zc += h * 0.82
    b1.export_named(objs, "port_092.glb")


def build_093():
    """Bangka: Southeast Asian thatched timber stilt warehouse on stone wharf."""
    objs, m = _setup("india"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.25, m["drystone"], 1.55)
    for px in (-1.25, -0.42, 0.42, 1.25):
        objs.append(rp.add_cyl(f"p_{px:.2f}", 0.09, 0.085, 0.92, 6, (ox + px, oy - 0.78, bz + 0.46), m["trim"]))
    objs += rp.add_pitched_house("wh", (ox, oy, bz + 0.86), 0.0, 2.75, 1.55, 1.12, m["wood"], m["thatch"], m["trim"], m["door"], corrugated=False)
    b1.export_named(objs, "port_093.glb")


def build_100():
    """Hnuuk: Arctic red wooden church w/ white cross & bell turret."""
    objs, m = _setup("arctic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.25, m["drystone"], 1.55)
    objs += rp.add_pitched_house("ch", (ox, oy, bz + 0.05), 0.0, 2.45, 1.65, 1.18, m["wood_red"], m["roof_red"], m["white_wall"], m["glass"], corrugated=True)
    objs.append(rp.add_box("bt", (0.58, 0.58, 1.05), (ox - 0.68, oy, bz + 2.28), m["white_wall"]))
    objs.append(rp.add_cyl("bc", 0.36, 0.04, 0.58, 4, (ox - 0.68, oy, bz + 3.08), m["dome_slate"], rot=(0, 0, math.pi / 4)))
    b1.export_named(objs, "port_100.glb")


def build_101():
    """Narvik: Nordic yellow-ochre timber stilt boathouse w/ dark-slate roof."""
    objs, m = _setup("arctic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.25, m["drystone"], 1.55)
    objs += rp.add_pitched_house("bh", (ox, oy, bz + 0.48), 0.0, 2.55, 1.65, 1.18, m["arch_gold"], m["dome_slate"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_101.glb")


def build_102():
    """Cape Town: Castle of Good Hope pentagonal star fort w/ terracotta inner wing & bell gable."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.45, 2.65, 1.28), (ox, oy, bz + 0.64), m["stone"]))
    objs.append(rp.add_box("gate", (0.98, 0.34, 1.48), (ox, oy - 1.34, bz + 0.74), m["white_wall"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.80), (ox, oy - 1.52, bz + 0.42), m["door"]))
    objs += rp.add_pitched_house("in", (ox, oy + 0.35, bz + 1.24), 0.0, 1.85, 0.96, 0.68, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_box("bt", (0.56, 0.56, 1.28), (ox, oy - 0.15, bz + 1.88), m["white_wall"]))
    objs.append(b3.add_round_dome("bd", 0.30, (ox, oy - 0.15, bz + 2.52), m["dome_slate"], stretch_z=0.82, segs=12))
    b1.export_named(objs, "port_102.glb")


def build_103():
    """Belgrade Kalemegdan Fortress: bastion walls + tall red-brick keep tower."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.45, 1.38), (ox, oy, bz + 0.68), m["stone"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.80), (ox - 0.35, oy - 1.25, bz + 0.42), m["door"]))
    objs.append(rp.add_box("kp", (1.18, 1.18, 2.85), (ox + 0.68, oy + 0.25, bz + 2.12), m["red_brick"]))
    ip.add_windows_on_box(objs, "kw", ox + 0.68, oy + 0.25, bz + 1.98, 1.18, 1.18, 1.15, 2, 1, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("kr", 1.32, 1.32, 0.68, (ox + 0.68, oy + 0.25, bz + 3.54), m["roof_red"]))
    b1.export_named(objs, "port_103.glb")


def build_104():
    """Tamatave: Madagascar timber palisade fort w/ thatched central hall & wooden watchtower."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.60)
    objs.append(rp.add_box("pal", (3.25, 2.35, 1.05), (ox, oy, bz + 0.52), m["wood"]))
    objs.append(rp.add_box("door", (0.56, 0.08, 0.78), (ox, oy - 1.20, bz + 0.42), m["door"]))
    objs += rp.add_pitched_house("hl", (ox - 0.52, oy + 0.15, bz + 1.02), 0.0, 1.48, 1.18, 0.88, m["wood"], m["thatch"], m["trim"], m["glass"], corrugated=False)
    objs.append(rp.add_box("wt", (0.82, 0.82, 2.38), (ox + 0.98, oy + 0.25, bz + 1.62), m["wood"]))
    objs.append(b1.add_hipped_roof("wr", 1.05, 1.05, 0.56, (ox + 0.98, oy + 0.25, bz + 2.80), m["thatch"]))
    b1.export_named(objs, "port_104.glb")


def build_105():
    """Dikson: Arctic octagonal log cabin + tall wooden skeleton beacon lighthouse."""
    objs, m = _setup("arctic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.45, m["drystone"], 1.55)
    objs.append(rp.add_cyl("cab", 0.98, 0.95, 1.15, 8, (ox - 0.78, oy, bz + 0.58), m["wood"]))
    objs.append(rp.add_cyl("cr", 1.12, 0.12, 0.62, 8, (ox - 0.78, oy, bz + 1.45), m["dome_slate"]))
    objs.append(rp.add_cyl("lh", 0.62, 0.30, 3.05, 4, (ox + 0.88, oy, bz + 1.52), m["wood"], rot=(0, 0, math.pi / 4)))
    objs.append(rp.add_cyl("lg", 0.28, 0.28, 0.44, 10, (ox + 0.88, oy, bz + 3.22), m["lantern"]))
    objs.append(b3.add_round_dome("ld", 0.32, (ox + 0.88, oy, bz + 3.44), m["dome_slate"], stretch_z=0.80, segs=12))
    b1.export_named(objs, "port_105.glb")


def build_106():
    """Lüshun: battered grey-stone sea bastion topped by a red-columned Chinese pavilion!"""
    objs, m = _setup("china"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.65, m["drystone"], 1.60)
    objs.append(rp.add_box("bast", (2.65, 2.35, 1.78), (ox, oy, bz + 0.88), m["stone"]))
    objs.append(rp.add_box("door", (0.58, 0.08, 0.86), (ox, oy - 1.20, bz + 0.46), m["door"]))
    for px in (-0.65, 0.65):
        for py in (-0.55, 0.55):
            objs.append(rp.add_cyl(f"p_{px:.1f}_{py:.1f}", 0.075, 0.07, 1.08, 8, (ox + px, oy + py, bz + 2.30), m["red_brick"]))
    objs.append(b1.add_hipped_roof("rf", 2.05, 1.85, 0.82, (ox, oy, bz + 2.84), m["roof_dark"]))
    b1.export_named(objs, "port_106.glb")


def build_107():
    """Leibaoqiao: Pacific thatched stilt hut w/ elevated veranda."""
    objs, m = _setup("india"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.35, m["drystone"], 1.55)
    for px in (-0.98, 0.0, 0.98):
        objs.append(rp.add_cyl(f"p_{px:.1f}", 0.09, 0.085, 0.96, 6, (ox + px, oy - 0.72, bz + 0.48), m["trim"]))
    objs += rp.add_pitched_house("ht", (ox, oy, bz + 0.92), 0.0, 2.25, 1.55, 1.05, m["wood"], m["thatch"], m["trim"], m["door"], corrugated=False)
    b1.export_named(objs, "port_107.glb")


def build_108():
    """Mindanao: low stone Spanish fort w/ corner domed garita & thatched shed."""
    objs, m = _setup("india"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.15, 2.35, 1.32), (ox, oy, bz + 0.66), m["stone"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox - 0.25, oy - 1.20, bz + 0.42), m["door"]))
    objs.append(rp.add_cyl("bt", 0.36, 0.32, 0.96, 12, (ox + 1.48, oy - 1.08, bz + 1.52), m["stone"]))
    objs.append(b3.add_round_dome("bc", 0.38, (ox + 1.48, oy - 1.08, bz + 2.00), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("sh", (ox - 0.35, oy + 0.22, bz + 1.28), 0.0, 1.48, 0.92, 0.62, m["wood"], m["thatch"], m["trim"], m["glass"], corrugated=False)
    b1.export_named(objs, "port_108.glb")


def build_109():
    """Tiksi: Arctic snow-dusted log cabin w/ stone chimney."""
    objs, m = _setup("arctic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.35, m["drystone"], 1.55)
    objs += rp.add_pitched_house("cb", (ox, oy, bz + 0.05), 0.0, 2.45, 1.75, 1.08, m["wood"], m["snow"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_box("ch", (0.48, 0.48, 2.45), (ox + 0.98, oy - 0.35, bz + 1.22), m["drystone"]))
    b1.export_named(objs, "port_109.glb")


def build_110():
    """Hokkaido: white-wall black-tile Japanese 3-tier 天守阁 castle keep on battered 石垣!"""
    objs, m = _setup("japan"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("ish", (2.68, 2.25, 0.96), (ox, oy, bz + 0.48), m["drystone"]))
    zc = bz + 0.96
    for ti, (tw, td, th, rh) in enumerate([(2.28, 1.88, 0.96, 0.56), (1.76, 1.46, 0.86, 0.52), (1.24, 1.04, 0.78, 0.64)]):
        objs.append(rp.add_box(f"b{ti}", (tw, td, th), (ox, oy, zc + th * 0.5), m["white_wall"]))
        ip.add_windows_on_box(objs, f"w{ti}", ox, oy, zc + 0.16, tw, td, th - 0.25, 1, 2 if ti < 2 else 1, m["trim"], m["glass"], m["sill"])
        objs.append(b1.add_hipped_roof(f"r{ti}", tw + 0.72, td + 0.68, rh, (ox, oy, zc + th), m["roof_black"]))
        zc += th + rh * 0.62
    b1.export_named(objs, "port_110.glb")


def build_111():
    """Keelung: Fort San Domingo red-brick bastion fort w/ white triumphal gate & garitas."""
    objs, m = _setup("china"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.45, 1.42), (ox, oy, bz + 0.70), m["red_brick"]))
    objs.append(rp.add_box("gate", (0.98, 0.34, 1.50), (ox, oy - 1.24, bz + 0.75), m["white_wall"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.80), (ox, oy - 1.42, bz + 0.44), m["door"]))
    for tx, ty in [(ox - 1.58, oy - 1.15), (ox + 1.58, oy - 1.15)]:
        objs.append(rp.add_cyl(f"g_{tx:.1f}", 0.26, 0.24, 0.68, 12, (tx, ty, bz + 1.56), m["stone"]))
        objs.append(b3.add_round_dome(f"c_{tx:.1f}", 0.28, (tx, ty, bz + 1.90), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("in", (ox, oy + 0.28, bz + 1.38), 0.0, 1.72, 0.96, 0.68, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_111.glb")


def build_112():
    """Guam: white colonial watchtower w/ terracotta cone + small arched chapel."""
    objs, m = _setup("india"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.35, m["drystone"], 1.60)
    objs.append(rp.add_cyl("tw", 0.78, 0.64, 2.85, 16, (ox - 0.78, oy, bz + 1.42), m["white_wall"]))
    objs.append(rp.add_cyl("tc", 0.84, 0.08, 0.88, 16, (ox - 0.78, oy, bz + 3.28), m["roof_red"]))
    objs += rp.add_pitched_house("ch", (ox + 0.68, oy, bz + 0.05), 0.0, 1.48, 1.15, 0.88, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_cyl("cv", 0.03, 0.02, 0.42, 6, (ox + 0.68, oy - 0.56, bz + 1.88), m["gold"]))
    b1.export_named(objs, "port_112.glb")


if __name__ == "__main__":
    for fn in (
        build_078, build_079, build_080, build_084, build_087, build_088,
        build_089, build_090, build_091, build_092, build_093, build_100,
        build_101, build_102, build_103, build_104, build_105, build_106,
        build_107, build_108, build_109, build_110, build_111, build_112,
    ):
        print(f"=== Bespoke Batch 7: {fn.__name__} ===")
        fn()
    print("[DONE] Batch 7 (24 ports) baked!")
