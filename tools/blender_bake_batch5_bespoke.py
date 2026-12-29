"""Batch 5 (24 bespoke ports — modeled 1:1 from REAL b5_refs_1.png & b5_refs_2.png!):
  012 帕尔巴, 015 干地亚, 021 尼古西亚, 022 的黎波里, 023 卡法, 024 特纳,
  025 特拉比松, 026 休达, 027 波尔多, 028 南特, 036 奥斯陆, 039 格但斯克,
  040 里加, 041 卑尔根, 042 加拉卡斯, 043 喀他基那, 045 马加里塔, 046 巴拿马城,
  047 波鲁特内罗, 048 圣多明尼各, 049 委拉克路斯, 050 牙买加, 051 瓜地马拉, 052 伯南布哥.

Golden standards enforced across ALL 24 ports:
  - Deep subterranean foundation block (ZERO floating buildings!)
  - b3.add_round_dome() for ALL European/Colonial/Byzantine domes; rp.add_dome() ONLY for Islamic 021/022
  - Real hand-painted MOONTOWN textures + leaded windows (mt_window_real) & oak doors (mt_door_real)
  - Strict 7-region auxiliary houses (bld_style_0..6)

Usage:
  blender --background --python tools/blender_bake_batch5_bespoke.py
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


def mats_b5():
    m = b2.mats_b2()
    # Painted Nordic timber facades for Bergen (041) & ochre arch for Guatemala (051)
    m["wood_red"] = rp.make_tex_mat("WoodRed", "mt_limestone_real.png", tint=(0.76, 0.34, 0.28), sat=0.72, val=0.88)
    m["wood_sage"] = rp.make_tex_mat("WoodSage", "mt_limestone_real.png", tint=(0.54, 0.64, 0.50), sat=0.58, val=0.88)
    m["arch_gold"] = rp.make_tex_mat("ArchGold", "mt_limestone_real.png", tint=(1.00, 0.82, 0.44), sat=0.76, val=0.98)
    return m


def _setup(region: str):
    rp.clear_scene()
    if region == "north":
        rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    elif region in ("islamic", "adobe"):
        rp.setup_cycles(sun_col=(1.0, 0.91, 0.74), sky_col=(0.63, 0.72, 0.82))
    else:
        rp.setup_cycles()
    m = mats_b5()
    ground = m["sand"] if region == "islamic" else m["grass"]
    objs = rp.add_terrain_and_pier(ground, m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    if region == "euro":
        objs += rp.add_pitched_house("h0", (2.35, 0.68, rp.hill_height(2.35, 0.68) - 0.14), -0.18, 1.12, 0.86, 0.80, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
        objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])
    elif region == "north":
        b1.add_stepped_gable_house(objs, "h0", (2.35, 0.70, rp.hill_height(2.35, 0.70) - 0.14), -0.18, 1.10, 0.86, 0.98, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])
    elif region == "islamic":
        b1.add_islamic_aux_house(objs, "h0", (2.32, 0.65, rp.hill_height(2.32, 0.65) - 0.16), -0.18, 1.14, 0.86, 0.80, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.88, m["fol"], m["trim"])
    else:  # adobe / New World / Caribbean
        b3.add_adobe_aux_house(objs, "h0", (2.35, 0.68, rp.hill_height(2.35, 0.68) - 0.14), -0.18, 1.12, 0.86, 0.76, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.95, m["fol"], m["trim"])
    return objs, m


def build_012():
    """Castell de Bellver: circular courtyard castle + terracotta ring + 3 turrets + detached taller keep."""
    objs, m = _setup("euro"); ox, oy = -0.82, -0.18; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 3.05, m["drystone"], 1.65)
    objs.append(rp.add_cyl("ring", 1.48, 1.44, 1.45, 24, (ox, oy, bz + 0.72), m["ochre_brick"]))
    objs.append(rp.add_cyl("roof", 1.56, 1.24, 0.34, 24, (ox, oy, bz + 1.54), m["roof_red"]))
    objs.append(rp.add_box("door", (0.48, 0.08, 0.72), (ox, oy - 1.48, bz + 0.40), m["door"]))
    for ang in (0.4, 2.5, 4.6):
        tx, ty = ox + math.cos(ang) * 1.42, oy + math.sin(ang) * 1.42
        objs.append(rp.add_cyl(f"t_{ang:.1f}", 0.36, 0.34, 2.05, 14, (tx, ty, bz + 1.02), m["ochre_brick"]))
    objs.append(rp.add_cyl("keep", 0.50, 0.46, 3.05, 16, (ox + 1.18, oy + 0.92, bz + 1.52), m["ochre_brick"]))
    objs.append(rp.add_cyl("kc", 0.56, 0.56, 0.18, 16, (ox + 1.18, oy + 0.92, bz + 3.08), m["stone"]))
    b1.export_named(objs, "port_012.glb")


def build_015():
    """Koules Fortress: low rectangular Venetian bastion fort w/ arched ports & corner bartizans."""
    objs, m = _setup("euro"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.45, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.48, 2.28, 1.38), (ox, oy, bz + 0.68), m["ochre_brick"]))
    for px in (-0.92, 0.0, 0.92):
        objs.append(rp.add_box(f"p_{px:.1f}", (0.42, 0.08, 0.52), (ox + px, oy - 1.16, bz + 0.44), m["glass"]))
    for tx, ty in [(ox - 1.68, oy - 1.08), (ox + 1.68, oy - 1.08)]:
        objs.append(rp.add_cyl(f"bt_{tx:.1f}", 0.24, 0.22, 0.64, 12, (tx, ty, bz + 1.52), m["stone"]))
        objs.append(b3.add_round_dome(f"bc_{tx:.1f}", 0.26, (tx, ty, bz + 1.84), m["stone"], stretch_z=0.70, segs=14))
    objs.append(rp.add_box("top", (1.28, 0.96, 0.62), (ox + 0.35, oy + 0.15, bz + 1.62), m["stone"]))
    b1.export_named(objs, "port_015.glb")


def build_021():
    """Selimiye Mosque (former St. Sophia Gothic cathedral): Gothic rose-window nave + 2 Ottoman minarets!"""
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.85, m["drystone"], 1.65)
    objs.append(rp.add_box("nave", (2.45, 2.55, 2.08), (ox, oy, bz + 1.04), m["ochre_brick"]))
    objs.append(b1.add_hipped_roof("rf", 2.55, 2.65, 0.72, (ox, oy, bz + 2.08), m["dome_patina"]))
    objs.append(rp.add_box("door", (0.52, 0.08, 0.84), (ox, oy - 1.30, bz + 0.46), m["door"]))
    objs.append(rp.add_cyl("rframe", 0.42, 0.42, 0.05, 24, (ox, oy - 1.29, bz + 1.58), m["sill"], rot=(math.pi * 0.5, 0, 0)))
    objs.append(rp.add_cyl("rose", 0.34, 0.34, 0.06, 24, (ox, oy - 1.30, bz + 1.58), m["rose"], rot=(math.pi * 0.5, 0, 0)))
    for mx in (ox - 1.15, ox + 1.15):
        objs.append(rp.add_cyl(f"mn_{mx:.1f}", 0.22, 0.17, 4.15, 12, (mx, oy - 0.92, bz + 2.65), m["stone"]))
        objs.append(rp.add_cyl(f"mr_{mx:.1f}", 0.29, 0.29, 0.12, 12, (mx, oy - 0.92, bz + 3.85), m["sill"]))
        objs.append(rp.add_cyl(f"mc_{mx:.1f}", 0.19, 0.02, 0.98, 12, (mx, oy - 0.92, bz + 5.18), m["dome_patina"]))
        objs.append(rp.add_cyl(f"mf_{mx:.1f}", 0.028, 0.008, 0.42, 8, (mx, oy - 0.92, bz + 5.84), m["gold"]))
    b1.export_named(objs, "port_021.glb")


def build_022():
    """Red Castle of Tripoli: terracotta-red walled fortress courtyard + inner roofs."""
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.48, 2.58, 1.38), (ox, oy, bz + 0.68), m["red_brick"]))
    objs.append(rp.add_box("door", (0.58, 0.08, 0.82), (ox + 0.18, oy - 1.31, bz + 0.44), m["door"]))
    objs.append(rp.add_box("kt", (0.98, 0.92, 1.98), (ox - 1.15, oy + 0.62, bz + 0.98), m["red_brick"]))
    objs += rp.add_pitched_house("in1", (ox + 0.15, oy + 0.25, bz + 1.32), 0.0, 1.48, 0.92, 0.64, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_022.glb")


def build_023():
    """Caffa Genoese Round Tower: stout battered crenellated stone cylinder w/ thick buttresses."""
    objs, m = _setup("euro"); ox, oy = -0.82, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 2.85, m["drystone"], 1.55)
    objs.append(rp.add_cyl("tw", 1.38, 1.24, 2.65, 20, (ox, oy, bz + 1.32), m["ochre_brick"]))
    objs.append(rp.add_cyl("tc", 1.42, 1.42, 0.24, 20, (ox, oy, bz + 2.68), m["stone"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.82), (ox, oy - 1.30, bz + 0.44), m["door"]))
    for ai in range(12):
        ang = ai * (math.pi * 2.0 / 12.0)
        objs.append(rp.add_box(f"m_{ai}", (0.24, 0.22, 0.28), (ox + math.cos(ang) * 1.22, oy + math.sin(ang) * 1.22, bz + 2.94), m["stone"], rot=(0, 0, ang)))
        if ai % 3 == 0:
            objs.append(rp.add_box(f"b_{ai}", (0.28, 0.44, 1.15), (ox + math.cos(ang) * 1.38, oy + math.sin(ang) * 1.38, bz + 0.56), m["stone"], rot=(0, 0, ang)))
    b1.export_named(objs, "port_023.glb")


def build_024():
    """Tana Watchtower: stone square base + overhanging timber gallery + terracotta pyramid roof."""
    objs, m = _setup("euro"); ox, oy = -0.82, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.15, 2.15, m["drystone"], 1.55)
    objs.append(rp.add_box("base", (1.68, 1.68, 2.15), (ox, oy, bz + 1.08), m["stone"]))
    objs.append(rp.add_box("door", (0.56, 0.08, 0.88), (ox, oy - 0.86, bz + 0.46), m["door"]))
    objs.append(rp.add_box("gal", (2.18, 2.18, 0.96), (ox, oy, bz + 2.62), m["wood"]))
    ip.add_windows_on_box(objs, "gw", ox, oy, bz + 2.32, 2.18, 2.18, 0.52, 1, 2, m["trim"], m["glass"], m["sill"])
    objs.append(rp.add_cyl("rf", 1.72, 0.08, 1.15, 4, (ox, oy, bz + 3.68), m["roof_red"], rot=(0, 0, math.pi / 4)))
    b1.export_named(objs, "port_024.glb")


def build_025():
    """Hagia Sophia of Trebizond: Byzantine stepped stone-brick church + smooth terracotta dome + cross."""
    objs, m = _setup("euro"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.05, 2.65, m["drystone"], 1.60)
    objs.append(rp.add_box("nave", (2.68, 2.18, 1.48), (ox, oy, bz + 0.74), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.48, 0.08, 0.78), (ox, oy - 1.11, bz + 0.42), m["door"]))
    objs.append(b1.add_hipped_roof("rf", 2.78, 2.28, 0.62, (ox, oy, bz + 1.48), m["roof_red"]))
    objs.append(rp.add_cyl("drum", 0.76, 0.74, 0.88, 12, (ox, oy, bz + 2.22), m["ochre_brick"]))
    for ai in range(8):
        ang = ai * (math.pi * 2.0 / 8.0)
        objs.append(rp.add_box(f"dw_{ai}", (0.06, 0.16, 0.34), (ox + math.cos(ang) * 0.75, oy + math.sin(ang) * 0.75, bz + 2.22), m["glass"], rot=(0, 0, ang)))
    objs.append(b3.add_round_dome("dome", 0.80, (ox, oy, bz + 2.64), m["roof_red"], stretch_z=0.82, segs=18))
    objs.append(rp.add_cyl("cv", 0.03, 0.02, 0.48, 6, (ox, oy, bz + 3.52), m["gold"]))
    objs.append(rp.add_box("ch", (0.26, 0.04, 0.05), (ox, oy, bz + 3.60), m["gold"]))
    b1.export_named(objs, "port_025.glb")


def build_026():
    """Ceuta Royal Walls: crenellated sea wall w/ gatehouse tower & left copper-domed round turret."""
    objs, m = _setup("islamic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.68, 1.85, m["drystone"], 1.60)
    objs.append(rp.add_box("wall", (3.52, 1.38, 1.52), (ox, oy, bz + 0.76), m["stone"]))
    for mx in (-1.05, -0.52, 0.0, 0.52, 1.05):
        objs.append(rp.add_box(f"m_{mx:.2f}", (0.22, 0.20, 0.24), (ox + mx, oy - 0.62, bz + 1.62), m["stone"]))
    objs.append(rp.add_box("gt", (1.24, 1.48, 2.25), (ox + 0.82, oy, bz + 1.12), m["stone"]))
    objs.append(rp.add_box("door", (0.58, 0.08, 0.88), (ox + 0.82, oy - 0.76, bz + 0.46), m["door"]))
    objs.append(b1.add_hipped_roof("gr", 1.32, 1.54, 0.56, (ox + 0.82, oy, bz + 2.24), m["roof_red"]))
    objs.append(rp.add_cyl("lt", 0.52, 0.48, 2.15, 14, (ox - 1.52, oy - 0.08, bz + 1.08), m["stone"]))
    objs.append(b3.add_round_dome("lc", 0.42, (ox - 1.52, oy - 0.08, bz + 2.16), m["dome_patina"], stretch_z=0.88, segs=16))
    b1.export_named(objs, "port_026.glb")


def build_027():
    """Porte Cailhau (Bordeaux): fairytale Gothic stone gatehouse w/ twin conical slate caps & central spire."""
    objs, m = _setup("euro"); ox, oy = -0.82, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 1.95, m["drystone"], 1.55)
    objs.append(rp.add_box("mid", (1.92, 1.28, 2.65), (ox, oy, bz + 1.32), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.64, 0.08, 1.02), (ox, oy - 0.66, bz + 0.52), m["door"]))
    ip.add_windows_on_box(objs, "mw", ox, oy, bz + 1.35, 1.92, 1.28, 0.92, 1, 2, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("mr", 2.02, 1.38, 1.05, (ox, oy, bz + 2.64), m["dome_slate"]))
    objs.append(rp.add_cyl("sp", 0.28, 0.03, 1.48, 8, (ox, oy, bz + 4.18), m["dome_slate"]))
    for tx in (ox - 0.98, ox + 0.98):
        objs.append(rp.add_cyl(f"t_{tx:.1f}", 0.44, 0.42, 2.75, 14, (tx, oy, bz + 1.38), m["ochre_brick"]))
        objs.append(rp.add_cyl(f"c_{tx:.1f}", 0.48, 0.04, 1.28, 14, (tx, oy, bz + 3.38), m["dome_slate"]))
    b1.export_named(objs, "port_027.glb")


def build_028():
    """Château des Ducs de Bretagne (Nantes): white-stone courtyard palace w/ slate round corner towers."""
    objs, m = _setup("euro"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("wall", (3.25, 2.25, 1.55), (ox, oy, bz + 0.78), m["white_wall"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.82), (ox, oy - 1.14, bz + 0.44), m["door"]))
    objs.append(rp.add_box("pal", (2.65, 1.12, 1.85), (ox, oy + 0.45, bz + 1.38), m["white_wall"]))
    ip.add_windows_on_box(objs, "pw", ox, oy + 0.45, bz + 1.55, 2.65, 1.12, 0.62, 1, 3, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("pr", 2.75, 1.22, 0.88, (ox, oy + 0.45, bz + 2.30), m["dome_slate"]))
    for tx, ty in [(ox - 1.55, oy - 1.05), (ox + 1.55, oy - 1.05)]:
        objs.append(rp.add_cyl(f"t_{tx:.1f}", 0.56, 0.52, 2.15, 16, (tx, ty, bz + 1.08), m["white_wall"]))
        objs.append(rp.add_cyl(f"c_{tx:.1f}", 0.60, 0.04, 1.15, 16, (tx, ty, bz + 2.72), m["dome_slate"]))
    b1.export_named(objs, "port_028.glb")


def build_036():
    """Akershus Fortress (Oslo): stepped stone citadel w/ slate hall + tall square clock tower."""
    objs, m = _setup("north"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("wall", (3.45, 2.35, 1.38), (ox, oy, bz + 0.68), m["stone"]))
    objs.append(rp.add_box("hall", (2.25, 1.22, 1.62), (ox - 0.35, oy + 0.35, bz + 1.52), m["red_brick"]))
    ip.add_windows_on_box(objs, "hw", ox - 0.35, oy + 0.35, bz + 1.45, 2.25, 1.22, 0.68, 1, 3, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("hr", 2.38, 1.34, 0.82, (ox - 0.35, oy + 0.35, bz + 2.32), m["dome_slate"]))
    tx, ty = ox + 1.08, oy + 0.25
    objs.append(rp.add_box("tw", (0.98, 0.98, 3.15), (tx, ty, bz + 1.58), m["stone"]))
    objs.append(rp.add_box("door", (0.42, 0.08, 0.68), (tx, ty - 0.50, bz + 0.40), m["door"]))
    objs.append(rp.add_cyl("tc", 0.58, 0.05, 1.28, 4, (tx, ty, bz + 3.78), m["dome_slate"], rot=(0, 0, math.pi / 4)))
    b1.export_named(objs, "port_036.glb")


def build_039():
    """Gdańsk Żuraw (Crane Gate): dark-timber overhanging harbor crane between twin red-brick towers!"""
    objs, m = _setup("north"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.05, m["drystone"], 1.60)
    for tx in (ox - 1.05, ox + 1.05):
        objs.append(rp.add_cyl(f"t_{tx:.1f}", 0.72, 0.68, 2.35, 12, (tx, oy, bz + 1.18), m["red_brick"]))
        objs.append(rp.add_cyl(f"c_{tx:.1f}", 0.78, 0.08, 1.08, 12, (tx, oy, bz + 2.88), m["roof_red"]))
    objs.append(rp.add_box("crane", (1.28, 1.48, 3.65), (ox, oy - 0.22, bz + 1.82), m["wood"]))
    objs.append(rp.add_box("door", (0.64, 0.08, 0.96), (ox, oy - 0.98, bz + 0.50), m["door"]))
    objs.append(b1.add_hipped_roof("crf", 1.38, 1.68, 0.86, (ox, oy - 0.22, bz + 3.65), m["roof_red"]))
    b1.export_named(objs, "port_039.glb")


def build_040():
    """St. Peter's Church, Riga: red-brick stepped-gable Gothic church w/ soaring green-copper multi-tier spire!"""
    objs, m = _setup("north"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.15, m["drystone"], 1.60)
    objs.append(rp.add_box("nave", (2.45, 1.82, 1.85), (ox - 0.25, oy, bz + 0.92), m["red_brick"]))
    ip.add_windows_on_box(objs, "nw", ox - 0.25, oy, bz + 0.45, 2.45, 1.82, 1.05, 1, 3, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("rf", 2.55, 1.94, 0.82, (ox - 0.25, oy, bz + 1.85), m["dome_slate"]))
    tx, ty = ox + 1.02, oy
    objs.append(rp.add_box("t1", (1.02, 1.02, 2.95), (tx, ty, bz + 1.48), m["red_brick"]))
    objs.append(rp.add_cyl("g1", 0.48, 0.42, 0.86, 8, (tx, ty, bz + 3.38), m["dome_copper"]))
    objs.append(rp.add_cyl("g2", 0.34, 0.04, 2.25, 8, (tx, ty, bz + 4.92), m["dome_copper"]))
    objs.append(rp.add_cyl("fin", 0.03, 0.015, 0.52, 8, (tx, ty, bz + 6.28), m["gold"]))
    b1.export_named(objs, "port_040.glb")


def build_041():
    """Bryggen Hanseatic Wharf (Bergen): row of 4 colorful wooden gable houses (ochre, red, sage, cream)!"""
    objs, m = _setup("north"); ox, oy = -0.82, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.85, 2.05, m["drystone"], 1.55)
    colors = [m["arch_gold"], m["wood_red"], m["wood_sage"], m["white_wall"]]
    for i, col in enumerate(colors):
        hx = ox - 1.38 + i * 0.92
        objs.append(rp.add_box(f"hb_{i}", (0.86, 1.65, 1.65), (hx, oy, bz + 0.82), col))
        objs.append(rp.add_box(f"hd_{i}", (0.32, 0.08, 0.58), (hx, oy - 0.84, bz + 0.34), m["door"]))
        objs.append(rp.add_box(f"hw_{i}", (0.28, 0.06, 0.38), (hx, oy - 0.84, bz + 1.15), m["glass"]))
        objs.append(b1.add_hipped_roof(f"hr_{i}", 0.90, 1.72, 0.72, (hx, oy, bz + 1.65), m["roof_red"]))
    b1.export_named(objs, "port_041.glb")


def build_042():
    """Caracas Colonial Cathedral: white Baroque church w/ terracotta nave & right domed belltower."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.65, m["drystone"], 1.60)
    objs.append(rp.add_box("nave", (2.25, 2.35, 1.65), (ox - 0.25, oy, bz + 0.82), m["white_wall"]))
    objs.append(b1.add_hipped_roof("rf", 2.38, 2.48, 0.78, (ox - 0.25, oy, bz + 1.65), m["roof_red"]))
    objs.append(rp.add_box("fac", (2.38, 0.36, 2.15), (ox - 0.25, oy - 1.12, bz + 1.08), m["white_wall"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.86), (ox - 0.25, oy - 1.32, bz + 0.46), m["door"]))
    objs.append(rp.add_box("bt", (1.02, 1.02, 2.85), (ox + 1.05, oy - 0.55, bz + 1.42), m["white_wall"]))
    ip.add_windows_on_box(objs, "bw", ox + 1.05, oy - 0.55, bz + 1.85, 1.02, 1.02, 0.68, 1, 1, m["sill"], m["glass"], m["sill"])
    objs.append(b3.add_round_dome("bd", 0.48, (ox + 1.05, oy - 0.55, bz + 2.85), m["roof_red"], stretch_z=0.88, segs=16))
    objs.append(rp.add_cyl("cv", 0.03, 0.02, 0.42, 6, (ox + 1.05, oy - 0.55, bz + 3.45), m["gold"]))
    b1.export_named(objs, "port_042.glb")


def build_043():
    """Castillo San Felipe de Barajas (Cartagena): stepped multi-tier bastion fort w/ top white guardhouse."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.70)
    objs.append(rp.add_box("t1", (3.45, 2.65, 1.08), (ox, oy, bz + 0.54), m["ochre_brick"]))
    objs.append(rp.add_box("t2", (2.65, 1.98, 1.02), (ox, oy + 0.25, bz + 1.56), m["ochre_brick"]))
    objs.append(rp.add_box("t3", (1.68, 1.25, 0.88), (ox + 0.25, oy + 0.42, bz + 2.48), m["stone"]))
    objs.append(rp.add_box("door", (0.56, 0.08, 0.78), (ox - 0.25, oy - 1.35, bz + 0.42), m["door"]))
    objs += rp.add_pitched_house("gh", (ox + 0.25, oy + 0.42, bz + 2.88), 0.0, 1.15, 0.82, 0.58, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_043.glb")


def build_045():
    """Santa Rosa Star Fort (Margarita): square stone bastion fort w/ 4 round garitas & inner hall."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.55, 1.38), (ox, oy, bz + 0.68), m["stone"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox, oy - 1.30, bz + 0.42), m["door"]))
    for tx, ty in [(ox - 1.60, oy - 1.20), (ox + 1.60, oy - 1.20), (ox - 1.60, oy + 1.20), (ox + 1.60, oy + 1.20)]:
        objs.append(rp.add_cyl(f"gt_{tx:.1f}_{ty:.1f}", 0.26, 0.24, 0.68, 12, (tx, ty, bz + 1.56), m["stone"]))
        objs.append(b3.add_round_dome(f"gc_{tx:.1f}_{ty:.1f}", 0.28, (tx, ty, bz + 1.90), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("in", (ox, oy + 0.12, bz + 1.34), 0.0, 1.72, 1.05, 0.68, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_045.glb")


def build_046():
    """Old Panama Cathedral Ruin: tall left square belltower w/ smooth terracotta dome + open ruined arch wall."""
    objs, m = _setup("adobe"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.15, m["drystone"], 1.60)
    objs.append(rp.add_box("bt", (1.28, 1.28, 3.15), (ox - 0.88, oy, bz + 1.58), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.48, 0.08, 0.82), (ox - 0.88, oy - 0.66, bz + 0.44), m["door"]))
    ip.add_windows_on_box(objs, "bw", ox - 0.88, oy, bz + 1.98, 1.28, 1.28, 0.72, 1, 1, m["sill"], m["glass"], m["sill"])
    objs.append(b3.add_round_dome("bd", 0.54, (ox - 0.88, oy, bz + 3.15), m["roof_red"], stretch_z=0.88, segs=16))
    objs.append(rp.add_cyl("cv", 0.03, 0.02, 0.42, 6, (ox - 0.88, oy, bz + 3.82), m["gold"]))
    # Ruined open stone wall piers on right
    for rx, rh in [(0.15, 2.15), (0.88, 1.72), (1.48, 1.25)]:
        objs.append(rp.add_box(f"rp_{rx:.2f}", (0.42, 0.36, rh), (ox + rx, oy + 0.12, bz + rh * 0.5), m["ochre_brick"]))
    objs.append(rp.add_box("rtop", (1.05, 0.36, 0.32), (ox + 0.48, oy + 0.12, bz + 1.98), m["ochre_brick"]))
    b1.export_named(objs, "port_046.glb")


def build_047():
    """Portobelo Battery Fort: low stone coastal gun battery w/ corner bartizan & terracotta guardhouse."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.35, m["drystone"], 1.60)
    objs.append(rp.add_box("fort", (3.35, 2.15, 1.38), (ox, oy, bz + 0.68), m["stone"]))
    for px in (-0.95, 0.0, 0.95):
        objs.append(rp.add_box(f"em_{px:.2f}", (0.42, 0.08, 0.46), (ox + px, oy - 1.10, bz + 0.88), m["glass"]))
    objs.append(rp.add_cyl("bt", 0.32, 0.28, 0.86, 12, (ox + 1.58, oy - 0.98, bz + 1.62), m["stone"]))
    objs.append(b3.add_round_dome("bc", 0.34, (ox + 1.58, oy - 0.98, bz + 2.04), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("gh", (ox - 0.52, oy + 0.22, bz + 1.34), 0.0, 1.38, 0.88, 0.62, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_047.glb")


def build_048():
    """Ozama Tower (Santo Domingo): massive square crenellated stone keep w/ courtyard wall & terracotta wing."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("wall", (3.15, 2.45, 1.35), (ox, oy, bz + 0.68), m["ochre_brick"]))
    objs.append(rp.add_box("keep", (1.68, 1.62, 3.05), (ox + 0.48, oy + 0.22, bz + 1.88), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.80), (ox + 0.48, oy - 0.61, bz + 1.48), m["door"]))
    ip.add_windows_on_box(objs, "kw", ox + 0.48, oy + 0.22, bz + 2.05, 1.68, 1.62, 0.95, 1, 2, m["sill"], m["glass"], m["sill"])
    objs += rp.add_pitched_house("wg", (ox - 0.82, oy - 0.15, bz + 1.32), 0.0, 1.25, 0.86, 0.60, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_048.glb")


def build_049():
    """San Juan de Ulúa (Veracruz): square white-stone sea fort w/ 4 stout corner round bastions + rear watchtower."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.25, 2.45, 1.42), (ox, oy, bz + 0.70), m["white_wall"]))
    for tx, ty in [(ox - 1.55, oy - 1.15), (ox + 1.55, oy - 1.15), (ox - 1.55, oy + 1.15), (ox + 1.55, oy + 1.15)]:
        objs.append(rp.add_cyl(f"b_{tx:.1f}_{ty:.1f}", 0.48, 0.42, 1.62, 14, (tx, ty, bz + 0.80), m["white_wall"]))
    objs.append(rp.add_box("wt", (0.98, 0.98, 2.42), (ox + 0.62, oy + 0.55, bz + 1.98), m["white_wall"]))
    objs.append(b1.add_hipped_roof("wr", 1.12, 1.12, 0.52, (ox + 0.62, oy + 0.55, bz + 3.18), m["roof_red"]))
    b1.export_named(objs, "port_049.glb")


def build_050():
    """Fort Charles (Jamaica): low red-brick bastion fort w/ white gate arch & terracotta barracks."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.35, 2.45, 1.32), (ox, oy, bz + 0.66), m["red_brick"]))
    objs.append(rp.add_box("gate", (0.96, 0.36, 1.48), (ox + 0.25, oy - 1.24, bz + 0.74), m["white_wall"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.82), (ox + 0.25, oy - 1.44, bz + 0.44), m["door"]))
    objs += rp.add_pitched_house("bar", (ox - 0.55, oy + 0.35, bz + 1.28), 0.0, 1.72, 0.96, 0.66, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_050.glb")


def build_051():
    """Santa Catalina Arch (Guatemala): bright yellow colonial archway straddling street w/ bell-arch top!"""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 1.85, m["drystone"], 1.55)
    # Flanking low terracotta-roofed side houses
    for sx in (-1.28, 1.28):
        objs.append(rp.add_box(f"sh_{sx:.1f}", (0.98, 1.15, 1.38), (ox + sx, oy, bz + 0.68), m["arch_gold"]))
        objs.append(rp.add_box(f"sw_{sx:.1f}", (0.30, 0.06, 0.44), (ox + sx, oy - 0.59, bz + 0.76), m["glass"]))
        objs.append(b1.add_hipped_roof(f"sr_{sx:.1f}", 1.08, 1.25, 0.46, (ox + sx, oy, bz + 1.38), m["roof_red"]))
    # Bright golden-ochre central archway + bell-gable crown
    objs.append(rp.add_box("arch_l", (0.48, 0.58, 2.38), (ox - 0.62, oy, bz + 1.18), m["arch_gold"]))
    objs.append(rp.add_box("arch_r", (0.48, 0.58, 2.38), (ox + 0.62, oy, bz + 1.18), m["arch_gold"]))
    objs.append(rp.add_box("arch_t", (1.72, 0.58, 0.88), (ox, oy, bz + 2.04), m["arch_gold"]))
    objs.append(rp.add_box("bell_b", (0.76, 0.44, 0.78), (ox, oy, bz + 2.86), m["arch_gold"]))
    objs.append(rp.add_box("bell_w", (0.32, 0.08, 0.46), (ox, oy - 0.24, bz + 2.82), m["glass"]))
    objs.append(b1.add_hipped_roof("bell_r", 0.88, 0.54, 0.36, (ox, oy, bz + 3.24), m["white_wall"]))
    b1.export_named(objs, "port_051.glb")


def build_052():
    """Fort Orange / Recife: low polygonal stone star fort w/ inner white manor house & mast flagpole."""
    objs, m = _setup("adobe"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("fort", (3.45, 2.55, 1.28), (ox, oy, bz + 0.64), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.54, 0.08, 0.78), (ox + 0.15, oy - 1.30, bz + 0.42), m["door"]))
    for tx, ty in [(ox - 1.62, oy - 1.18), (ox + 1.62, oy - 1.18), (ox - 1.62, oy + 1.18)]:
        objs.append(rp.add_cyl(f"gt_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.64, 12, (tx, ty, bz + 1.48), m["stone"]))
        objs.append(b3.add_round_dome(f"gc_{tx:.1f}_{ty:.1f}", 0.26, (tx, ty, bz + 1.80), m["roof_red"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("mn", (ox - 0.35, oy + 0.18, bz + 1.24), 0.0, 1.62, 0.98, 0.82, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs.append(rp.add_cyl("mast", 0.04, 0.02, 2.65, 6, (ox + 0.92, oy + 0.12, bz + 2.58), m["wood"]))
    b1.export_named(objs, "port_052.glb")


if __name__ == "__main__":
    for fn in (
        build_012, build_015, build_021, build_022, build_023, build_024,
        build_025, build_026, build_027, build_028, build_036, build_039,
        build_040, build_041, build_042, build_043, build_045, build_046,
        build_047, build_048, build_049, build_050, build_051, build_052,
    ):
        print(f"=== Bespoke Batch 5: {fn.__name__} ===")
        fn()
    print("[DONE] Batch 5 (24 ports) baked!")
