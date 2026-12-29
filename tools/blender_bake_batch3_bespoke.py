"""Batch 3 (10 bespoke ports — modeled 1:1 from REAL web/assets/art/port_landmarks/port_XXX.png!):
  6  瓦伦西亚 -> port_006.glb (Miguelete octagonal belltower, bld_style_0)
  19 雅法     -> port_019.glb (Ottoman square clock tower, bld_style_2)
  32 安特卫普 -> port_032.glb (Cathedral of Our Lady single tall spire, bld_style_1)
  34 哥本哈根 -> port_034.glb (Børsen red-brick guildhall + green copper spire, bld_style_1)
  35 汉堡     -> port_035.glb (St. Michaelis Baroque church + copper clock lantern, bld_style_1)
  44 哈瓦那   -> port_044.glb (El Morro coastal fort + lighthouse, bld_style_3)
  81 迪普     -> port_081.glb (Diu sea fortress + chapel + lighthouse, bld_style_6)
  83 锡兰     -> port_083.glb (Great White Stupa + golden ringed spire, bld_style_6)
  96 河内     -> port_096.glb (One Pillar Pagoda 独柱寺, bld_style_4)
  98 界       -> port_098.glb (Sakai white-wall black-tile storehouse + watchtower, bld_style_5)

Golden standards enforced:
  - Deep subterranean foundation block (ZERO floating buildings!)
  - Real hand-painted MOONTOWN textures (zero solid plastic!)
  - Hand-painted leaded windows (mt_window_real), oak doors (mt_door_real), clock dial (mt_clock_real)
  - Strict 7-region auxiliary houses (bld_style_0..6)

Usage:
  blender --background --python tools/blender_bake_batch3_bespoke.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_regional_ports as rp
import blender_bake_iconic_ports as ip
import blender_bake_batch1_bespoke as b1
import blender_bake_batch2_bespoke as b2


def add_round_dome(name, r, loc, mat, stretch_z=0.92, segs=20, rings=10):
    """Smooth classical European / Colonial hemispherical dome (NO pointed Islamic bulge or Mughal ribs!)."""
    import bmesh
    ox, oy, oz = loc
    bm = bmesh.new()
    rings_v = []
    for k in range(rings):
        theta = (k / rings) * (math.pi * 0.5)
        rc = math.cos(theta) * r
        z = math.sin(theta) * r * stretch_z
        ring = []
        for i in range(segs):
            ang = (i / segs) * (math.pi * 2.0)
            ring.append(bm.verts.new((math.cos(ang) * rc, math.sin(ang) * rc, z)))
        rings_v.append(ring)
    apex = bm.verts.new((0.0, 0.0, r * stretch_z))
    for k in range(rings - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings_v[k][i], rings_v[k][ni], rings_v[k + 1][ni], rings_v[k + 1][i]))
            f.smooth = True
    top_r = rings_v[-1]
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((top_r[i], top_r[ni], apex))
        f.smooth = True
    mesh = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = (ox, oy, oz)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    rp.box_uv(o, 0.72)
    return o


def add_adobe_aux_house(objs, name, loc, rot_z, w, d, h, mat_wall, mat_roof, mat_trim, mat_glass, mat_sill):
    """bld_style_3 (Africa / New World / Caribbean): warm clay-stone walls w/ terracotta roof & veranda posts."""
    objs += rp.add_pitched_house(name, loc, rot_z, w, d, h, mat_wall, mat_roof, mat_trim, mat_glass, corrugated=True)


def build_006_valencia():
    """port_006.png: Miguelete octagonal Gothic belltower + bld_style_0 houses."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(1.65, -0.50, 0.14), (2.25, 0.72, -0.22)]):
        objs += rp.add_pitched_house(f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.12), rz, 1.22, 0.90, 0.84, m["stone"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    objs += rp.add_cypress("c0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 2.4, m["fol"], m["trim"])

    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "vl_fnd", ox, oy, bz, 2.38, 2.38, m["drystone"], 1.55)
    objs.append(rp.add_cyl("vl_s1", 1.18, 1.14, 1.95, 8, (ox, oy, bz + 0.96), m["ochre_brick"]))
    objs.append(rp.add_cyl("vl_b1", 1.24, 1.24, 0.14, 8, (ox, oy, bz + 1.96), m["stone"]))
    objs.append(rp.add_cyl("vl_s2", 1.14, 1.10, 1.75, 8, (ox, oy, bz + 2.86), m["ochre_brick"]))
    objs.append(rp.add_cyl("vl_b2", 1.22, 1.22, 0.14, 8, (ox, oy, bz + 3.76), m["stone"]))
    objs.append(rp.add_cyl("vl_s3", 1.10, 1.08, 1.38, 8, (ox, oy, bz + 4.46), m["ochre_brick"]))
    for ai in range(8):
        ang = ai * (math.pi * 2.0 / 8.0)
        objs.append(rp.add_box(f"vl_w_{ai}", (0.06, 0.34, 0.78), (ox + math.cos(ang) * 1.08, oy + math.sin(ang) * 1.08, bz + 4.46), m["glass"], rot=(0, 0, ang)))
        if ai % 2 == 0:
            objs.append(rp.add_box(f"vl_l_{ai}", (0.06, 0.18, 0.42), (ox + math.cos(ang) * 1.13, oy + math.sin(ang) * 1.13, bz + 2.86), m["glass"], rot=(0, 0, ang)))
        objs.append(rp.add_cyl(f"vl_p_{ai}", 0.09, 0.03, 0.62, 6, (ox + math.cos(ang) * 1.12, oy + math.sin(ang) * 1.12, bz + 5.56), m["stone"]))
    objs.append(rp.add_cyl("vl_top", 1.18, 1.18, 0.22, 8, (ox, oy, bz + 5.26), m["stone"]))
    objs.append(rp.add_dome("vl_cap", 0.54, (ox, oy, bz + 5.38), m["dome_patina"], stretch_z=0.68, segs=12))
    objs.append(rp.add_cyl("vl_cv", 0.03, 0.02, 0.52, 6, (ox, oy, bz + 6.02), m["gold"]))
    objs.append(rp.add_box("vl_ch", (0.28, 0.04, 0.05), (ox, oy, bz + 6.12), m["gold"]))
    b1.export_named(objs, "port_006.glb")


def build_019_jaffa():
    """port_019.png: Jaffa Ottoman square sandstone clock tower + bld_style_2 houses."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["sand"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    for i, (hx, hy, rz) in enumerate([(1.75, -0.45, 0.14), (2.15, 1.05, -0.18)]):
        b1.add_islamic_aux_house(objs, f"h{i}", (hx, hy, rp.hill_height(hx, hy) - 0.16), rz, 1.18, 0.90, 0.82, m["stone"], m["dome_patina"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.05, -0.1, rp.hill_height(-3.05, -0.1) - 0.05), 1.85, m["fol"], m["trim"])

    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "jf_fnd", ox, oy, bz, 1.98, 1.98, m["drystone"], 1.55)
    objs.append(rp.add_box("jf_t1", (1.68, 1.68, 1.72), (ox, oy, bz + 0.86), m["ochre_brick"]))
    objs.append(rp.add_box("jf_door", (0.58, 0.08, 0.92), (ox, oy - 0.86, bz + 0.48), m["door"]))
    objs.append(rp.add_box("jf_c1", (1.84, 1.84, 0.14), (ox, oy, bz + 1.74), m["stone"]))
    objs.append(rp.add_box("jf_t2", (1.42, 1.42, 1.48), (ox, oy, bz + 2.52), m["ochre_brick"]))
    ip.add_windows_on_box(objs, "jf_w2", ox, oy, bz + 1.96, 1.42, 1.42, 1.05, 1, 2, m["sill"], m["glass"], m["sill"])
    objs.append(rp.add_box("jf_c2", (1.58, 1.58, 0.14), (ox, oy, bz + 3.30), m["stone"]))
    objs.append(rp.add_box("jf_t3", (1.28, 1.28, 1.32), (ox, oy, bz + 4.02), m["ochre_brick"]))
    for rx, dx, dy in [(0, 0, -0.66), (0, 0, 0.66), (math.pi * 0.5, -0.66, 0), (math.pi * 0.5, 0.66, 0)]:
        objs.append(rp.add_box(f"jf_cf_{dx:.2f}_{dy:.2f}", (0.64, 0.06, 0.64), (ox + dx, oy + dy, bz + 4.06), m["clock_face"], rot=(0, 0, rx)))
    objs.append(rp.add_box("jf_c3", (1.42, 1.42, 0.14), (ox, oy, bz + 4.72), m["stone"]))
    objs.append(rp.add_cyl("jf_lan", 0.46, 0.44, 0.78, 8, (ox, oy, bz + 5.18), m["stone"]))
    objs.append(rp.add_dome("jf_d", 0.50, (ox, oy, bz + 5.56), m["dome_patina"], stretch_z=0.92, segs=12))
    objs.append(rp.add_cyl("jf_f", 0.03, 0.01, 0.48, 8, (ox, oy, bz + 6.22), m["gold"]))
    b1.export_named(objs, "port_019.glb")


def build_032_antwerp():
    """port_032.png: Cathedral of Our Lady — soaring single left spire + slate nave + bld_style_1 houses."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_stepped_gable_house(objs, "h0", (2.25, 0.55, rp.hill_height(2.25, 0.55) - 0.14), -0.18, 1.15, 0.88, 1.05, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.68, -0.18
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "aw_fnd", ox, oy, bz, 3.25, 2.38, m["drystone"], 1.65)
    objs.append(rp.add_box("aw_nave", (2.95, 1.98, 2.15), (ox, oy, bz + 1.05), m["stone"]))
    ip.add_windows_on_box(objs, "aw_nw", ox, oy, bz + 0.55, 2.95, 1.98, 1.32, 1, 4, m["sill"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("aw_rf", 3.08, 2.12, 0.92, (ox, oy, bz + 2.12), m["dome_slate"], uv_scale=0.62))
    # Crossing flèche spire
    objs.append(rp.add_cyl("aw_fl", 0.22, 0.02, 1.35, 8, (ox + 0.65, oy, bz + 3.45), m["dome_slate"]))
    # Iconic soaring single west Gothic spire on the left!
    sx, sy = ox - 1.25, oy - 0.12
    objs.append(rp.add_box("aw_t1", (0.98, 0.98, 3.65), (sx, sy, bz + 1.82), m["ochre_brick"]))
    ip.add_windows_on_box(objs, "aw_tw", sx, sy, bz + 1.25, 0.98, 0.98, 1.95, 2, 1, m["sill"], m["glass"], m["sill"])
    objs.append(rp.add_box("aw_door", (0.42, 0.08, 0.72), (sx, sy - 0.50, bz + 0.42), m["door"]))
    objs.append(rp.add_cyl("aw_t2", 0.48, 0.40, 1.25, 8, (sx, sy, bz + 4.28), m["stone"]))
    objs.append(rp.add_cyl("aw_sp", 0.36, 0.03, 1.78, 8, (sx, sy, bz + 5.78), m["ochre_brick"]))
    objs.append(rp.add_cyl("aw_cv", 0.03, 0.02, 0.42, 6, (sx, sy, bz + 6.78), m["gold"]))
    objs.append(rp.add_box("aw_ch", (0.24, 0.04, 0.05), (sx, sy, bz + 6.86), m["gold"]))
    b1.export_named(objs, "port_032.glb")


def build_034_copenhagen():
    """port_034.png: Børsen — long red-brick guildhall w/ stepped gables, green copper roof & twisted copper spire."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_stepped_gable_house(objs, "h0", (2.32, 0.92, rp.hill_height(2.32, 0.92) - 0.14), -0.18, 1.08, 0.86, 0.96, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.62, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "cp_fnd", ox, oy, bz, 3.85, 1.88, m["drystone"], 1.55)
    objs.append(rp.add_box("cp_hall", (3.72, 1.68, 1.48), (ox, oy, bz + 0.74), m["red_brick"]))
    ip.add_windows_on_box(objs, "cp_hw", ox, oy, bz + 0.28, 3.72, 1.68, 1.05, 2, 5, m["sill"], m["glass"], m["sill"])
    objs.append(rp.add_box("cp_door", (0.44, 0.08, 0.72), (ox - 1.88, oy, bz + 0.40), m["door"], rot=(0, 0, math.pi * 0.5)))
    objs.append(b1.add_hipped_roof("cp_rf", 3.84, 1.80, 0.76, (ox, oy, bz + 1.48), m["dome_copper"], uv_scale=0.62))
    # Stepped red-brick gable dormers along front & ends!
    for gx in (-1.35, -0.45, 0.45, 1.35):
        objs.append(rp.add_box(f"cpg_{gx:.2f}", (0.48, 0.24, 0.62), (ox + gx, oy - 0.76, bz + 1.72), m["red_brick"]))
        objs.append(rp.add_box(f"cpgg_{gx:.2f}", (0.30, 0.24, 0.34), (ox + gx, oy - 0.76, bz + 2.12), m["red_brick"]))
    # Iconic green copper octagonal lantern + tall twisted spire!
    objs.append(rp.add_cyl("cp_lan", 0.42, 0.38, 0.96, 8, (ox, oy, bz + 2.52), m["dome_copper"]))
    objs.append(rp.add_cyl("cp_sp", 0.38, 0.03, 2.35, 8, (ox, oy, bz + 4.18), m["dome_copper"]))
    objs.append(rp.add_dome("cp_orb", 0.10, (ox, oy, bz + 5.38), m["gold"], stretch_z=1.0, segs=10))
    objs.append(rp.add_cyl("cp_cv", 0.028, 0.018, 0.36, 6, (ox, oy, bz + 5.66), m["gold"]))
    b1.export_named(objs, "port_034.glb")


def build_035_hamburg():
    """port_035.png: St. Michaelis — red-brick Baroque church w/ slate roof & tall green copper clock lantern."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_stepped_gable_house(objs, "h0", (2.32, 0.65, rp.hill_height(2.32, 0.65) - 0.14), -0.18, 1.12, 0.86, 1.02, m["red_brick"], m["dome_slate"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.3, m["fol"], m["trim"])

    ox, oy = -0.68, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "hm_fnd", ox, oy, bz, 3.35, 2.25, m["drystone"], 1.60)
    objs.append(rp.add_box("hm_nave", (2.75, 1.98, 1.92), (ox + 0.25, oy, bz + 0.96), m["red_brick"]))
    ip.add_windows_on_box(objs, "hm_nw", ox + 0.25, oy, bz + 0.48, 2.75, 1.98, 1.08, 1, 3, m["marble"], m["glass"], m["sill"])
    objs.append(rp.add_box("hm_door", (0.48, 0.08, 0.76), (ox + 0.25, oy - 1.00, bz + 0.42), m["door"]))
    objs.append(b1.add_hipped_roof("hm_rf", 2.88, 2.12, 0.86, (ox + 0.25, oy, bz + 1.92), m["dome_slate"], uv_scale=0.62))
    # Tall left Baroque red-brick tower w/ gilded clock dial & green copper lantern!
    tx, ty = ox - 1.18, oy
    objs.append(rp.add_box("hm_t1", (1.18, 1.18, 3.25), (tx, ty, bz + 1.62), m["red_brick"]))
    objs.append(rp.add_box("hm_c1", (1.34, 1.34, 0.16), (tx, ty, bz + 3.28), m["marble"]))
    objs.append(rp.add_box("hm_clk_b", (1.06, 1.06, 0.92), (tx, ty, bz + 3.82), m["dome_slate"]))
    for rx, dx, dy in [(0, 0, -0.55), (0, 0, 0.55), (math.pi * 0.5, -0.55, 0), (math.pi * 0.5, 0.55, 0)]:
        objs.append(rp.add_box(f"hm_cf_{dx:.2f}_{dy:.2f}", (0.58, 0.06, 0.58), (tx + dx, ty + dy, bz + 3.82), m["clock_face"], rot=(0, 0, rx)))
    objs.append(rp.add_cyl("hm_lan", 0.42, 0.40, 0.82, 12, (tx, ty, bz + 4.72), m["dome_copper"]))
    objs.append(add_round_dome("hm_d", 0.46, (tx, ty, bz + 5.12), m["dome_copper"], stretch_z=0.92, segs=18))
    objs.append(rp.add_cyl("hm_f", 0.03, 0.01, 0.52, 8, (tx, ty, bz + 5.74), m["gold"]))
    b1.export_named(objs, "port_035.glb")


def build_044_havana():
    """port_044.png: El Morro Castle coastal star fort + lighthouse + bld_style_3 house."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.92, 0.76), sky_col=(0.64, 0.74, 0.84))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    add_adobe_aux_house(objs, "h0", (2.25, 0.72, rp.hill_height(2.25, 0.72) - 0.14), -0.18, 1.18, 0.88, 0.78, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 1.95, m["fol"], m["trim"])

    ox, oy = -0.78, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "hv_fnd", ox, oy, bz, 3.65, 2.65, m["drystone"], 1.70)
    objs.append(rp.add_box("hv_fort", (3.45, 2.45, 1.48), (ox, oy, bz + 0.68), m["stone"]))
    objs.append(rp.add_box("hv_gate", (0.50, 0.08, 0.74), (ox + 0.35, oy - 1.24, bz + 0.42), m["door"]))
    # Corner bartizan sentry turrets (garitas)
    for tx, ty in [(ox - 1.65, oy - 1.15), (ox + 1.65, oy - 1.15)]:
        objs.append(rp.add_cyl(f"hvt_{tx:.1f}", 0.24, 0.22, 0.72, 12, (tx, ty, bz + 1.56), m["stone"]))
        objs.append(add_round_dome(f"hvc_{tx:.1f}", 0.26, (tx, ty, bz + 1.90), m["stone"], stretch_z=0.68, segs=14))
    # Inner barracks house w/ terracotta roof
    objs += rp.add_pitched_house("hv_bar", (ox - 0.52, oy + 0.12, bz + 1.38), 0.0, 1.45, 0.92, 0.65, m["plaster"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    # Tall octagonal lighthouse w/ glowing beacon lantern + smooth European copper cupola
    lx, ly = ox + 0.95, oy + 0.15
    objs.append(rp.add_cyl("hv_lh", 0.48, 0.38, 2.65, 8, (lx, ly, bz + 2.68), m["stone"]))
    objs.append(rp.add_cyl("hv_lr", 0.46, 0.46, 0.14, 12, (lx, ly, bz + 4.02), m["sill"]))
    objs.append(rp.add_cyl("hv_lg", 0.30, 0.30, 0.48, 12, (lx, ly, bz + 4.32), m["lantern"]))
    objs.append(add_round_dome("hv_ld", 0.35, (lx, ly, bz + 4.54), m["dome_patina"], stretch_z=0.78, segs=16))
    b1.export_named(objs, "port_044.glb")


def build_081_diu():
    """port_081.png: Diu sea fortress + white chapel + lighthouse + bld_style_6 house."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_india_aux_house(objs, "h0", (2.32, 0.65, rp.hill_height(2.32, 0.65) - 0.14), -0.18, 1.15, 0.88, 0.78, m["red_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 1.9, m["fol"], m["trim"])

    ox, oy = -0.78, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "du_fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.70)
    objs.append(rp.add_box("du_fort", (3.45, 2.55, 1.42), (ox, oy, bz + 0.65), m["ochre_brick"]))
    # Bastion bartizan corner turret w/ smooth hemispherical cap
    objs.append(rp.add_cyl("du_bt", 0.36, 0.32, 0.96, 12, (ox - 1.55, oy - 1.15, bz + 1.55), m["ochre_brick"]))
    objs.append(add_round_dome("du_bc", 0.38, (ox - 1.55, oy - 1.15, bz + 2.00), m["stone"], stretch_z=0.72, segs=16))
    # Inside white-plaster chapel w/ terracotta roof
    objs += rp.add_pitched_house("du_ch", (ox + 0.35, oy + 0.05, bz + 1.32), 0.0, 1.55, 0.96, 0.82, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    # Lighthouse tower on rear left w/ smooth European slate dome
    objs.append(rp.add_cyl("du_lh", 0.44, 0.36, 2.55, 8, (ox - 0.95, oy + 0.65, bz + 2.62), m["stone"]))
    objs.append(rp.add_cyl("du_lg", 0.28, 0.28, 0.44, 12, (ox - 0.95, oy + 0.65, bz + 4.10), m["lantern"]))
    objs.append(add_round_dome("du_ld", 0.34, (ox - 0.95, oy + 0.65, bz + 4.30), m["dome_slate"], stretch_z=0.78, segs=16))
    b1.export_named(objs, "port_081.glb")


def build_083_ceylon():
    """port_083.png: Ruwanwelisaya Great White Stupa + golden ringed spire + bld_style_6 house."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.92, 0.78), sky_col=(0.64, 0.74, 0.84))
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_india_aux_house(objs, "h0", (2.35, 0.55, rp.hill_height(2.35, 0.55) - 0.14), -0.18, 1.15, 0.88, 0.78, m["red_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 1.95, m["fol"], m["trim"])

    ox, oy = -0.82, -0.20
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "cy_fnd", ox, oy, bz, 3.45, 3.15, m["drystone"], 1.65)
    # Broad stepped octagonal terrace
    objs.append(rp.add_cyl("cy_t1", 1.92, 1.88, 0.52, 8, (ox, oy, bz + 0.24), m["marble"]))
    objs.append(rp.add_cyl("cy_t2", 1.68, 1.64, 0.34, 8, (ox, oy, bz + 0.64), m["stone"]))
    # Front shrine entrance gate
    objs.append(rp.add_box("cy_gate", (0.76, 0.34, 1.05), (ox, oy - 1.62, bz + 0.52), m["marble"]))
    objs.append(rp.add_box("cy_gd", (0.34, 0.08, 0.58), (ox, oy - 1.80, bz + 0.38), m["gold"]))
    # Massive smooth white hemispherical stupa dome (NO pointed Islamic bulge!)
    objs.append(add_round_dome("cy_dome", 1.52, (ox, oy, bz + 0.78), m["white_wall"], stretch_z=0.90, segs=24, rings=12))
    # Square harmika seated FIRMLY into the dome crown (zero floating gap!)
    objs.append(rp.add_box("cy_harm", (0.76, 0.76, 0.56), (ox, oy, bz + 2.18), m["marble"]))
    objs.append(rp.add_box("cy_hcap", (0.86, 0.86, 0.10), (ox, oy, bz + 2.48), m["stone"]))
    objs.append(rp.add_cyl("cy_sp", 0.34, 0.04, 1.18, 14, (ox, oy, bz + 3.06), m["gold"]))
    objs.append(add_round_dome("cy_gt", 0.09, (ox, oy, bz + 3.60), m["gold"], stretch_z=1.0, segs=10, rings=6))
    b1.export_named(objs, "port_083.glb")


def build_096_hanoi():
    """port_096.png: One Pillar Pagoda (独柱寺) — stone lotus pillar + timber shrine + upturned terracotta roof + bld_style_4 house."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b1.add_chinese_aux_house(objs, "h0", (2.15, 0.45, rp.hill_height(2.15, 0.45) - 0.14), -0.18, 1.28, 0.90, 0.78, m["white_wall"], m["roof_dark"], m["trim"], m["glass"], m["sill"])
    objs += rp.add_palm("p0", (-3.1, -0.2, rp.hill_height(-3.1, -0.2) - 0.05), 1.9, m["fol"], m["trim"])

    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "hn_fnd", ox, oy, bz, 2.25, 2.05, m["drystone"], 1.50)
    # Stone pond lotus base + single sturdy central pillar!
    objs.append(rp.add_cyl("hn_pond", 1.15, 1.12, 0.34, 12, (ox, oy, bz + 0.16), m["stone"]))
    objs.append(rp.add_cyl("hn_pil", 0.44, 0.42, 1.48, 12, (ox, oy, bz + 1.05), m["stone"]))
    # Timber diagonal struts supporting overhanging platform
    for sx, sy in [(-0.52, -0.45), (0.52, -0.45), (-0.52, 0.45), (0.52, 0.45)]:
        objs.append(rp.add_box(f"hns_{sx:.1f}_{sy:.1f}", (0.14, 0.14, 0.92), (ox + sx * 0.65, oy + sy * 0.65, bz + 1.48), m["wood"], rot=(sy * 0.7, -sx * 0.7, 0)))
    objs.append(rp.add_box("hn_plat", (1.88, 1.68, 0.18), (ox, oy, bz + 1.88), m["wood"]))
    # Open airy timber shrine pavilion sitting lightly on the single pillar (NO chunky hanging _base box!)
    objs.append(rp.add_box("hn_core", (0.98, 0.86, 0.96), (ox, oy, bz + 2.44), m["wood"]))
    objs.append(rp.add_box("hn_door", (0.42, 0.06, 0.72), (ox, oy - 0.44, bz + 2.34), m["door"]))
    # 4 corner timber veranda posts + perimeter balustrade railing
    for px in (-0.82, 0.82):
        for py in (-0.72, 0.72):
            objs.append(rp.add_cyl(f"hnp_{px:.1f}_{py:.1f}", 0.055, 0.05, 1.04, 6, (ox + px, oy + py, bz + 2.48), m["trim"]))
    for rx in (-0.82, 0.82):
        objs.append(rp.add_box(f"hnr_x_{rx:.1f}", (0.06, 1.48, 0.24), (ox + rx, oy, bz + 2.12), m["wood"]))
    for ry in (-0.72, 0.72):
        objs.append(rp.add_box(f"hnr_y_{ry:.1f}", (1.68, 0.06, 0.24), (ox, oy + ry, bz + 2.12), m["wood"]))
    # Sweeping upturned terracotta pavilion roof
    objs.append(b1.add_hipped_roof("hn_rf", 2.38, 2.12, 0.96, (ox, oy, bz + 2.94), m["roof_red"], uv_scale=0.62))
    objs.append(rp.add_box("hn_ridge", (1.28, 0.14, 0.14), (ox, oy, bz + 3.90), m["stone"]))
    b1.export_named(objs, "port_096.glb")


def build_098_sakai():
    """port_098.png: Sakai merchant storehouse (白墙黑瓦) + tall wooden watchtower on battered stone ishigaki + bld_style_5 house."""
    rp.clear_scene()
    rp.setup_cycles()
    m = b2.mats_b2()
    objs = rp.add_terrain_and_pier(m["grass"], m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    b2.add_japanese_aux_house(objs, "h0", (2.38, 0.75, rp.hill_height(2.38, 0.75) - 0.14), -0.18, 1.15, 0.88, 0.76, m["white_wall"], m["drystone"], m["roof_black"], m["trim"], m["glass"])
    objs += rp.add_cypress("c0", (-3.15, -0.2, rp.hill_height(-3.15, -0.2) - 0.05), 2.1, m["fol"], m["trim"])

    ox, oy = -0.88, -0.22
    bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "sk_fnd", ox, oy, bz, 3.35, 2.15, m["drystone"], 1.60)
    # Main white-wall black-tile merchant kura storehouse on battered stone ishigaki!
    objs.append(rp.add_box("sk_ish", (2.35, 1.65, 0.88), (ox - 0.35, oy, bz + 0.44), m["drystone"]))
    objs.append(rp.add_box("sk_body", (2.22, 1.54, 1.18), (ox - 0.35, oy, bz + 1.44), m["white_wall"]))
    objs.append(rp.add_box("sk_door", (0.68, 0.08, 0.86), (ox + 0.15, oy - 0.79, bz + 1.18), m["door"]))
    ip.add_windows_on_box(objs, "sk_w", ox - 0.35, oy, bz + 1.15, 2.22, 1.54, 0.65, 1, 2, m["trim"], m["glass"], m["sill"])
    objs.append(b1.add_hipped_roof("sk_rf", 2.68, 1.98, 0.82, (ox - 0.35, oy, bz + 2.02), m["roof_black"], uv_scale=0.62))
    # Tall tapering wooden watchtower (火の見櫓) on the right side!
    tx, ty = ox + 1.12, oy + 0.05
    objs.append(rp.add_box("sk_tish", (1.12, 1.12, 0.96), (tx, ty, bz + 0.48), m["drystone"]))
    objs.append(rp.add_box("sk_tw", (0.98, 0.98, 0.92), (tx, ty, bz + 1.38), m["white_wall"]))
    objs.append(rp.add_cyl("sk_tt", 0.56, 0.40, 1.38, 4, (tx, ty, bz + 2.52), m["wood"], rot=(0, 0, math.pi / 4)))
    objs.append(rp.add_box("sk_tbal", (0.96, 0.96, 0.18), (tx, ty, bz + 3.22), m["wood"]))
    for px in (-0.36, 0.36):
        for py in (-0.36, 0.36):
            objs.append(rp.add_cyl(f"skp_{px:.1f}_{py:.1f}", 0.055, 0.05, 0.68, 6, (tx + px, ty + py, bz + 3.62), m["wood"]))
    objs.append(b1.add_hipped_roof("sk_trf", 1.38, 1.38, 0.58, (tx, ty, bz + 3.96), m["roof_black"], uv_scale=0.62))
    b1.export_named(objs, "port_098.glb")


if __name__ == "__main__":
    for fn in (
        build_006_valencia,
        build_019_jaffa,
        build_032_antwerp,
        build_034_copenhagen,
        build_035_hamburg,
        build_044_havana,
        build_081_diu,
        build_083_ceylon,
        build_096_hanoi,
        build_098_sakai,
    ):
        print(f"=== Bespoke Batch 3: {fn.__name__} ===")
        fn()
    print("[DONE] Batch 3 baked!")
