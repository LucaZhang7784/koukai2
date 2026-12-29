"""Batch 4 (10 bespoke ports — modeled 1:1 from REAL web/assets/art/port_landmarks/port_XXX.png!):
  11 锡腊库扎 -> port_011.glb (Castello Maniace bastion fort + 4 round bartizans, bld_style_0)
  14 拉古扎   -> port_014.glb (Dubrovnik curved bastion drum fort, bld_style_0)
  17 萨罗尼加 -> port_017.glb (White Tower stout crenellated cylinder, bld_style_0)
  20 贝鲁特   -> port_020.glb (Ottoman mosque w/ arcade porch, patina dome & minaret, bld_style_2)
  30 布里斯托尔 -> port_030.glb (Red-brick spire Gothic church, bld_style_1)
  31 都柏林   -> port_031.glb (Dublin Castle round keep w/ slate cone + brick gate wall, bld_style_1)
  37 斯德哥尔摩 -> port_037.glb (Tre Kronor round brick keep w/ copper cone + courtyard, bld_style_1)
  38 卢卑克   -> port_038.glb (Holstentor twin fat brick round towers + stepped gate, bld_style_1)
  82 柯钦     -> port_082.glb (St. Francis white Baroque chapel + palms, bld_style_6)
  86 麻六甲   -> port_086.glb (A Famosa ruined plaster-brick arch gate + bell arch, bld_style_6)

Golden standards locked in:
  - Deep subterranean foundation block (ZERO floating!)
  - b3.add_round_dome() for ALL European/Colonial/bartizan domes; rp.add_dome() ONLY for Islamic 020 Beirut
  - Hand-painted leaded windows (mt_window_real) & oak doors (mt_door_real)
  - Strict 7-region auxiliary houses (bld_style_0..6)

Usage:
  blender --background --python tools/blender_bake_batch4_bespoke.py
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


def build_011_syracuse():
    """port_011.png: Castello Maniace square bastion fort w/ 4 smooth-domed bartizans."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    objs += rp.add_pitched_house("h0", (2.35, 0.55, rp.hill_height(2.35, 0.55) - 0.14), -0.18, 1.12, 0.86, 0.80, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.78, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "sy_fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.70)
    objs.append(rp.add_box("sy_fort", (3.45, 2.65, 1.48), (ox, oy, bz + 0.68), m["ochre_brick"]))
    objs.append(rp.add_box("sy_door", (0.56, 0.08, 0.80), (ox, oy - 1.34, bz + 0.44), m["door"]))
    for tx, ty in [(ox - 1.65, oy - 1.25), (ox + 1.65, oy - 1.25), (ox - 1.65, oy + 1.25), (ox + 1.65, oy + 1.25)]:
        objs.append(rp.add_box(f"syt_{tx:.1f}_{ty:.1f}", (0.52, 0.52, 0.72), (tx, ty, bz + 1.62), m["stone"]))
        objs.append(b3.add_round_dome(f"syc_{tx:.1f}_{ty:.1f}", 0.28, (tx, ty, bz + 1.98), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("sy_in1", (ox - 0.65, oy + 0.25, bz + 1.38), 0.0, 1.55, 0.92, 0.62, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_pitched_house("sy_in2", (ox + 0.72, oy - 0.25, bz + 1.38), 0.0, 1.15, 0.82, 0.54, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_011.glb")


def build_014_ragusa():
    """port_014.png: Curved massive coastal drum bastion fort + 2 round bartizans."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    objs += rp.add_pitched_house("h0", (2.35, 0.65, rp.hill_height(2.35, 0.65) - 0.14), -0.18, 1.12, 0.86, 0.80, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.82, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "rg_fnd", ox, oy, bz, 3.25, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_cyl("rg_drum", 1.52, 1.38, 1.72, 20, (ox - 0.22, oy - 0.15, bz + 0.78), m["stone"]))
    objs.append(rp.add_box("rg_wing", (2.15, 1.52, 1.72), (ox + 0.52, oy + 0.35, bz + 0.78), m["stone"]))
    for tx, ty in [(ox - 1.58, oy - 0.28), (ox + 0.85, oy - 0.92)]:
        objs.append(rp.add_cyl(f"rgt_{tx:.1f}", 0.28, 0.26, 0.76, 12, (tx, ty, bz + 1.82), m["stone"]))
        objs.append(b3.add_round_dome(f"rgc_{tx:.1f}", 0.30, (tx, ty, bz + 2.18), m["stone"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("rg_h1", (ox + 0.35, oy + 0.25, bz + 1.60), 0.0, 1.55, 0.96, 0.74, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_014.glb")


def build_017_salonika():
    """port_017.png: White Tower of Thessaloniki — broad stout crenellated stone cylinder w/ square top house."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(1.92, -0.45, 0.14), (2.25, 0.95, -0.22)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.14), rz, 1.15, 0.88, 0.80, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.82, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "sl_fnd", ox, oy, bz, 2.75, 2.75, m["drystone"], 1.55)
    objs.append(rp.add_cyl("sl_t", 1.38, 1.34, 3.05, 24, (ox, oy, bz + 1.52), m["ochre_brick"]))
    objs.append(rp.add_cyl("sl_c", 1.48, 1.48, 0.24, 24, (ox, oy, bz + 3.08), m["stone"]))
    for ai in range(12):
        ang = ai * (math.pi * 2.0 / 12.0)
        objs.append(rp.add_box(f"slm_{ai}", (0.24, 0.24, 0.28), (ox + math.cos(ang) * 1.30, oy + math.sin(ang) * 1.30, bz + 3.34), m["stone"], rot=(0, 0, ang)))
        if ai % 2 == 0:
            objs.append(rp.add_box(f"slw_{ai}", (0.06, 0.20, 0.36), (ox + math.cos(ang) * 1.36, oy + math.sin(ang) * 1.36, bz + 2.15), m["glass"], rot=(0, 0, ang)))
            objs.append(rp.add_box(f"slw2_{ai}", (0.06, 0.20, 0.36), (ox + math.cos(ang) * 1.36, oy + math.sin(ang) * 1.36, bz + 1.15), m["glass"], rot=(0, 0, ang)))
    objs.append(rp.add_box("sl_cap_b", (0.98, 0.98, 0.86), (ox, oy, bz + 3.55), m["ochre_brick"]))
    objs.append(b1.add_hipped_roof("sl_cap_r", 1.12, 1.12, 0.56, (ox, oy, bz + 3.98), m["roof_red"]))
    b1.export_named(objs, "port_017.glb")


def build_020_beirut():
    """port_020.png: Ottoman mosque w/ front colonnade porch, patina pointed dome & tall minaret (ISLAMIC bld_style_2)."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_islamic_aux_house(objs, "h0", (2.25, 0.65, rp.hill_height(2.25, 0.65) - 0.16), -0.18, 1.18, 0.88, 0.82, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.15, -0.1, rp.hill_height(-3.15, -0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.78, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "br_fnd", ox, oy, bz, 3.45, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_box("br_hall", (2.75, 2.25, 1.48), (ox, oy + 0.15, bz + 0.74), m["ochre_brick"]))
    # Front shaded colonnade porch arcade
    objs.append(rp.add_box("br_pr", (2.88, 0.72, 0.24), (ox, oy - 1.18, bz + 1.08), m["roof_red"]))
    for xi in range(5):
        px = ox - 1.16 + xi * 0.58
        objs.append(rp.add_cyl(f"brp_{xi}", 0.08, 0.075, 1.05, 8, (px, oy - 1.44, bz + 0.52), m["stone"]))
    objs.append(rp.add_box("br_door", (0.52, 0.08, 0.82), (ox, oy - 0.99, bz + 0.44), m["door"]))
    ip.add_windows_on_box(objs, "br_hw", ox, oy + 0.15, bz + 0.42, 2.75, 2.25, 0.72, 1, 2, m["sill"], m["glass"], m["sill"])
    # Side small domes + main pointed Ottoman patina dome
    for sx in (-1.05, 1.05):
        objs.append(rp.add_dome(f"br_sd_{sx:.1f}", 0.48, (ox + sx, oy + 0.25, bz + 1.48), m["dome_patina"], stretch_z=0.72, segs=14))
    rp.add_islamic_dome_assembly(objs, "br_dome", 0.96, (ox, oy + 0.25, bz + 1.48), m["dome_patina"], m["stone"], m["glass"], m["gold"])
    # Slender Ottoman minaret on the right
    mx, my = ox + 1.38, oy - 0.25
    objs.append(rp.add_cyl("br_m", 0.20, 0.16, 3.85, 12, (mx, my, bz + 2.42), m["ochre_brick"]))
    objs.append(rp.add_cyl("br_mr", 0.28, 0.28, 0.14, 12, (mx, my, bz + 3.65), m["sill"]))
    objs.append(rp.add_cyl("br_mc", 0.18, 0.02, 0.96, 12, (mx, my, bz + 4.82), m["dome_patina"]))
    objs.append(rp.add_cyl("br_mf", 0.028, 0.008, 0.42, 8, (mx, my, bz + 5.48), m["gold"]))
    b1.export_named(objs, "port_020.glb")


def build_030_bristol():
    """port_030.png: St. Mary Redcliffe — stone slate-roofed nave + tall RED-BRICK spire tower on right!"""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_stepped_gable_house(objs, "h0", (2.32, 0.72, rp.hill_height(2.32, 0.72) - 0.14), -0.18, 1.12, 0.86, 0.98, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.68, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "bs_fnd", ox, oy, bz, 3.25, 2.25, m["drystone"], 1.60)
    objs.append(rp.add_box("bs_nave", (2.45, 1.88, 1.92), (ox - 0.35, oy, bz + 0.96), m["stone"]))
    ip.add_windows_on_box(objs, "bs_nw", ox - 0.35, oy, bz + 0.48, 2.45, 1.88, 1.12, 1, 3, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("bs_rf", 2.58, 2.02, 0.86, (ox - 0.35, oy, bz + 1.92), m["dome_slate"], uv_scale=0.62))
    # Tall right red-brick spire tower!
    tx, ty = ox + 1.05, oy - 0.12
    objs.append(rp.add_box("bs_t1", (1.12, 1.12, 3.45), (tx, ty, bz + 1.72), m["red_brick"]))
    objs.append(rp.add_box("bs_door", (0.44, 0.08, 0.74), (tx, ty - 0.58, bz + 0.42), m["door"]))
    ip.add_windows_on_box(objs, "bs_tw", tx, ty, bz + 1.45, 1.12, 1.12, 1.55, 2, 1, m["marble"], m["glass"], m["sill"])
    objs.append(rp.add_cyl("bs_sp", 0.52, 0.04, 2.15, 8, (tx, ty, bz + 4.52), m["red_brick"]))
    objs.append(rp.add_cyl("bs_cv", 0.03, 0.02, 0.42, 6, (tx, ty, bz + 5.76), m["gold"]))
    objs.append(rp.add_box("bs_ch", (0.24, 0.04, 0.05), (tx, ty, bz + 5.84), m["gold"]))
    b1.export_named(objs, "port_030.glb")


def build_031_dublin():
    """port_031.png: Dublin Castle Record Tower — stout round keep w/ slate cone + red-brick crenellated gate wall."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_stepped_gable_house(objs, "h0", (2.35, 0.68, rp.hill_height(2.35, 0.68) - 0.14), -0.18, 1.12, 0.86, 0.98, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.82, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "db_fnd", ox, oy, bz, 3.45, 2.35, m["drystone"], 1.65)
    objs.append(rp.add_cyl("db_k", 1.18, 1.14, 2.85, 20, (ox - 0.58, oy, bz + 1.42), m["stone"]))
    objs.append(rp.add_cyl("db_kc", 1.28, 1.28, 0.24, 20, (ox - 0.58, oy, bz + 2.90), m["stone"]))
    for ai in range(10):
        ang = ai * (math.pi * 2.0 / 10.0)
        objs.append(rp.add_box(f"dbm_{ai}", (0.22, 0.22, 0.26), (ox - 0.58 + math.cos(ang) * 1.12, oy + math.sin(ang) * 1.12, bz + 3.16), m["stone"], rot=(0, 0, ang)))
        if ai % 2 == 0:
            objs.append(rp.add_box(f"dbw_{ai}", (0.06, 0.18, 0.34), (ox - 0.58 + math.cos(ang) * 1.16, oy + math.sin(ang) * 1.16, bz + 1.85), m["glass"], rot=(0, 0, ang)))
    objs.append(rp.add_cyl("db_rf", 1.18, 0.05, 1.52, 20, (ox - 0.58, oy, bz + 3.72), m["dome_slate"]))
    # Right red-brick crenellated gatehouse wing
    objs.append(rp.add_box("db_w", (1.92, 1.42, 1.62), (ox + 0.92, oy + 0.10, bz + 0.80), m["red_brick"]))
    objs.append(rp.add_box("db_door", (0.56, 0.08, 0.86), (ox + 0.92, oy - 0.62, bz + 0.44), m["door"]))
    objs.append(b1.add_hipped_roof("db_wr", 1.98, 1.48, 0.62, (ox + 0.92, oy + 0.10, bz + 1.62), m["dome_slate"]))
    b1.export_named(objs, "port_031.glb")


def build_037_stockholm():
    """port_037.png: Tre Kronor Castle — stout round red-brick keep w/ green copper cone + walled courtyard."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_stepped_gable_house(objs, "h0", (2.35, 0.68, rp.hill_height(2.35, 0.68) - 0.14), -0.18, 1.12, 0.86, 0.98, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.78, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "st_fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.70)
    objs.append(rp.add_box("st_wall", (3.35, 2.55, 1.25), (ox, oy, bz + 0.62), m["stone"]))
    objs.append(rp.add_box("st_door", (0.52, 0.08, 0.78), (ox + 0.25, oy - 1.29, bz + 0.42), m["door"]))
    for tx, ty in [(ox - 1.62, oy - 1.22), (ox + 1.62, oy - 1.22), (ox - 1.62, oy + 1.22), (ox + 1.62, oy + 1.22)]:
        objs.append(rp.add_box(f"stt_{tx:.1f}_{ty:.1f}", (0.62, 0.62, 1.62), (tx, ty, bz + 0.80), m["stone"]))
        objs.append(rp.add_cyl(f"stc_{tx:.1f}_{ty:.1f}", 0.42, 0.04, 0.56, 4, (tx, ty, bz + 1.88), m["dome_copper"], rot=(0, 0, math.pi / 4)))
    # Central stout round limestone-base / red-brick keep w/ green copper cone!
    objs.append(rp.add_cyl("st_kb", 1.18, 1.14, 1.52, 20, (ox, oy, bz + 1.48), m["stone"]))
    objs.append(rp.add_cyl("st_kr", 1.14, 1.12, 1.48, 20, (ox, oy, bz + 2.96), m["red_brick"]))
    for ai in range(8):
        ang = ai * (math.pi * 2.0 / 8.0)
        objs.append(rp.add_box(f"stw_{ai}", (0.06, 0.18, 0.30), (ox + math.cos(ang) * 1.13, oy + math.sin(ang) * 1.13, bz + 2.96), m["glass"], rot=(0, 0, ang)))
    objs.append(rp.add_cyl("st_cone", 1.24, 0.05, 1.65, 20, (ox, oy, bz + 4.48), m["dome_copper"]))
    objs.append(rp.add_cyl("st_fin", 0.035, 0.015, 0.58, 8, (ox, oy, bz + 5.56), m["gold"]))
    b1.export_named(objs, "port_037.glb")


def build_038_lubeck():
    """port_038.png: Holstentor — twin fat red-brick round towers w/ tall dark-slate cones + stepped-gable central gate."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_stepped_gable_house(objs, "h0", (2.35, 0.72, rp.hill_height(2.35, 0.72) - 0.14), -0.18, 1.12, 0.86, 0.98, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.78, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "lb_fnd", ox, oy, bz, 3.65, 2.05, m["drystone"], 1.65)
    # Central stepped-gable red-brick gatehouse bridging the twin towers
    objs.append(rp.add_box("lb_mid", (1.68, 1.15, 2.35), (ox, oy, bz + 1.18), m["red_brick"]))
    objs.append(rp.add_box("lb_door", (0.72, 0.08, 1.05), (ox, oy - 0.59, bz + 0.54), m["door"]))
    ip.add_windows_on_box(objs, "lb_mw", ox, oy, bz + 1.25, 1.68, 1.15, 0.85, 2, 3, m["sill"], m["glass"], m["sill"])
    for si in range(3):
        objs.append(rp.add_box(f"lb_gs{si}", (1.52 - si * 0.42, 0.36, 0.36), (ox, oy - 0.32, bz + 2.52 + si * 0.34), m["red_brick"]))
    # Twin fat red-brick round towers w/ tall dark-slate conical roofs!
    for tx in (ox - 1.18, ox + 1.18):
        objs.append(rp.add_cyl(f"lbt_{tx:.1f}", 0.92, 0.88, 2.68, 20, (tx, oy, bz + 1.34), m["red_brick"]))
        for ai in range(6):
            ang = ai * (math.pi * 2.0 / 6.0)
            objs.append(rp.add_box(f"lbw_{tx:.1f}_{ai}", (0.06, 0.16, 0.32), (tx + math.cos(ang) * 0.89, oy + math.sin(ang) * 0.89, bz + 1.85), m["glass"], rot=(0, 0, ang)))
        objs.append(rp.add_cyl(f"lbc_{tx:.1f}", 0.98, 0.05, 1.92, 20, (tx, oy, bz + 3.60), m["dome_slate"]))
        objs.append(rp.add_cyl(f"lbf_{tx:.1f}", 0.03, 0.015, 0.52, 8, (tx, oy, bz + 4.80), m["gold"]))
    b1.export_named(objs, "port_038.glb")


def build_082_cochin():
    """port_082.png: St. Francis Church — bright white Baroque stepped chapel w/ terracotta roof & palms (INDIA bld_style_6)."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.92, 0.78), sky_col=(0.64, 0.74, 0.84))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_india_aux_house(objs, "h0", (2.25, 0.65, rp.hill_height(2.25, 0.65) - 0.14), -0.18, 1.15, 0.88, 0.78, m["red_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.10, -0.2, rp.hill_height(-3.10, -0.2) - 0.05), 2.1, m["fol"], m["trim"])
    objs += rp.add_palm("p1", (3.10, 0.1, rp.hill_height(3.10, 0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.78, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "cn_fnd", ox, oy, bz, 2.55, 3.15, m["drystone"], 1.60)
    objs.append(rp.add_box("cn_nave", (2.25, 2.75, 1.68), (ox, oy + 0.18, bz + 0.84), m["white_wall"]))
    ip.add_windows_on_box(objs, "cn_nw", ox, oy + 0.18, bz + 0.42, 2.25, 2.75, 0.88, 1, 2, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("cn_rf", 2.38, 2.88, 0.96, (ox, oy + 0.18, bz + 1.68), m["roof_red"], uv_scale=0.62))
    # Bright white stepped Baroque front facade + cross
    fy = oy - 1.24
    objs.append(rp.add_box("cn_f1", (2.42, 0.36, 2.05), (ox, fy, bz + 1.02), m["white_wall"]))
    objs.append(rp.add_box("cn_f2", (1.42, 0.34, 0.78), (ox, fy, bz + 2.40), m["white_wall"]))
    objs.append(rp.add_box("cn_f3", (0.76, 0.32, 0.56), (ox, fy, bz + 3.04), m["white_wall"]))
    objs.append(rp.add_box("cn_door", (0.54, 0.08, 0.88), (ox, fy - 0.19, bz + 0.48), m["door"]))
    objs.append(rp.add_box("cn_w1", (0.34, 0.06, 0.52), (ox, fy - 0.19, bz + 1.52), m["glass"]))
    objs.append(rp.add_cyl("cn_cv", 0.035, 0.025, 0.46, 6, (ox, fy, bz + 3.55), m["gold"]))
    objs.append(rp.add_box("cn_ch", (0.28, 0.045, 0.055), (ox, fy, bz + 3.62), m["gold"]))
    b1.export_named(objs, "port_082.glb")


def build_086_malacca():
    """port_086.png: A Famosa (圣地亚哥古城门) — weathered white-brick freestanding arch gatehouse + bell-arch."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.92, 0.78), sky_col=(0.64, 0.74, 0.84))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_india_aux_house(objs, "h0", (2.25, 0.65, rp.hill_height(2.25, 0.65) - 0.14), -0.18, 1.15, 0.88, 0.78, m["red_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.10, -0.2, rp.hill_height(-3.10, -0.2) - 0.05), 2.05, m["fol"], m["trim"])
    objs += rp.add_palm("p1", (3.10, 0.1, rp.hill_height(3.10, 0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.78, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "ml_fnd", ox, oy, bz, 3.25, 1.65, m["drystone"], 1.55)
    # Ruined stepped red-brick wing walls
    objs.append(rp.add_box("ml_wl", (1.15, 0.86, 1.48), (ox - 1.25, oy + 0.08, bz + 0.74), m["red_brick"]))
    objs.append(rp.add_box("ml_wr", (0.85, 0.82, 1.18), (ox + 1.18, oy + 0.08, bz + 0.58), m["red_brick"]))
    # Central white-plaster freestanding gatehouse w/ arched oak door & brick cornice
    objs.append(rp.add_box("ml_g", (2.05, 0.92, 2.55), (ox, oy, bz + 1.28), m["white_wall"]))
    objs.append(rp.add_box("ml_c", (2.22, 1.04, 0.14), (ox, oy, bz + 2.58), m["red_brick"]))
    objs.append(rp.add_box("ml_door", (0.82, 0.08, 1.18), (ox, oy - 0.48, bz + 0.62), m["door"]))
    for cx in (-0.72, 0.72):
        objs.append(rp.add_cyl(f"ml_p_{cx:.2f}", 0.09, 0.085, 2.45, 8, (ox + cx, oy - 0.48, bz + 1.24), m["red_brick"]))
    # Little bell-arch gable crowning the gatehouse
    objs.append(rp.add_box("ml_bt", (0.86, 0.62, 0.78), (ox, oy, bz + 3.04), m["white_wall"]))
    objs.append(rp.add_box("ml_bw", (0.34, 0.08, 0.48), (ox, oy - 0.32, bz + 3.02), m["glass"]))
    objs.append(b1.add_hipped_roof("ml_br", 1.02, 0.74, 0.38, (ox, oy, bz + 3.42), m["red_brick"]))
    b1.export_named(objs, "port_086.glb")


if __name__ == "__main__":
    for fn in (
        build_011_syracuse,
        build_014_ragusa,
        build_017_salonika,
        build_020_beirut,
        build_030_bristol,
        build_031_dublin,
        build_037_stockholm,
        build_038_lubeck,
        build_082_cochin,
        build_086_malacca,
    ):
        print(f"=== Bespoke Batch 4: {fn.__name__} ===")
        fn()
    print("[DONE] Batch 4 baked!")
