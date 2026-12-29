"""Batch 2 (10 bespoke ports — modeled 1:1 from REAL web/assets/art/port_landmarks/port_XXX.png!):
  3  巴塞隆纳 -> port_003.glb       (Gothic Twin-Spire Cathedral w/ rose window & slate nave)
  4  阿尔及耳 -> port_004.glb       (Algiers Mosque: central patina dome, courtyard arcade, 2 minarets)
  5  突尼斯   -> port_005.glb       (Zaytuna Walled Courtyard Mosque w/ buttresses & square minaret)
  7  马赛     -> port_007.glb       (Château d'If coastal bastion fort w/ round keep)
  8  热那亚   -> port_008.glb       (Palazzo San Giorgio: red-brick arcade palazzo w/ clock cupola)
  10 那不勒斯 -> port_010.glb       (Castel Nuovo: 4 battered round towers + marble triumphal gate)
  75 开罗     -> port_075_cairo.glb (Citadel of Saladin / Muhammad Ali Mosque, NOT pyramids!)
  94 泉州     -> port_094_quanzhou.glb (Twin 5-tier octagonal stone pagodas 东西塔)
  95 澳门     -> port_095_macao.glb (Ruins of St. Paul's freestanding Baroque facade 大三巴牌坊)
  99 长崎     -> port_099_nagasaki.glb (Japanese 2-story temple gate 楼门 on stone ishigaki)

Reuses ALL Batch 1 v4 golden standards:
  - 100% real hand-painted MOONTOWN textures (mt_limestone_real, mt_dome_real, mt_terracotta_real)
  - Real hand-painted leaded windows (mt_window_real), oak doors (mt_door_real), rose (mt_window_rose_real), clock (mt_clock_real)
  - Automatic [0,1]x[0,1] upright UV fit on every window/door/rose/clock
  - Authentic 7-region auxiliary houses matching bld_style_0..6.png

Usage:
  blender --background --python tools/blender_bake_batch2_bespoke.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_regional_ports as rp
import blender_bake_iconic_ports as ip
import blender_bake_batch1_bespoke as b1


def add_japanese_aux_house(objs, name, loc, rot_z, w, d, h, mat_plaster, mat_stone, mat_roof, mat_trim, mat_glass):
    """bld_style_5 (Japan): crisp white-plaster walls on battered grey stone foundation (石垣) + dark-slate roof."""
    ox, oy, oz = loc
    rm = Matrix.Rotation(rot_z, 4, "Z")

    def place(o, lx, ly, lz, lrot=(0, 0, 0)):
        o.location = Vector((ox, oy, oz)) + (rm @ Vector((lx, ly, lz)))
        o.rotation_euler = (lrot[0], lrot[1], lrot[2] + rot_z)
        objs.append(o)

    # Battered stone foundation plinth (石垣)
    place(rp.add_cyl(f"{name}_ish", max(w, d) * 0.72, max(w, d) * 0.60, 0.56, 4, (0, 0, 0), mat_stone, rot=(0, 0, math.pi / 4)), 0, 0, 0.14)
    objs += rp.add_pitched_house(name, (ox, oy, oz + 0.34), rot_z, w, d, h, mat_plaster, mat_roof, mat_trim, mat_glass, corrugated=True, upturned=True)


def build_003_barcelona():
    """port_003.png: Gothic Twin-Spire Cathedral w/ rose window, slate nave, buttresses & bld_style_0 houses."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(1.78, -0.55, 0.12), (2.25, 0.85, -0.22)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.08), rz, 1.18, 0.90, 0.82, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.78, -0.18
    bz = rp.hill_height(ox, oy)
    # Nave body + slate pitched roof + buttresses
    objs.append(rp.add_box("bc_nave", (2.45, 2.75, 2.15), (ox, oy + 0.25, bz + 1.05), m["ochre_brick"]))
    objs.append(b1.add_hipped_roof("bc_roof", 2.55, 2.85, 0.78, (ox, oy + 0.25, bz + 2.12), m["dome_slate"], uv_scale=0.62))
    for bx in (-1.32, 1.32):
        for by in (-0.35, 0.45, 1.15):
            objs.append(rp.add_box(f"bb_{bx:.1f}_{by:.1f}", (0.26, 0.24, 1.65), (ox + bx, oy + by, bz + 0.82), m["stone"]))
    # Front facade
    fy = oy - 1.15
    fy_face = fy - 0.20
    objs.append(rp.add_box("bc_fac", (2.62, 0.40, 2.85), (ox, fy, bz + 1.40), m["stone"]))
    objs.append(rp.add_box("bc_door", (0.54, 0.05, 0.86), (ox, fy_face - 0.005, bz + 0.48), m["door"], bevel_w=0.002))
    for dx in (-0.84, 0.84):
        objs.append(rp.add_box(f"bc_d_{dx:.1f}", (0.30, 0.05, 0.66), (ox + dx, fy_face - 0.005, bz + 0.38), m["door"], bevel_w=0.002))
        objs.append(rp.add_box(f"bc_w_{dx:.1f}", (0.28, 0.05, 0.72), (ox + dx, fy_face - 0.005, bz + 1.72), m["glass"], bevel_w=0.002))
    # Central stained-glass rose window flush on facade
    objs.append(rp.add_cyl("bc_rf", 0.44, 0.44, 0.05, 24, (ox, fy_face - 0.002, bz + 1.82), m["sill"], rot=(math.pi * 0.5, 0, 0)))
    objs.append(rp.add_cyl("bc_rose", 0.36, 0.36, 0.06, 24, (ox, fy_face - 0.006, bz + 1.82), m["rose"], rot=(math.pi * 0.5, 0, 0)))
    # Central gable + cross
    objs.append(b1.add_hipped_roof("bc_ped", 1.15, 0.44, 0.68, (ox, fy, bz + 2.82), m["stone"]))
    objs.append(rp.add_cyl("bc_cv", 0.035, 0.025, 0.42, 6, (ox, fy, bz + 3.68), m["gold"]))
    objs.append(rp.add_box("bc_ch", (0.24, 0.04, 0.05), (ox, fy, bz + 3.74), m["gold"]))
    # Twin openwork Gothic stone spires!
    for tx in (-0.98, 0.98):
        objs.append(rp.add_box(f"bt_{tx:.1f}", (0.76, 0.76, 3.85), (ox + tx, fy + 0.08, bz + 1.90), m["stone"]))
        ip.add_windows_on_box(objs, f"btw_{tx:.1f}", ox + tx, fy + 0.08, bz + 2.65, 0.76, 0.76, 0.85, 1, 1, m["sill"], m["glass"], m["sill"])
        objs.append(rp.add_cyl(f"bsp_{tx:.1f}", 0.40, 0.04, 1.85, 8, (ox + tx, fy + 0.08, bz + 4.72), m["ochre_brick"]))
        objs.append(rp.add_cyl(f"bcv_{tx:.1f}", 0.03, 0.02, 0.40, 6, (ox + tx, fy + 0.08, bz + 5.78), m["gold"]))
        objs.append(rp.add_box(f"bch_{tx:.1f}", (0.22, 0.04, 0.045), (ox + tx, fy + 0.08, bz + 5.84), m["gold"]))
    b1.export_named(objs, "port_003.glb")


def build_004_algiers():
    """port_004.png: Ketchaoua Mosque — wide stone base, courtyard arcade, blue-patina ribbed dome, 2 square-base minarets."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(1.98, -0.35, 0.14), (2.05, 1.25, -0.18)]):
        b1.add_islamic_aux_house(objs, f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.08), rz, 1.16, 0.88, 0.76, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.1, -0.1, rp.hill_height(-3.1, -0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.80, -0.22
    bz = rp.hill_height(ox, oy)
    objs.append(rp.add_box("ag_base", (3.25, 2.75, 1.15), (ox, oy, bz + 0.55), m["stone"]))
    # Courtyard front wall w/ arched openings + crenellations
    for xi in range(3):
        ax = ox - 0.65 + xi * 0.65
        objs.append(rp.add_box(f"ag_aw{xi}", (0.34, 0.08, 0.56), (ax, oy - 1.38, bz + 0.45), m["glass"]))
    for ci in range(7):
        mx = ox - 1.26 + ci * 0.42
        objs.append(rp.add_box(f"ag_m{ci}", (0.18, 0.12, 0.18), (mx, oy - 1.32, bz + 1.18), m["stone"]))
    # Side terracotta wing roofs (matching port_004.png!)
    objs.append(b1.add_hipped_roof("ag_rl", 0.92, 2.52, 0.38, (ox - 1.32, oy + 0.05, bz + 1.14), m["roof_red"]))
    objs.append(b1.add_hipped_roof("ag_rr", 0.92, 2.52, 0.38, (ox + 1.32, oy + 0.05, bz + 1.14), m["roof_red"]))
    # Central prayer hall & wide ribbed patina dome
    objs.append(rp.add_box("ag_hall", (1.95, 1.82, 1.35), (ox, oy + 0.35, bz + 1.52), m["stone"]))
    ip.add_windows_on_box(objs, "ag_hw", ox, oy + 0.35, bz + 1.25, 1.95, 1.82, 0.65, 1, 3, m["sill"], m["glass"], m["sill"])
    rp.add_islamic_dome_assembly(objs, "ag_dome", 0.92, (ox, oy + 0.35, bz + 2.20), m["dome_patina"], m["stone"], m["glass"], m["gold"])
    # 2 square-base octagonal-lantern minarets
    for mx in (-1.42, 1.42):
        objs.append(rp.add_box(f"ag_mb_{mx:.1f}", (0.56, 0.56, 2.95), (ox + mx, oy - 0.55, bz + 1.45), m["stone"]))
        objs.append(rp.add_box(f"ag_mr_{mx:.1f}", (0.68, 0.68, 0.16), (ox + mx, oy - 0.55, bz + 2.96), m["sill"]))
        objs.append(rp.add_cyl(f"ag_ml_{mx:.1f}", 0.24, 0.24, 0.68, 8, (ox + mx, oy - 0.55, bz + 3.38), m["stone"]))
        objs.append(rp.add_dome(f"ag_md_{mx:.1f}", 0.26, (ox + mx, oy - 0.55, bz + 3.72), m["dome_patina"], stretch_z=1.08, segs=12))
        objs.append(rp.add_cyl(f"ag_mf_{mx:.1f}", 0.025, 0.008, 0.42, 8, (ox + mx, oy - 0.55, bz + 4.18), m["gold"]))
    b1.export_named(objs, "port_004.glb")


def build_005_tunis():
    """port_005.png: Walled courtyard mosque w/ battered buttresses, cream dome & sturdy square minaret."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(1.98, -0.35, 0.12), (1.95, 1.32, -0.20)]):
        b1.add_islamic_aux_house(objs, f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.08), rz, 1.16, 0.88, 0.76, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.1, -0.1, rp.hill_height(-3.1, -0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.78, -0.22
    bz = rp.hill_height(ox, oy)
    # Walled fortress enclosure
    objs.append(rp.add_box("tn_wf", (3.25, 0.34, 1.15), (ox, oy - 1.25, bz + 0.55), m["ochre_brick"]))
    objs.append(rp.add_box("tn_wb", (3.25, 0.38, 1.25), (ox, oy + 1.25, bz + 0.60), m["ochre_brick"]))
    objs.append(rp.add_box("tn_wl", (0.34, 2.75, 1.15), (ox - 1.46, oy, bz + 0.55), m["ochre_brick"]))
    objs.append(rp.add_box("tn_wr", (0.34, 2.75, 1.15), (ox + 1.46, oy, bz + 0.55), m["ochre_brick"]))
    # Courtyard floor + patina roof walks
    objs.append(rp.add_box("tn_fl", (2.65, 2.20, 0.16), (ox, oy, bz + 0.10), m["sand"]))
    objs.append(rp.add_box("tn_rl", (0.42, 2.45, 0.10), (ox - 1.38, oy, bz + 1.16), m["dome_patina"]))
    objs.append(rp.add_box("tn_rb", (3.10, 0.52, 0.10), (ox, oy + 1.16, bz + 1.24), m["dome_patina"]))
    # Entrance gate w/ oak door
    objs.append(rp.add_box("tn_gate", (0.92, 0.42, 1.48), (ox - 0.35, oy - 1.32, bz + 0.72), m["stone"]))
    objs.append(rp.add_box("tn_door", (0.44, 0.08, 0.74), (ox - 0.35, oy - 1.54, bz + 0.40), m["door"]))
    # Battered exterior buttresses
    for bx in (-1.05, 0.55, 1.18):
        objs.append(rp.add_box(f"tb_{bx:.1f}", (0.24, 0.30, 0.92), (ox + bx, oy - 1.46, bz + 0.44), m["stone"]))
    # Inner prayer sanctuary + sand-cream ribbed dome
    objs.append(rp.add_box("tn_sanc", (1.35, 1.15, 1.45), (ox - 0.15, oy + 0.65, bz + 0.78), m["ochre_brick"]))
    rp.add_islamic_dome_assembly(objs, "tn_dome", 0.58, (ox - 0.15, oy + 0.65, bz + 1.52), m["stone"], m["ochre_brick"], m["glass"], m["gold"])
    # Sturdy square Almohad minaret on the right side
    mx, my = ox + 1.15, oy + 0.35
    objs.append(rp.add_box("tn_min", (0.86, 0.86, 3.65), (mx, my, bz + 1.82), m["ochre_brick"]))
    objs.append(rp.add_box("tn_mband", (0.92, 0.92, 0.28), (mx, my, bz + 2.95), m["dome_patina"]))
    objs.append(rp.add_box("tn_mtop", (0.98, 0.98, 0.16), (mx, my, bz + 3.68), m["stone"]))
    objs.append(rp.add_box("tn_mlan", (0.48, 0.48, 0.68), (mx, my, bz + 4.08), m["ochre_brick"]))
    objs.append(rp.add_cyl("tn_mcap", 0.34, 0.04, 0.42, 4, (mx, my, bz + 4.62), m["dome_patina"], rot=(0, 0, math.pi / 4)))
    objs.append(rp.add_cyl("tn_mfin", 0.028, 0.01, 0.38, 8, (mx, my, bz + 4.98), m["gold"]))
    b1.export_named(objs, "port_005.glb")


def build_007_marseille():
    """port_007.png: Château d'If coastal bastion fort w/ battered walls, central round keep & terracotta guardhouses."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.05, -0.45, 0.12), (2.15, 1.05, -0.18)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.08), rz, 1.15, 0.88, 0.78, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    # Battered coastal bastion curtain wall
    objs.append(rp.add_box("ms_base", (3.35, 2.55, 1.25), (ox, oy, bz + 0.58), m["stone"]))
    objs.append(rp.add_box("ms_gate", (0.52, 0.08, 0.76), (ox + 0.35, oy - 1.30, bz + 0.42), m["door"]))
    # Corner bastions
    for bx, by in [(-1.45, -1.08), (1.45, -1.08)]:
        objs.append(rp.add_box(f"msb_{bx:.1f}", (0.78, 0.78, 1.38), (ox + bx, oy + by, bz + 0.65), m["stone"]))
    # Central crenellated round keep tower!
    objs.append(rp.add_cyl("ms_keep", 0.72, 0.68, 2.65, 16, (ox - 0.10, oy + 0.15, bz + 1.55), m["stone"]))
    objs.append(rp.add_cyl("ms_kc", 0.80, 0.80, 0.22, 16, (ox - 0.10, oy + 0.15, bz + 2.92), m["stone"]))
    for ai in range(8):
        ang = ai * (math.pi * 2.0 / 8.0)
        objs.append(rp.add_box(f"msm_{ai}", (0.18, 0.18, 0.22), (ox - 0.10 + math.cos(ang) * 0.70, oy + 0.15 + math.sin(ang) * 0.70, bz + 3.12), m["stone"], rot=(0, 0, ang)))
        if ai % 2 == 0:
            objs.append(rp.add_box(f"msw_{ai}", (0.06, 0.16, 0.32), (ox - 0.10 + math.cos(ang) * 0.70, oy + 0.15 + math.sin(ang) * 0.70, bz + 2.15), m["glass"], rot=(0, 0, ang)))
    # Flanking terracotta guardhouses inside bastion
    for gx, gy in [(-1.02, -0.25), (0.88, -0.05)]:
        objs += rp.add_pitched_house(f"mg_{gx:.1f}", (ox + gx, oy + gy, bz + 1.15), 0.0, 0.92, 0.78, 0.62, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_007.glb")


def build_008_genoa():
    """port_008.png: Palazzo San Giorgio — red-brick facade over stone ground arcade, clock tower w/ gilded patina cupola."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.15, -0.45, -0.18), (1.95, 1.35, 0.12)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.08), rz, 1.08, 0.90, 1.18, m["pink_stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.62, -0.22
    bz = rp.hill_height(ox, oy)
    # Stone ground-floor arcade
    objs.append(rp.add_box("gn_core", (3.25, 1.95, 0.95), (ox, oy, bz + 0.45), m["glass"]))
    for xi in range(7):
        px = ox - 1.52 + xi * 0.506
        objs.append(rp.add_box(f"gp_f{xi}", (0.16, 0.16, 0.95), (px, oy - 0.98, bz + 0.45), m["stone"]))
        objs.append(rp.add_box(f"gp_b{xi}", (0.16, 0.16, 0.95), (px, oy + 0.98, bz + 0.45), m["stone"]))
    objs.append(rp.add_box("gn_belt", (3.42, 2.15, 0.16), (ox, oy, bz + 0.98), m["marble"]))
    # Red-brick upper palazzo
    objs.append(rp.add_box("gn_up", (3.32, 2.05, 1.48), (ox, oy, bz + 1.78), m["red_brick"]))
    ip.add_windows_on_box(objs, "gn_uw", ox, oy, bz + 1.18, 3.32, 2.05, 1.05, 2, 5, m["marble"], m["glass"], m["sill"])
    objs.append(rp.add_box("gn_corn", (3.48, 2.22, 0.16), (ox, oy, bz + 2.58), m["marble"]))
    objs.append(b1.add_hipped_roof("gn_roof", 3.40, 2.15, 0.72, (ox, oy, bz + 2.66), m["roof_red"], uv_scale=0.62))
    # Central clock tower + patina bell cupola!
    objs.append(rp.add_box("gn_clk_t", (0.96, 0.96, 1.55), (ox, oy - 0.28, bz + 3.12), m["stone"]))
    objs.append(rp.add_box("gn_clk", (0.58, 0.06, 0.58), (ox, oy - 0.78, bz + 3.18), m["clock_face"]))
    objs.append(rp.add_box("gn_belf", (0.76, 0.76, 0.65), (ox, oy - 0.28, bz + 4.18), m["stone"]))
    ip.add_windows_on_box(objs, "gn_bw", ox, oy - 0.28, bz + 3.92, 0.76, 0.76, 0.45, 1, 1, m["sill"], m["glass"], m["sill"])
    objs.append(rp.add_dome("gn_cup", 0.46, (ox, oy - 0.28, bz + 4.52), m["dome_patina"], stretch_z=1.05, segs=12))
    objs.append(rp.add_cyl("gn_fin", 0.03, 0.01, 0.52, 8, (ox, oy - 0.28, bz + 5.18), m["gold"]))
    b1.export_named(objs, "port_008.glb")


def build_010_naples():
    """port_010.png: Castel Nuovo — 4 massive battered dark-stone round crenellated towers + bright marble triumphal arch gate!"""
    rp.clear_scene()
    rp.setup_cycles()
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.15, -0.45, -0.18), (2.05, 1.25, 0.14)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.08), rz, 1.16, 0.88, 0.82, m["plaster"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.78, -0.22
    bz = rp.hill_height(ox, oy)
    objs.append(rp.add_box("np_core", (2.65, 2.35, 2.05), (ox, oy, bz + 1.00), m["stone"]))
    objs.append(b1.add_hipped_roof("np_rf", 2.35, 1.25, 0.52, (ox, oy + 0.35, bz + 2.02), m["roof_red"]))
    # 4 massive dark battered round crenellated towers!
    for tx, ty in [(ox - 1.38, oy - 1.18), (ox + 1.38, oy - 1.18), (ox - 1.38, oy + 1.12), (ox + 1.38, oy + 1.12)]:
        objs.append(rp.add_cyl(f"nt_b_{tx:.1f}_{ty:.1f}", 0.64, 0.58, 0.55, 14, (tx, ty, bz + 0.28), m["drystone"]))
        objs.append(rp.add_cyl(f"nt_s_{tx:.1f}_{ty:.1f}", 0.56, 0.54, 2.35, 14, (tx, ty, bz + 1.65), m["drystone"]))
        objs.append(rp.add_cyl(f"nt_c_{tx:.1f}_{ty:.1f}", 0.64, 0.64, 0.24, 14, (tx, ty, bz + 2.92), m["stone"]))
        objs.append(rp.add_box(f"nt_w_{tx:.1f}_{ty:.1f}", (0.18, 0.06, 0.34), (tx, ty - 0.55, bz + 1.92), m["glass"]))
        for ai in range(8):
            ang = ai * (math.pi * 2.0 / 8.0)
            objs.append(rp.add_box(f"nm_{tx:.1f}_{ty:.1f}_{ai}", (0.15, 0.14, 0.22), (tx + math.cos(ang) * 0.54, ty + math.sin(ang) * 0.54, bz + 3.14), m["stone"], rot=(0, 0, ang)))
    # Bright cream marble Renaissance triumphal arch gate sandwiched between front towers!
    objs.append(rp.add_box("np_arch", (1.42, 0.38, 2.65), (ox, oy - 1.24, bz + 1.32), m["marble"]))
    objs.append(rp.add_box("np_door", (0.58, 0.08, 0.92), (ox, oy - 1.44, bz + 0.50), m["door"]))
    objs.append(b1.add_hipped_roof("np_ped", 1.25, 0.42, 0.48, (ox, oy - 1.24, bz + 2.64), m["marble"]))
    b1.export_named(objs, "port_010.glb")


def build_075_cairo():
    """port_075.png: Citadel of Saladin / Mosque of Muhammad Ali (NOT pyramids!) — massive battered fortress + cascading slate Ottoman domes + 2 tall minarets."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.15, -0.35, 0.14), (2.05, 1.28, -0.20)]):
        b1.add_islamic_aux_house(objs, f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.08), rz, 1.15, 0.88, 0.76, m["stone"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.15, -0.1, rp.hill_height(-3.15, -0.1) - 0.05), 1.9, m["fol"], m["trim"])

    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    # Massive battered stone citadel fortress base
    objs.append(rp.add_box("cr_fort", (3.55, 2.85, 1.38), (ox, oy, bz + 0.65), m["stone"]))
    objs.append(rp.add_box("cr_gate", (0.56, 0.10, 0.82), (ox + 0.68, oy - 1.44, bz + 0.44), m["door"]))
    for bx, by in [(-1.58, -1.25), (1.58, -1.25), (-1.58, 1.25), (1.58, 1.25)]:
        objs.append(rp.add_box(f"cb_{bx:.1f}_{by:.1f}", (0.68, 0.68, 1.62), (ox + bx, oy + by, bz + 0.78), m["stone"]))
    # Elevated mosque hall + cascading lead-slate Ottoman domes
    objs.append(rp.add_box("cr_hall", (2.45, 2.15, 1.42), (ox, oy + 0.12, bz + 1.88), m["ochre_brick"]))
    ip.add_windows_on_box(objs, "cr_hw", ox, oy + 0.12, bz + 1.52, 2.45, 2.15, 0.72, 1, 3, m["sill"], m["glass"], m["sill"])
    for hx_o, hy_o in [(-0.98, 0), (0.98, 0), (0, -0.82), (0, 0.82)]:
        objs.append(rp.add_dome(f"cr_hd_{hx_o:.1f}_{hy_o:.1f}", 0.58, (ox + hx_o, oy + 0.12 + hy_o, bz + 2.52), m["dome_slate"], stretch_z=0.68, segs=14))
    rp.add_islamic_dome_assembly(objs, "cr_dome", 0.96, (ox, oy + 0.12, bz + 2.60), m["dome_slate"], m["stone"], m["glass"], m["gold"])
    # 2 ultra-tall slender pencil minarets
    for mx in (-1.38, 1.38):
        objs.append(rp.add_cyl(f"cm_{mx:.1f}", 0.18, 0.14, 4.35, 12, (ox + mx, oy + 0.15, bz + 3.45), m["stone"]))
        objs.append(rp.add_cyl(f"cmr_{mx:.1f}", 0.25, 0.25, 0.12, 12, (ox + mx, oy + 0.15, bz + 4.25), m["sill"]))
        objs.append(rp.add_cyl(f"cmc_{mx:.1f}", 0.16, 0.02, 1.05, 12, (ox + mx, oy + 0.15, bz + 6.08), m["dome_slate"]))
        objs.append(rp.add_cyl(f"cmf_{mx:.1f}", 0.025, 0.008, 0.42, 8, (ox + mx, oy + 0.15, bz + 6.76), m["gold"]))
    b1.export_named(objs, "port_075_cairo.glb")


def build_094_quanzhou():
    """port_094.png: Kaiyuan Temple Twin Pagodas (东西塔) — TWO 5-tier octagonal warm-stone pagodas w/ upturned eaves & bld_style_4 halls."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_chinese_aux_house(objs, "h0", (2.15, 0.55, rp.hill_height(2.15, 0.55) - 0.08), -0.18, 1.32, 0.92, 0.78, m["plaster"], m["roof_dark"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 2.2, m["fol"], m["trim"])

    def add_pagoda(prefix, px, py, scale):
        bz = rp.hill_height(px, py)
        objs.append(rp.add_cyl(f"{prefix}_pl", 1.08 * scale, 1.04 * scale, 0.48 * scale, 8, (px, py, bz + 0.22 * scale), m["stone"]))
        y_c = bz + 0.46 * scale
        for ti in range(5):
            s = (1.0 - ti * 0.085) * scale
            h_t = 0.74 * scale
            objs.append(rp.add_cyl(f"{prefix}_b{ti}", 0.78 * s, 0.76 * s, h_t, 8, (px, py, y_c + h_t * 0.5), m["ochre_brick"]))
            w_m = m["door"] if ti == 0 else m["glass"]
            objs.append(rp.add_box(f"{prefix}_wf{ti}", (0.24 * scale, 0.06, 0.38 * scale), (px, py - 0.76 * s, y_c + h_t * 0.45), w_m))
            # Wide flared octagonal stone eave roof!
            objs.append(rp.add_cyl(f"{prefix}_e{ti}", 1.18 * s, 0.78 * s, 0.20 * scale, 8, (px, py, y_c + h_t + 0.06 * scale), m["stone"]))
            y_c += h_t + 0.16 * scale
        objs.append(rp.add_cyl(f"{prefix}_cap", 0.92 * scale, 0.12 * scale, 0.42 * scale, 8, (px, py, y_c + 0.18 * scale), m["stone"]))
        objs.append(rp.add_cyl(f"{prefix}_fin", 0.10 * scale, 0.02 * scale, 0.85 * scale, 8, (px, py, y_c + 0.78 * scale), m["gold"]))

    add_pagoda("qp_l", -1.42, -0.35, 1.0)
    add_pagoda("qp_r", 0.65, 0.15, 0.86)
    b1.export_named(objs, "port_094_quanzhou.glb")


def build_095_macao():
    """port_095.png: Ruins of St. Paul's (大三巴牌坊) — OPEN FREESTANDING 4-tier Baroque stone facade atop grand staircase + bld_style_4 house!"""
    rp.clear_scene()
    rp.setup_cycles()
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_chinese_aux_house(objs, "h0", (2.15, 0.45, rp.hill_height(2.15, 0.45) - 0.08), -0.18, 1.28, 0.90, 0.78, m["plaster"], m["roof_dark"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.68, -0.18
    bz = rp.hill_height(ox, oy)
    # Grand wide stone staircase rising up to the freestanding facade
    for si in range(5):
        objs.append(rp.add_box(f"mc_st{si}", (3.25 - si * 0.04, 0.34, 0.18), (ox, oy - 0.98 + si * 0.24, bz + 0.10 + si * 0.16), m["stone"]))
    z0 = bz + 0.88
    # Freestanding thin stone Baroque facade (NO enclosed church behind it!)
    objs.append(rp.add_box("mc_t1", (3.05, 0.38, 1.25), (ox, oy, z0 + 0.62), m["marble"]))
    objs.append(rp.add_box("mc_t2", (3.05, 0.38, 1.15), (ox, oy, z0 + 1.88), m["marble"]))
    objs.append(rp.add_box("mc_t3", (1.92, 0.36, 1.05), (ox, oy, z0 + 3.04), m["marble"]))
    objs.append(rp.add_box("mc_t4", (1.18, 0.34, 0.72), (ox, oy, z0 + 3.92), m["marble"]))
    objs.append(b1.add_hipped_roof("mc_ped", 1.32, 0.42, 0.56, (ox, oy, z0 + 4.28), m["stone"]))
    objs.append(rp.add_cyl("mc_cv", 0.035, 0.025, 0.46, 6, (ox, oy, z0 + 5.02), m["gold"]))
    objs.append(rp.add_box("mc_ch", (0.28, 0.045, 0.055), (ox, oy, z0 + 5.10), m["gold"]))
    # Vertical Baroque stone columns + cornices
    for cx in (-1.36, -0.68, 0.68, 1.36):
        objs.append(rp.add_cyl(f"mcp_{cx:.1f}", 0.09, 0.085, 2.45, 8, (ox + cx, oy - 0.22, z0 + 1.22), m["stone"]))
        objs.append(rp.add_cyl(f"mcf_{cx:.1f}", 0.08, 0.02, 0.32, 8, (ox + cx, oy, z0 + 2.68), m["stone"]))
    # Strictly flush recessed doorways & upper arched windows
    objs.append(rp.add_box("mc_dc", (0.56, 0.06, 0.92), (ox, oy - 0.20, z0 + 0.50), m["door"]))
    for dx in (-1.02, 1.02):
        objs.append(rp.add_box(f"mc_d_{dx:.1f}", (0.36, 0.06, 0.72), (ox + dx, oy - 0.20, z0 + 0.42), m["door"]))
        objs.append(rp.add_box(f"mc_w2_{dx:.1f}", (0.32, 0.06, 0.62), (ox + dx, oy - 0.20, z0 + 1.85), m["glass"]))
    objs.append(rp.add_box("mc_wc", (0.42, 0.06, 0.72), (ox, oy - 0.20, z0 + 1.88), m["glass"]))
    objs.append(rp.add_box("mc_w3", (0.32, 0.06, 0.52), (ox, oy - 0.19, z0 + 3.04), m["glass"]))
    b1.export_named(objs, "port_095_macao.glb")


def build_099_nagasaki():
    """port_099.png: Japanese 2-story temple gate (楼门/山门) on battered stone ishigaki w/ dark-grey flanking walls & bld_style_5 house."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b1.mats()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    add_japanese_aux_house(objs, "h0", (2.25, 0.65, rp.hill_height(2.25, 0.65) - 0.08), -0.18, 1.18, 0.90, 0.76, m["plaster"], m["drystone"], m["roof_dark"], m["trim"], m["glass"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.1, m["fol"], m["trim"])

    ox, oy = -0.68, -0.22
    bz = rp.hill_height(ox, oy)
    # Flanking battered stone foundation walls (石垣) + white-plaster walls + dark-grey tile coping
    for sx in (-1.45, 1.45):
        objs.append(rp.add_box(f"ng_ish_{sx:.1f}", (1.35, 0.78, 0.62), (ox + sx, oy, bz + 0.30), m["drystone"]))
        objs.append(rp.add_box(f"ng_wl_{sx:.1f}", (1.28, 0.56, 0.88), (ox + sx, oy, bz + 1.02), m["plaster"]))
        objs.append(rp.add_box(f"ng_wc_{sx:.1f}", (1.42, 0.78, 0.16), (ox + sx, oy, bz + 1.50), m["roof_dark"]))
    # Central timber ground gatehouse w/ open oak gate
    objs.append(rp.add_box("ng_g1", (1.62, 1.18, 1.58), (ox, oy, bz + 0.78), m["wood"]))
    objs.append(rp.add_box("ng_door", (0.76, 0.08, 1.16), (ox, oy - 0.60, bz + 0.58), m["door"]))
    # Lower flared dark-grey tiled eave skirt
    objs.append(b1.add_hipped_roof("ng_r1", 2.38, 1.88, 0.56, (ox, oy, bz + 1.58), m["roof_dark"], uv_scale=0.65))
    # Upper white-plaster & timber-lattice gallery
    objs.append(rp.add_box("ng_g2", (1.42, 1.06, 1.12), (ox, oy, bz + 2.48), m["plaster"]))
    ip.add_windows_on_box(objs, "ng_w2", ox, oy, bz + 2.15, 1.42, 1.06, 0.68, 1, 2, m["trim"], m["glass"], m["sill"])
    # Grand sweeping dark-grey tiled upper gable roof!
    objs.append(b1.add_hipped_roof("ng_r2", 2.48, 1.98, 1.02, (ox, oy, bz + 3.04), m["roof_dark"], uv_scale=0.62))
    objs.append(rp.add_box("ng_ridge", (1.42, 0.14, 0.14), (ox, oy, bz + 4.06), m["roof_dark"]))
    b1.export_named(objs, "port_099_nagasaki.glb")


if __name__ == "__main__":
    for fn in (
        build_003_barcelona,
        build_004_algiers,
        build_005_tunis,
        build_007_marseille,
        build_008_genoa,
        build_010_naples,
        build_075_cairo,
        build_094_quanzhou,
        build_095_macao,
        build_099_nagasaki,
    ):
        print(f"=== Bespoke Batch 2: {fn.__name__} ===")
        fn()
    print("[DONE] Batch 2 baked!")
