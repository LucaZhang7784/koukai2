"""Batch 2 v2 (10 bespoke ports — ALL grounding, perspective, width & silhouette critiques fixed!):
  - Added deep subterranean foundation plinths (z_bot = bz - 1.35) so ZERO buildings float on sloped hills!
  - 003/004/005/007/075: solidly seated deep into hillside on all 4 corners.
  - 008 Genoa: fixed rear-side perspective, clean corner window margins, non-overlapping side house, deep piers.
  - 010 Naples: much wider monumental Castel Nuovo footprint + wide marble triumphal arch gate w/ flanking columns.
  - 094 Quanzhou: wider sturdy octagonal Twin Pagodas w/ carved upturned eave brackets, balustrade bases & beaded finials.
  - 095 Macao: MUCH wider grand Baroque St. Paul's facade w/ paired columns, curved volute scroll wings & true triangular pediment.
  - 099 Nagasaki: thick white-wall BLACK-tile castle gate IN FRONT + deeper 3-tier Japanese 天守阁 keep BEHIND (not on top of gate!).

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


def add_foundation_block(objs, name, ox, oy, bz, w, d, mat, depth=1.55):
    """Buries a solid masonry plinth deep into the sloped hill so ZERO buildings ever float."""
    objs.append(rp.add_box(name, (w, d, depth), (ox, oy, bz - depth * 0.5 + 0.12), mat, uv_scale=0.58))


def add_japanese_aux_house(objs, name, loc, rot_z, w, d, h, mat_plaster, mat_stone, mat_roof, mat_trim, mat_glass):
    """bld_style_5 (Japan): crisp white-plaster walls on deep battered grey stone foundation (石垣) + black-tile roof."""
    ox, oy, oz = loc
    rm = Matrix.Rotation(rot_z, 4, "Z")

    def place(o, lx, ly, lz, lrot=(0, 0, 0)):
        o.location = Vector((ox, oy, oz)) + (rm @ Vector((lx, ly, lz)))
        o.rotation_euler = (lrot[0], lrot[1], lrot[2] + rot_z)
        objs.append(o)

    place(rp.add_cyl(f"{name}_ish", max(w, d) * 0.78, max(w, d) * 0.62, 1.35, 4, (0, 0, 0), mat_stone, rot=(0, 0, math.pi / 4)), 0, 0, -0.25)
    objs += rp.add_pitched_house(name, (ox, oy, oz + 0.34), rot_z, w, d, h, mat_plaster, mat_roof, mat_trim, mat_glass, corrugated=True, upturned=True)


def mats_b2():
    m = b1.mats()
    # True deep charcoal-black Japanese glazed tile (白墙黑瓦) for Nagasaki & East Asian accents
    m["roof_black"] = rp.make_tex_mat("RoofBlack", "mt_terracotta_real.png", tint=(0.24, 0.26, 0.28), sat=0.10, val=0.68)
    m["white_wall"] = rp.make_tex_mat("WhiteWall", "mt_limestone_real.png", tint=(1.04, 1.03, 1.00), sat=0.16, val=1.02)
    return m


def build_003_barcelona():
    """port_003.png: Gothic Twin-Spire Cathedral solidly grounded deep in hill."""
    rp.clear_scene()
    rp.setup_cycles()
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(1.92, -0.55, 0.12), (2.32, 0.85, -0.22)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.12), rz, 1.18, 0.90, 0.82, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.78, -0.18
    bz = rp.hill_height(ox, oy)
    # Deep grounded masonry skirt underneath entire cathedral footprint
    add_foundation_block(objs, "bc_fnd", ox, oy, bz, 2.82, 3.08, m["drystone"], 1.65)
    objs.append(rp.add_box("bc_nave", (2.45, 2.75, 2.15), (ox, oy + 0.25, bz + 1.05), m["ochre_brick"]))
    objs.append(b1.add_hipped_roof("bc_roof", 2.55, 2.85, 0.78, (ox, oy + 0.25, bz + 2.12), m["dome_slate"], uv_scale=0.62))
    for bx in (-1.32, 1.32):
        for by in (-0.35, 0.45, 1.15):
            objs.append(rp.add_box(f"bb_{bx:.1f}_{by:.1f}", (0.26, 0.24, 2.65), (ox + bx, oy + by, bz + 0.32), m["stone"]))
    fy = oy - 1.15
    fy_face = fy - 0.20
    objs.append(rp.add_box("bc_fac", (2.62, 0.40, 2.85), (ox, fy, bz + 1.40), m["stone"]))
    objs.append(rp.add_box("bc_door", (0.54, 0.05, 0.86), (ox, fy_face - 0.005, bz + 0.48), m["door"], bevel_w=0.002))
    for dx in (-0.84, 0.84):
        objs.append(rp.add_box(f"bc_d_{dx:.1f}", (0.30, 0.05, 0.66), (ox + dx, fy_face - 0.005, bz + 0.38), m["door"], bevel_w=0.002))
        objs.append(rp.add_box(f"bc_w_{dx:.1f}", (0.28, 0.05, 0.72), (ox + dx, fy_face - 0.005, bz + 1.72), m["glass"], bevel_w=0.002))
    objs.append(rp.add_cyl("bc_rf", 0.44, 0.44, 0.05, 24, (ox, fy_face - 0.002, bz + 1.82), m["sill"], rot=(math.pi * 0.5, 0, 0)))
    objs.append(rp.add_cyl("bc_rose", 0.36, 0.36, 0.06, 24, (ox, fy_face - 0.006, bz + 1.82), m["rose"], rot=(math.pi * 0.5, 0, 0)))
    objs.append(b1.add_hipped_roof("bc_ped", 1.15, 0.44, 0.68, (ox, fy, bz + 2.82), m["stone"]))
    objs.append(rp.add_cyl("bc_cv", 0.035, 0.025, 0.42, 6, (ox, fy, bz + 3.68), m["gold"]))
    objs.append(rp.add_box("bc_ch", (0.24, 0.04, 0.05), (ox, fy, bz + 3.74), m["gold"]))
    for tx in (-0.98, 0.98):
        objs.append(rp.add_box(f"bt_{tx:.1f}", (0.76, 0.76, 4.95), (ox + tx, fy + 0.08, bz + 1.35), m["stone"]))
        ip.add_windows_on_box(objs, f"btw_{tx:.1f}", ox + tx, fy + 0.08, bz + 2.65, 0.76, 0.76, 0.85, 1, 1, m["sill"], m["glass"], m["sill"])
        objs.append(rp.add_cyl(f"bsp_{tx:.1f}", 0.40, 0.04, 1.85, 8, (ox + tx, fy + 0.08, bz + 4.72), m["ochre_brick"]))
        objs.append(rp.add_cyl(f"bcv_{tx:.1f}", 0.03, 0.02, 0.40, 6, (ox + tx, fy + 0.08, bz + 5.78), m["gold"]))
        objs.append(rp.add_box(f"bch_{tx:.1f}", (0.22, 0.04, 0.045), (ox + tx, fy + 0.08, bz + 5.84), m["gold"]))
    b1.export_named(objs, "port_003.glb")


def build_004_algiers():
    """port_004.png: Ketchaoua Mosque solidly grounded deep in hillside."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.10, -0.35, 0.14), (2.15, 1.25, -0.18)]):
        b1.add_islamic_aux_house(objs, f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.18), rz, 1.16, 0.88, 0.86, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.1, -0.1, rp.hill_height(-3.1, -0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.80, -0.22
    bz = rp.hill_height(ox, oy)
    add_foundation_block(objs, "ag_fnd", ox, oy, bz, 3.36, 2.86, m["drystone"], 1.65)
    objs.append(rp.add_box("ag_base", (3.25, 2.75, 1.25), (ox, oy, bz + 0.50), m["stone"]))
    for xi in range(3):
        ax = ox - 0.65 + xi * 0.65
        objs.append(rp.add_box(f"ag_aw{xi}", (0.34, 0.08, 0.56), (ax, oy - 1.38, bz + 0.45), m["glass"]))
    for ci in range(7):
        mx = ox - 1.26 + ci * 0.42
        objs.append(rp.add_box(f"ag_m{ci}", (0.18, 0.12, 0.18), (mx, oy - 1.32, bz + 1.18), m["stone"]))
    objs.append(b1.add_hipped_roof("ag_rl", 0.92, 2.52, 0.38, (ox - 1.32, oy + 0.05, bz + 1.14), m["roof_red"]))
    objs.append(b1.add_hipped_roof("ag_rr", 0.92, 2.52, 0.38, (ox + 1.32, oy + 0.05, bz + 1.14), m["roof_red"]))
    objs.append(rp.add_box("ag_hall", (1.95, 1.82, 1.35), (ox, oy + 0.35, bz + 1.52), m["stone"]))
    ip.add_windows_on_box(objs, "ag_hw", ox, oy + 0.35, bz + 1.25, 1.95, 1.82, 0.65, 1, 3, m["sill"], m["glass"], m["sill"])
    rp.add_islamic_dome_assembly(objs, "ag_dome", 0.92, (ox, oy + 0.35, bz + 2.20), m["dome_patina"], m["stone"], m["glass"], m["gold"])
    for mx in (-1.42, 1.42):
        objs.append(rp.add_box(f"ag_mb_{mx:.1f}", (0.56, 0.56, 4.15), (ox + mx, oy - 0.55, bz + 0.85), m["stone"]))
        objs.append(rp.add_box(f"ag_mr_{mx:.1f}", (0.68, 0.68, 0.16), (ox + mx, oy - 0.55, bz + 2.96), m["sill"]))
        objs.append(rp.add_cyl(f"ag_ml_{mx:.1f}", 0.24, 0.24, 0.68, 8, (ox + mx, oy - 0.55, bz + 3.38), m["stone"]))
        objs.append(rp.add_dome(f"ag_md_{mx:.1f}", 0.26, (ox + mx, oy - 0.55, bz + 3.72), m["dome_patina"], stretch_z=1.08, segs=12))
        objs.append(rp.add_cyl(f"ag_mf_{mx:.1f}", 0.025, 0.008, 0.42, 8, (ox + mx, oy - 0.55, bz + 4.18), m["gold"]))
    b1.export_named(objs, "port_004.glb")


def build_005_tunis():
    """port_005.png: Walled courtyard mosque solidly grounded deep in hillside."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.10, -0.35, 0.12), (2.05, 1.32, -0.20)]):
        b1.add_islamic_aux_house(objs, f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.18), rz, 1.16, 0.88, 0.86, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.1, -0.1, rp.hill_height(-3.1, -0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.78, -0.22
    bz = rp.hill_height(ox, oy)
    add_foundation_block(objs, "tn_fnd", ox, oy, bz, 3.38, 2.88, m["drystone"], 1.65)
    objs.append(rp.add_box("tn_wf", (3.25, 0.34, 1.15), (ox, oy - 1.25, bz + 0.55), m["ochre_brick"]))
    objs.append(rp.add_box("tn_wb", (3.25, 0.38, 1.25), (ox, oy + 1.25, bz + 0.60), m["ochre_brick"]))
    objs.append(rp.add_box("tn_wl", (0.34, 2.75, 1.15), (ox - 1.46, oy, bz + 0.55), m["ochre_brick"]))
    objs.append(rp.add_box("tn_wr", (0.34, 2.75, 1.15), (ox + 1.46, oy, bz + 0.55), m["ochre_brick"]))
    objs.append(rp.add_box("tn_fl", (2.65, 2.20, 0.16), (ox, oy, bz + 0.10), m["sand"]))
    objs.append(rp.add_box("tn_rl", (0.42, 2.45, 0.10), (ox - 1.38, oy, bz + 1.16), m["dome_patina"]))
    objs.append(rp.add_box("tn_rb", (3.10, 0.52, 0.10), (ox, oy + 1.16, bz + 1.24), m["dome_patina"]))
    objs.append(rp.add_box("tn_gate", (0.92, 0.42, 2.25), (ox - 0.35, oy - 1.32, bz + 0.34), m["stone"]))
    objs.append(rp.add_box("tn_door", (0.44, 0.08, 0.74), (ox - 0.35, oy - 1.54, bz + 0.40), m["door"]))
    for bx in (-1.05, 0.55, 1.18):
        objs.append(rp.add_box(f"tb_{bx:.1f}", (0.24, 0.30, 1.75), (ox + bx, oy - 1.46, bz + 0.02), m["stone"]))
    objs.append(rp.add_box("tn_sanc", (1.35, 1.15, 1.45), (ox - 0.15, oy + 0.65, bz + 0.78), m["ochre_brick"]))
    rp.add_islamic_dome_assembly(objs, "tn_dome", 0.58, (ox - 0.15, oy + 0.65, bz + 1.52), m["stone"], m["ochre_brick"], m["glass"], m["gold"])
    mx, my = ox + 1.15, oy + 0.35
    objs.append(rp.add_box("tn_min", (0.86, 0.86, 3.65), (mx, my, bz + 1.82), m["ochre_brick"]))
    objs.append(rp.add_box("tn_mband", (0.92, 0.92, 0.28), (mx, my, bz + 2.95), m["dome_patina"]))
    objs.append(rp.add_box("tn_mtop", (0.98, 0.98, 0.16), (mx, my, bz + 3.68), m["stone"]))
    objs.append(rp.add_box("tn_mlan", (0.48, 0.48, 0.68), (mx, my, bz + 4.08), m["ochre_brick"]))
    objs.append(rp.add_cyl("tn_mcap", 0.34, 0.04, 0.42, 4, (mx, my, bz + 4.62), m["dome_patina"], rot=(0, 0, math.pi / 4)))
    objs.append(rp.add_cyl("tn_mfin", 0.028, 0.01, 0.38, 8, (mx, my, bz + 4.98), m["gold"]))
    b1.export_named(objs, "port_005.glb")


def build_007_marseille():
    """port_007.png: Château d'If coastal bastion fort solidly grounded deep in hill."""
    rp.clear_scene()
    rp.setup_cycles()
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.15, -0.45, 0.12), (2.25, 1.05, -0.18)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.14), rz, 1.15, 0.88, 0.82, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    add_foundation_block(objs, "ms_fnd", ox, oy, bz, 3.68, 2.95, m["drystone"], 1.75)
    objs.append(rp.add_box("ms_base", (3.35, 2.55, 1.35), (ox, oy, bz + 0.52), m["stone"]))
    objs.append(rp.add_box("ms_gate", (0.52, 0.08, 0.76), (ox + 0.35, oy - 1.30, bz + 0.42), m["door"]))
    for bx, by in [(-1.45, -1.08), (1.45, -1.08)]:
        objs.append(rp.add_box(f"msb_{bx:.1f}", (0.78, 0.78, 2.25), (ox + bx, oy + by, bz + 0.22), m["stone"]))
    objs.append(rp.add_cyl("ms_keep", 0.72, 0.68, 2.65, 16, (ox - 0.10, oy + 0.15, bz + 1.55), m["stone"]))
    objs.append(rp.add_cyl("ms_kc", 0.80, 0.80, 0.22, 16, (ox - 0.10, oy + 0.15, bz + 2.92), m["stone"]))
    for ai in range(8):
        ang = ai * (math.pi * 2.0 / 8.0)
        objs.append(rp.add_box(f"msm_{ai}", (0.18, 0.18, 0.22), (ox - 0.10 + math.cos(ang) * 0.70, oy + 0.15 + math.sin(ang) * 0.70, bz + 3.12), m["stone"], rot=(0, 0, ang)))
        if ai % 2 == 0:
            objs.append(rp.add_box(f"msw_{ai}", (0.06, 0.16, 0.32), (ox - 0.10 + math.cos(ang) * 0.70, oy + 0.15 + math.sin(ang) * 0.70, bz + 2.15), m["glass"], rot=(0, 0, ang)))
    for gx, gy in [(-1.02, -0.25), (0.88, -0.05)]:
        objs += rp.add_pitched_house(f"mg_{gx:.1f}", (ox + gx, oy + gy, bz + 1.15), 0.0, 0.92, 0.78, 0.62, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    b1.export_named(objs, "port_007.glb")


def build_008_genoa():
    """port_008.png: Palazzo San Giorgio — clean grounded piers, proper rear-side perspective & non-overlapping side house."""
    rp.clear_scene()
    rp.setup_cycles()
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    # Push side houses cleanly outward so roofs NEVER clip into the palazzo!
    objs += rp.add_pitched_house("h0", (2.38, -0.35, rp.hill_height(2.38, -0.35) - 0.14), -0.14, 1.05, 0.88, 1.08, m["pink_stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.68, -0.22
    bz = rp.hill_height(ox, oy)
    add_foundation_block(objs, "gn_fnd", ox, oy, bz, 3.48, 2.24, m["drystone"], 1.65)
    # Stone ground-floor arcade core (recessed shadow wall, piers standing cleanly forward!)
    objs.append(rp.add_box("gn_core", (2.98, 1.72, 1.02), (ox, oy, bz + 0.48), m["drystone"]))
    for xi in range(6):
        px = ox - 1.50 + xi * 0.60
        objs.append(rp.add_box(f"gp_f{xi}", (0.18, 0.20, 1.06), (px, oy - 0.96, bz + 0.48), m["stone"]))
        objs.append(rp.add_box(f"gp_b{xi}", (0.18, 0.20, 1.06), (px, oy + 0.96, bz + 0.48), m["stone"]))
        if xi < 5:
            objs.append(rp.add_box(f"gn_aw_f{xi}", (0.32, 0.05, 0.62), (px + 0.30, oy - 0.87, bz + 0.46), m["glass"]))
    for yi in range(3):
        py = oy - 0.96 + yi * 0.96
        objs.append(rp.add_box(f"gp_l{yi}", (0.20, 0.18, 1.06), (ox - 1.50, py, bz + 0.48), m["stone"]))
        objs.append(rp.add_box(f"gp_r{yi}", (0.20, 0.18, 1.06), (ox + 1.50, py, bz + 0.48), m["stone"]))
    objs.append(rp.add_box("gn_belt", (3.38, 2.16, 0.16), (ox, oy, bz + 1.02), m["marble"]))
    objs.append(rp.add_box("gn_up", (3.24, 2.04, 1.48), (ox, oy, bz + 1.82), m["red_brick"]))
    # Exact flush window positions on gn_up (3.24 x 2.04) — no manual post-shift hacks!
    ip.add_windows_on_box(objs, "gn_uw", ox, oy, bz + 1.24, 3.24, 2.04, 1.05, 2, 4, m["marble"], m["glass"], m["sill"])
    objs.append(rp.add_box("gn_corn", (3.44, 2.22, 0.16), (ox, oy, bz + 2.62), m["marble"]))
    objs.append(b1.add_hipped_roof("gn_roof", 3.36, 2.14, 0.72, (ox, oy, bz + 2.70), m["roof_red"], uv_scale=0.62))
    objs.append(rp.add_box("gn_clk_t", (1.02, 1.02, 1.55), (ox, oy - 0.12, bz + 3.16), m["stone"]))
    objs.append(rp.add_box("gn_clk", (0.60, 0.06, 0.60), (ox, oy - 0.64, bz + 3.24), m["clock_face"]))
    objs.append(rp.add_box("gn_belf", (0.78, 0.78, 0.65), (ox, oy - 0.12, bz + 4.22), m["stone"]))
    ip.add_windows_on_box(objs, "gn_bw", ox, oy - 0.12, bz + 3.96, 0.78, 0.78, 0.45, 1, 1, m["sill"], m["glass"], m["sill"])
    objs.append(rp.add_dome("gn_cup", 0.48, (ox, oy - 0.12, bz + 4.56), m["dome_patina"], stretch_z=1.05, segs=12))
    objs.append(rp.add_cyl("gn_fin", 0.03, 0.01, 0.52, 8, (ox, oy - 0.12, bz + 5.22), m["gold"]))
    b1.export_named(objs, "port_008.glb")


def build_010_naples():
    """port_010.png: Castel Nuovo — MUCH WIDER fortress + wide marble triumphal arch gate w/ flanking columns!"""
    rp.clear_scene()
    rp.setup_cycles()
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    objs += rp.add_pitched_house("h0", (2.48, 0.55, rp.hill_height(2.48, 0.55) - 0.12), -0.18, 1.08, 0.86, 0.80, m["plaster"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.25, -0.2, rp.hill_height(-3.25, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.68, -0.18
    bz = rp.hill_height(ox, oy)
    add_foundation_block(objs, "np_fnd", ox, oy, bz, 3.85, 2.75, m["drystone"], 1.75)
    # Wider monumental keep footprint
    objs.append(rp.add_box("np_core", (3.25, 2.45, 2.05), (ox, oy, bz + 1.00), m["stone"]))
    objs.append(b1.add_hipped_roof("np_rf", 2.85, 1.35, 0.56, (ox, oy + 0.35, bz + 2.02), m["roof_red"]))
    # 4 massive dark battered round crenellated towers spread wide apart!
    for tx, ty in [(ox - 1.78, oy - 1.18), (ox + 1.78, oy - 1.18), (ox - 1.78, oy + 1.12), (ox + 1.78, oy + 1.12)]:
        objs.append(rp.add_cyl(f"nt_b_{tx:.1f}_{ty:.1f}", 0.68, 0.60, 1.75, 14, (tx, ty, bz - 0.18), m["drystone"]))
        objs.append(rp.add_cyl(f"nt_s_{tx:.1f}_{ty:.1f}", 0.58, 0.56, 2.35, 14, (tx, ty, bz + 1.68), m["drystone"]))
        objs.append(rp.add_cyl(f"nt_c_{tx:.1f}_{ty:.1f}", 0.68, 0.68, 0.24, 14, (tx, ty, bz + 2.94), m["stone"]))
        objs.append(rp.add_box(f"nt_w_{tx:.1f}_{ty:.1f}", (0.20, 0.06, 0.36), (tx, ty - 0.57, bz + 1.92), m["glass"]))
        for ai in range(8):
            ang = ai * (math.pi * 2.0 / 8.0)
            objs.append(rp.add_box(f"nm_{tx:.1f}_{ty:.1f}_{ai}", (0.16, 0.15, 0.22), (tx + math.cos(ang) * 0.56, ty + math.sin(ang) * 0.56, bz + 3.16), m["stone"], rot=(0, 0, ang)))
    # WIDE bright cream marble Renaissance triumphal arch gatehouse w/ 4 paired columns & wide oak portal!
    objs.append(rp.add_box("np_arch", (2.15, 0.44, 2.75), (ox, oy - 1.24, bz + 1.32), m["marble"]))
    objs.append(rp.add_box("np_door", (0.86, 0.08, 1.12), (ox, oy - 1.48, bz + 0.58), m["door"]))
    objs.append(rp.add_box("np_lint", (2.30, 0.52, 0.14), (ox, oy - 1.24, bz + 1.46), m["marble"]))
    for cx in (-0.92, -0.58, 0.58, 0.92):
        objs.append(rp.add_cyl(f"npc_{cx:.2f}", 0.08, 0.075, 2.65, 8, (ox + cx, oy - 1.48, bz + 1.32), m["stone"]))
    objs.append(b1.add_hipped_roof("np_ped", 1.88, 0.48, 0.52, (ox, oy - 1.24, bz + 2.68), m["marble"]))
    b1.export_named(objs, "port_010.glb")


def build_075_cairo():
    """port_075.png: Citadel of Saladin / Muhammad Ali Mosque solidly grounded deep in hill."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(2.15, -0.35, 0.14), (2.05, 1.28, -0.20)]):
        b1.add_islamic_aux_house(objs, f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.18), rz, 1.15, 0.88, 0.86, m["stone"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.15, -0.1, rp.hill_height(-3.15, -0.1) - 0.05), 1.9, m["fol"], m["trim"])

    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    add_foundation_block(objs, "cr_fnd", ox, oy, bz, 3.68, 2.98, m["drystone"], 1.75)
    objs.append(rp.add_box("cr_fort", (3.55, 2.85, 1.38), (ox, oy, bz + 0.65), m["stone"]))
    objs.append(rp.add_box("cr_gate", (0.56, 0.10, 0.82), (ox + 0.68, oy - 1.44, bz + 0.44), m["door"]))
    for bx, by in [(-1.58, -1.25), (1.58, -1.25), (-1.58, 1.25), (1.58, 1.25)]:
        objs.append(rp.add_box(f"cb_{bx:.1f}_{by:.1f}", (0.68, 0.68, 2.55), (ox + bx, oy + by, bz + 0.30), m["stone"]))
    objs.append(rp.add_box("cr_hall", (2.45, 2.15, 1.42), (ox, oy + 0.12, bz + 1.88), m["ochre_brick"]))
    ip.add_windows_on_box(objs, "cr_hw", ox, oy + 0.12, bz + 1.52, 2.45, 2.15, 0.72, 1, 3, m["sill"], m["glass"], m["sill"])
    for hx_o, hy_o in [(-0.98, 0), (0.98, 0), (0, -0.82), (0, 0.82)]:
        objs.append(rp.add_dome(f"cr_hd_{hx_o:.1f}_{hy_o:.1f}", 0.58, (ox + hx_o, oy + 0.12 + hy_o, bz + 2.52), m["dome_slate"], stretch_z=0.68, segs=14))
    rp.add_islamic_dome_assembly(objs, "cr_dome", 0.96, (ox, oy + 0.12, bz + 2.60), m["dome_slate"], m["stone"], m["glass"], m["gold"])
    for mx in (-1.38, 1.38):
        objs.append(rp.add_cyl(f"cm_{mx:.1f}", 0.18, 0.14, 4.35, 12, (ox + mx, oy + 0.15, bz + 3.45), m["stone"]))
        objs.append(rp.add_cyl(f"cmr_{mx:.1f}", 0.25, 0.25, 0.12, 12, (ox + mx, oy + 0.15, bz + 4.25), m["sill"]))
        objs.append(rp.add_cyl(f"cmc_{mx:.1f}", 0.16, 0.02, 1.05, 12, (ox + mx, oy + 0.15, bz + 6.08), m["dome_slate"]))
        objs.append(rp.add_cyl(f"cmf_{mx:.1f}", 0.025, 0.008, 0.42, 8, (ox + mx, oy + 0.15, bz + 6.76), m["gold"]))
    b1.export_named(objs, "port_075_cairo.glb")


def build_094_quanzhou():
    """port_094.png: Kaiyuan Temple Twin Pagodas (东西塔) — wide sturdy octagonal pagodas w/ bracketed stone eaves, balustrade plinths & beaded finials!"""
    rp.clear_scene()
    rp.setup_cycles()
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_chinese_aux_house(objs, "h0", (2.25, 0.65, rp.hill_height(2.25, 0.65) - 0.14), -0.18, 1.32, 0.92, 0.78, m["white_wall"], m["roof_dark"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 2.2, m["fol"], m["trim"])

    def add_pagoda(prefix, px, py, scale):
        bz = rp.hill_height(px, py)
        # Deep grounded octagonal base + carved stone balustrade posts
        objs.append(rp.add_cyl(f"{prefix}_fnd", 1.22 * scale, 1.16 * scale, 1.35 * scale, 8, (px, py, bz - 0.42 * scale), m["drystone"]))
        objs.append(rp.add_cyl(f"{prefix}_pl", 1.18 * scale, 1.14 * scale, 0.42 * scale, 8, (px, py, bz + 0.25 * scale), m["stone"]))
        for ai in range(8):
            ang = ai * (math.pi * 2.0 / 8.0)
            objs.append(rp.add_box(f"{prefix}_bp_{ai}", (0.10 * scale, 0.10 * scale, 0.34 * scale), (px + math.cos(ang) * 1.04 * scale, py + math.sin(ang) * 1.04 * scale, bz + 0.56 * scale), m["marble"]))
        y_c = bz + 0.46 * scale
        for ti in range(5):
            s = (1.0 - ti * 0.068) * scale
            h_t = 0.72 * scale
            objs.append(rp.add_cyl(f"{prefix}_b{ti}", 0.90 * s, 0.88 * s, h_t, 8, (px, py, y_c + h_t * 0.5), m["ochre_brick"]))
            # Doors/windows on ALL 8 octagonal faces (not just 1 lonely front rectangle!)
            for fi in range(8):
                ang = fi * (math.pi * 2.0 / 8.0)
                w_m = m["door"] if ti == 0 else m["glass"]
                objs.append(rp.add_box(f"{prefix}_w{ti}_{fi}", (0.05, 0.22 * s, 0.38 * scale), (px + math.cos(ang) * (0.83 * s), py + math.sin(ang) * (0.83 * s), y_c + h_t * 0.44), w_m, rot=(0, 0, ang)))
            # Stepped stone bracket ring (斗拱) + thick carved upturned octagonal roof eave!
            objs.append(rp.add_cyl(f"{prefix}_br{ti}", 0.96 * s, 1.08 * s, 0.11 * scale, 8, (px, py, y_c + h_t - 0.01), m["stone"]))
            objs.append(rp.add_cyl(f"{prefix}_e{ti}", 1.32 * s, 0.92 * s, 0.24 * scale, 8, (px, py, y_c + h_t + 0.14 * scale), m["ochre_brick"]))
            y_c += h_t + 0.22 * scale
        # Stepped cap + authentic thick 5-ring golden beaded finial (铁刹)
        objs.append(rp.add_cyl(f"{prefix}_cap", 1.02 * scale, 0.24 * scale, 0.42 * scale, 8, (px, py, y_c + 0.18 * scale), m["ochre_brick"]))
        for bi in range(4):
            objs.append(rp.add_dome(f"{prefix}_g{bi}", (0.17 - bi * 0.025) * scale, (px, py, y_c + (0.40 + bi * 0.15) * scale), m["gold"], stretch_z=0.9, segs=10))
        objs.append(rp.add_cyl(f"{prefix}_gt", 0.06 * scale, 0.015 * scale, 0.24 * scale, 8, (px, py, y_c + 1.06 * scale), m["gold"]))

    add_pagoda("qp_l", -1.48, -0.35, 0.98)
    add_pagoda("qp_r", 0.72, 0.15, 0.86)
    b1.export_named(objs, "port_094_quanzhou.glb")


def build_095_macao():
    """port_095.png: Ruins of St. Paul's (大三巴牌坊) — MUCH wider grand Baroque facade w/ paired columns, curved volute scroll wings & true triangular pediment!"""
    rp.clear_scene()
    rp.setup_cycles()
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_chinese_aux_house(objs, "h0", (2.35, 0.55, rp.hill_height(2.35, 0.55) - 0.14), -0.18, 1.24, 0.88, 0.78, m["white_wall"], m["roof_dark"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.25, -0.2, rp.hill_height(-3.25, -0.2) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.68, -0.18
    bz = rp.hill_height(ox, oy)
    add_foundation_block(objs, "mc_fnd", ox, oy, bz, 3.88, 1.85, m["drystone"], 1.55)
    # Grand wide stone staircase rising up to the wide Baroque facade
    for si in range(5):
        objs.append(rp.add_box(f"mc_st{si}", (3.78, 0.36, 0.22), (ox, oy - 1.05 + si * 0.24, bz + 0.08 + si * 0.16), m["stone"]))
    z0 = bz + 0.88
    # MUCH WIDER freestanding Baroque stone facade (w=3.68!)
    objs.append(rp.add_box("mc_t1", (3.68, 0.42, 1.28), (ox, oy, z0 + 0.64), m["marble"]))
    objs.append(rp.add_box("mc_c1", (3.84, 0.50, 0.12), (ox, oy, z0 + 1.30), m["stone"]))
    objs.append(rp.add_box("mc_t2", (3.68, 0.42, 1.18), (ox, oy, z0 + 1.94), m["marble"]))
    objs.append(rp.add_box("mc_c2", (3.82, 0.50, 0.12), (ox, oy, z0 + 2.55), m["stone"]))
    objs.append(rp.add_box("mc_t3", (2.18, 0.40, 1.08), (ox, oy, z0 + 3.12), m["marble"]))
    # Iconic sloped Baroque volute scroll wings (涡卷山花) on left & right sides of tier 3!
    for sx in (-1.0, 1.0):
        objs.append(rp.add_box(f"mc_vw_{sx:.0f}", (0.86, 0.38, 0.52), (ox + sx * 1.44, oy, z0 + 2.94), m["marble"], rot=(0, sx * 0.52, 0)))
        objs.append(rp.add_cyl(f"mc_vf_{sx:.0f}", 0.08, 0.02, 0.38, 8, (ox + sx * 1.78, oy, z0 + 2.82), m["stone"]))
    objs.append(rp.add_box("mc_c3", (2.32, 0.48, 0.12), (ox, oy, z0 + 3.68), m["stone"]))
    # True flat-faced triangular Baroque pediment (人字形山花, NOT a chunky 3D roof cap!)
    objs.append(rp.add_box("mc_p_l", (1.28, 0.42, 0.14), (ox - 0.54, oy, z0 + 4.08), m["marble"], rot=(0, -0.52, 0)))
    objs.append(rp.add_box("mc_p_r", (1.28, 0.42, 0.14), (ox + 0.54, oy, z0 + 4.08), m["marble"], rot=(0, 0.52, 0)))
    objs.append(rp.add_box("mc_p_in", (1.35, 0.36, 0.56), (ox, oy, z0 + 3.92), m["ochre_brick"]))
    objs.append(rp.add_cyl("mc_cv", 0.04, 0.028, 0.52, 6, (ox, oy, z0 + 4.62), m["gold"]))
    objs.append(rp.add_box("mc_ch", (0.34, 0.05, 0.06), (ox, oy, z0 + 4.72), m["gold"]))
    # Paired Corinthian stone columns across wide facade
    for cx in (-1.68, -1.04, -0.54, 0.54, 1.04, 1.68):
        objs.append(rp.add_cyl(f"mcp1_{cx:.2f}", 0.085, 0.08, 2.52, 8, (ox + cx, oy - 0.24, z0 + 1.26), m["stone"]))
    for cx in (-0.94, -0.44, 0.44, 0.94):
        objs.append(rp.add_cyl(f"mcp3_{cx:.2f}", 0.075, 0.07, 1.06, 8, (ox + cx, oy - 0.23, z0 + 3.12), m["stone"]))
    # Triple doors + upper arched windows
    objs.append(rp.add_box("mc_dc", (0.64, 0.06, 0.96), (ox, oy - 0.22, z0 + 0.52), m["door"]))
    for dx in (-1.34, 1.34):
        objs.append(rp.add_box(f"mc_d_{dx:.1f}", (0.42, 0.06, 0.78), (ox + dx, oy - 0.22, z0 + 0.44), m["door"]))
        objs.append(rp.add_box(f"mc_w2_{dx:.1f}", (0.36, 0.06, 0.66), (ox + dx, oy - 0.22, z0 + 1.92), m["glass"]))
    objs.append(rp.add_box("mc_wc", (0.48, 0.06, 0.76), (ox, oy - 0.22, z0 + 1.96), m["glass"]))
    objs.append(rp.add_box("mc_w3", (0.38, 0.06, 0.56), (ox, oy - 0.21, z0 + 3.12), m["glass"]))
    b1.export_named(objs, "port_095_macao.glb")


def build_099_nagasaki():
    """port_099.png: Thick authentic Japanese WHITE-WALL BLACK-TILE (白墙黑瓦) castle gate IN FRONT + 3-tier 天守阁 keep BEHIND!"""
    rp.clear_scene()
    rp.setup_cycles()
    m = mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    add_japanese_aux_house(objs, "h0", (2.42, 0.72, rp.hill_height(2.42, 0.72) - 0.14), -0.18, 1.18, 0.90, 0.78, m["white_wall"], m["drystone"], m["roof_black"], m["trim"], m["glass"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.1, m["fol"], m["trim"])

    # 1) FRONT CASTLE GATE (城门 — thick white-wall black-tile gatehouse on battered stone ishigaki!)
    gx, gy = -0.68, -1.05
    gbz = rp.hill_height(gx, gy)
    add_foundation_block(objs, "ng_gfnd", gx, gy, gbz, 3.65, 1.18, m["drystone"], 1.55)
    for sx in (-1.28, 1.28):
        objs.append(rp.add_box(f"ng_ish_{sx:.1f}", (1.15, 0.92, 0.65), (gx + sx, gy, gbz + 0.30), m["drystone"]))
        objs.append(rp.add_box(f"ng_wl_{sx:.1f}", (1.08, 0.68, 0.78), (gx + sx, gy, gbz + 0.98), m["white_wall"]))
        objs.append(rp.add_box(f"ng_wc_{sx:.1f}", (1.22, 0.88, 0.16), (gx + sx, gy, gbz + 1.42), m["roof_black"]))
    objs.append(rp.add_box("ng_gate", (1.42, 1.06, 1.38), (gx, gy, gbz + 0.68), m["white_wall"]))
    objs.append(rp.add_box("ng_door", (0.76, 0.08, 1.04), (gx, gy - 0.55, gbz + 0.52), m["door"]))
    objs.append(b1.add_hipped_roof("ng_gr", 1.98, 1.52, 0.52, (gx, gy, gbz + 1.38), m["roof_black"], uv_scale=0.62))

    # 2) REAR 3-TIER JAPANESE TENSHU KEEP (天守阁 standing solidly BEHIND the gate, NOT on top of it!)
    tx, ty = -0.72, 0.62
    tbz = rp.hill_height(tx, ty)
    add_foundation_block(objs, "ng_tfnd", tx, ty, tbz, 2.85, 2.35, m["drystone"], 1.65)
    objs.append(rp.add_box("ng_tish", (2.68, 2.18, 0.88), (tx, ty, tbz + 0.42), m["drystone"]))
    z_c = tbz + 0.86
    for ti, (tw, td, th, rh) in enumerate([(2.28, 1.88, 0.96, 0.56), (1.76, 1.46, 0.86, 0.52), (1.24, 1.04, 0.78, 0.64)]):
        objs.append(rp.add_box(f"ng_tb{ti}", (tw, td, th), (tx, ty, z_c + th * 0.5), m["white_wall"]))
        ip.add_windows_on_box(objs, f"ng_tw{ti}", tx, ty, z_c + 0.16, tw, td, th - 0.25, 1, 2 if ti < 2 else 1, m["trim"], m["glass"], m["sill"])
        objs.append(b1.add_hipped_roof(f"ng_tr{ti}", tw + 0.72, td + 0.68, rh, (tx, ty, z_c + th), m["roof_black"], uv_scale=0.62))
        z_c += th + rh * 0.62
    # Golden shachihoko ridge accents on top gable!
    objs.append(rp.add_box("ng_ridge", (1.12, 0.16, 0.14), (tx, ty, z_c + 0.24), m["roof_black"]))
    for sx in (-0.54, 0.54):
        objs.append(rp.add_cyl(f"ng_sh_{sx:.1f}", 0.06, 0.02, 0.28, 6, (tx + sx, ty, z_c + 0.40), m["gold"]))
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
        print(f"=== Bespoke Batch 2 v2: {fn.__name__} ===")
        fn()
    print("[DONE] Batch 2 v2 baked!")
