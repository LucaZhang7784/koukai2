"""Batch 8 (final 17 bespoke ports — modeled 1:1 from REAL b8_refs_1.png & b8_refs_2.png!):
  113 莫尔兹比, 114 科尔夫, 115 惠灵顿, 116 苏瓦, 117 诺母, 118 欧胡,
  119 塔希提, 120 朱诺, 121 巴伊阿, 122 圣大巴尔巴拉, 123 邱吉尔, 124 卡亚俄,
  125 法耳巴拉索, 126 摩伦多, 127 圣约翰, 128 蒙特维的亚, 129 法维尔.

Usage:
  blender --background --python tools/blender_bake_batch8_bespoke.py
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
import blender_bake_batch7_bespoke as b7


def mats_b8():
    m = b7.mats_b7()
    m["slate_roof"] = rp.make_tex_mat("SlateRoof", "mt_cobble_real.png", tint=(0.64, 0.70, 0.76), sat=0.22, val=0.80)
    m["thatch"] = rp.make_tex_mat("Thatch", "mt_meadow_real.png", tint=(1.38, 1.12, 0.58), sat=0.78, val=1.08)
    m["totem_teal"] = rp.make_tex_mat("TotemTeal", "mt_limestone_real.png", tint=(0.36, 0.58, 0.56), sat=0.45, val=0.78)
    m["flag_red"] = rp.make_tex_mat("FlagRed", "mt_limestone_real.png", tint=(0.82, 0.28, 0.24), sat=0.72, val=0.88)
    m["volc_stone"] = rp.make_tex_mat("VolcStone", "mt_drystone_real.png", tint=(0.46, 0.45, 0.44), sat=0.14, val=0.68)
    m["clock"] = rp.make_tex_mat("Clock", "mt_clock_real.png", tint=(1.0, 1.0, 1.0), sat=1.0, val=1.0)
    return m


def _setup(region: str):
    rp.clear_scene()
    if region == "arctic":
        rp.setup_cycles(sun_col=(0.92, 0.96, 1.04), sky_col=(0.66, 0.74, 0.86))
    elif region == "tropical":
        rp.setup_cycles(sun_col=(1.0, 0.93, 0.78), sky_col=(0.60, 0.76, 0.88))
    else:
        rp.setup_cycles(sun_col=(1.0, 0.92, 0.76), sky_col=(0.64, 0.74, 0.84))
    m = mats_b8()
    ground = m["snow"] if region == "arctic" else m["grass"]
    objs = rp.add_terrain_and_pier(ground, m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    if region == "arctic":
        _add_flat_slate_house(objs, "h0", (2.38, 0.72, rp.hill_height(2.38, 0.72) - 0.14), 1.06, 0.84, 0.86, m["wood"], m["slate_roof"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_cypress("c0", (-3.18, -0.20, rp.hill_height(-3.18, -0.20) - 0.05), 2.1, m["fol"], m["trim"])
    elif region == "tropical":
        _add_thatch_aux_house(objs, "h0", (2.38, 0.70, rp.hill_height(2.38, 0.70) - 0.14), 1.06, 0.82, 0.68, m["wood"], m["thatch"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 2.05, m["fol"], m["trim"])
    else:
        b3.add_adobe_aux_house(objs, "h0", (2.38, 0.68, rp.hill_height(2.38, 0.68) - 0.14), -0.18, 1.12, 0.86, 0.76, m["ochre_brick"], m["roof_red"], m["trim"], m["glass"], m["sill"])
        objs += rp.add_palm("p0", (-3.15, -0.15, rp.hill_height(-3.15, -0.15) - 0.05), 1.95, m["fol"], m["trim"])
    return objs, m


def _rot_z(obj, ang: float):
    obj.rotation_euler.z = ang
    return obj


def _add_prism_roof(name: str, w: float, d: float, h: float, loc, mat, style: str = "flat"):
    """Crisp triangular gable prism roof along Y axis (front gable faces -Y),
    WITH proper box-projected UVs and optional 3D stepped 'thatch' or 'tile' courses!"""
    import bmesh
    x, y, z = loc
    hw, hd = w * 0.5, d * 0.5
    bm = bmesh.new()
    v0 = bm.verts.new((-hw, -hd, 0.0))
    v1 = bm.verts.new((hw, -hd, 0.0))
    v2 = bm.verts.new((hw, hd, 0.0))
    v3 = bm.verts.new((-hw, hd, 0.0))
    v4 = bm.verts.new((0.0, -hd, h))
    v5 = bm.verts.new((0.0, hd, h))
    bm.faces.new((v0, v1, v4))
    bm.faces.new((v2, v3, v5))
    bm.faces.new((v0, v4, v5, v3))
    bm.faces.new((v1, v2, v5, v4))
    bm.faces.new((v0, v3, v2, v1))

    sl = math.hypot(hw, h)
    if style == "thatch":
        # 5 stepped horizontal overlapping thatch reed layers along the slope
        n_rows = 5
        for side in (-1.0, 1.0):
            nx = side * h / sl
            nz = hw / sl
            for row in range(n_rows):
                t0, t1 = row / n_rows, (row + 1) / n_rows
                xt, zt = side * hw * t0, h * (1.0 - t0)
                xb, zb = side * hw * t1, h * (1.0 - t1)
                lip = 0.052 + 0.014 * math.sin(row * 2.1 + x * 1.7)
                lt = bm.verts.new((xt + nx * 0.012, -hd * 0.99, zt + nz * 0.012))
                rt = bm.verts.new((xt + nx * 0.012, hd * 0.99, zt + nz * 0.012))
                lb = bm.verts.new((xb + nx * lip, -hd * 0.99, zb + nz * lip))
                rb = bm.verts.new((xb + nx * lip, hd * 0.99, zb + nz * lip))
                ld = bm.verts.new((xb, -hd * 0.99, zb))
                rd = bm.verts.new((xb, hd * 0.99, zb))
                if side < 0:
                    bm.faces.new((lt, lb, rb, rt))
                    bm.faces.new((lb, ld, rd, rb))
                else:
                    bm.faces.new((rt, rb, lb, lt))
                    bm.faces.new((rb, rd, ld, lb))
    elif style == "tile":
        # Real 3D terracotta barrel tile ribs (4 stepped courses w/ drop shadow lips)
        n_cols = max(8, int(d / 0.17))
        n_rows = 4
        rw = d / n_cols
        rib_r = rw * 0.34
        for side in (-1.0, 1.0):
            nx = side * h / sl
            nz = hw / sl
            for ci in range(n_cols):
                cy = -hd + (ci + 0.5) * rw
                for row in range(n_rows):
                    t0, t1 = row / n_rows, (row + 1) / n_rows
                    xt, zt = side * hw * t0, h * (1.0 - t0)
                    xb, zb = side * hw * t1, h * (1.0 - t1)
                    yl, yr = cy - rw * 0.44, cy + rw * 0.44
                    hv = 1.0 + 0.10 * math.sin(ci * 2.3 + row * 1.7 + x * 2.1)
                    lip_t, lip_b = 0.012, 0.040
                    rtl = bm.verts.new((xt + nx * 0.008, yl, zt + nz * 0.008))
                    rtm = bm.verts.new((xt + nx * (rib_r * 0.65 * hv + lip_t), cy, zt + nz * (rib_r * 0.65 * hv + lip_t)))
                    rtr = bm.verts.new((xt + nx * 0.008, yr, zt + nz * 0.008))
                    rbl = bm.verts.new((xb + nx * 0.016, yl, zb + nz * 0.016))
                    rbm = bm.verts.new((xb + nx * (rib_r * 0.85 * hv + lip_b), cy, zb + nz * (rib_r * 0.85 * hv + lip_b)))
                    rbr = bm.verts.new((xb + nx * 0.016, yr, zb + nz * 0.016))
                    rdl = bm.verts.new((xb, yl, zb))
                    rdm = bm.verts.new((xb, cy, zb))
                    rdr = bm.verts.new((xb, yr, zb))
                    if side < 0:
                        for f in (bm.faces.new((rtl, rbl, rbm, rtm)), bm.faces.new((rtm, rbm, rbr, rtr))):
                            f.smooth = True
                        bm.faces.new((rbl, rdl, rdm, rbm))
                        bm.faces.new((rbm, rdm, rdr, rbr))
                    else:
                        for f in (bm.faces.new((rtm, rbm, rbl, rtl)), bm.faces.new((rtr, rbr, rbm, rtm))):
                            f.smooth = True
                        bm.faces.new((rbm, rdm, rdl, rbl))
                        bm.faces.new((rbr, rdr, rdm, rbm))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (x, y, z)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    rp.box_uv(obj, 0.72 if style == "thatch" else 0.56)
    return obj


def _add_flat_slate_house(objs, name: str, loc, w: float, d: float, h: float, mat_wall, mat_roof, mat_trim, mat_glass, mat_sill):
    """Authentic Western/Arctic flat slate-roofed house — ZERO Chinese barrel tiles or rounded ridge caps!"""
    ox, oy, oz = loc
    objs.append(rp.add_box(f"{name}_base", (w * 1.04, d * 1.04, 1.05), (ox, oy, oz - 0.42), mat_wall))
    objs.append(rp.add_box(f"{name}_body", (w, d, h), (ox, oy, oz + h * 0.5 + 0.06), mat_wall))
    ip.add_windows_on_box(objs, f"{name}_w", ox, oy, oz + 0.14, w, d, h - 0.22, 1, 2 if w >= 1.2 else 1, mat_trim, mat_glass, mat_sill)
    rf = _add_prism_roof(f"{name}_rf", d + 0.26, w + 0.28, max(0.42, d * 0.48), (ox, oy, oz + h + 0.06), mat_roof, style="flat")
    rf.rotation_euler.z = math.pi * 0.5
    objs.append(rf)
    # Clean narrow timber ridge beam instead of Chinese rounded ridge tiles
    objs.append(rp.add_box(f"{name}_ridge", (w + 0.30, 0.08, 0.07), (ox, oy, oz + h + 0.06 + max(0.42, d * 0.48)), mat_trim))


def _add_thatch_aux_house(objs, name: str, loc, w: float, d: float, h: float, mat_wall, mat_thatch, mat_trim, mat_glass, mat_sill):
    """Tropical thatched aux hut with stepped reed roof courses + real UVs."""
    ox, oy, oz = loc
    objs.append(rp.add_box(f"{name}_base", (w * 1.04, d * 1.04, 1.05), (ox, oy, oz - 0.42), mat_wall))
    objs.append(rp.add_box(f"{name}_body", (w, d, h), (ox, oy, oz + h * 0.5 + 0.06), mat_wall))
    ip.add_windows_on_box(objs, f"{name}_w", ox, oy, oz + 0.14, w, d, h - 0.22, 1, 1, mat_trim, mat_glass, mat_sill)
    rf = _add_prism_roof(f"{name}_rf", d + 0.34, w + 0.34, max(0.56, d * 0.68), (ox, oy, oz + h + 0.06), mat_thatch, style="thatch")
    rf.rotation_euler.z = math.pi * 0.5
    objs.append(rf)


def _add_flag(objs, prefix: str, x: float, y: float, z: float, h: float, mat_pole, mat_flag):
    objs.append(rp.add_cyl(f"{prefix}_p", 0.035, 0.025, h, 8, (x, y, z + h * 0.5), mat_pole))
    objs.append(rp.add_box(f"{prefix}_f", (0.58, 0.04, 0.34), (x + 0.29, y, z + h - 0.18), mat_flag))


def _add_lighthouse_tower(objs, prefix: str, x: float, y: float, bz: float, r0: float, r1: float, h: float, mat_body, mat_trim, mat_glass, mat_dome):
    objs.append(rp.add_cyl(f"{prefix}_tw", r0, r1, h, 8, (x, y, bz + h * 0.5), mat_body))
    objs.append(rp.add_cyl(f"{prefix}_gl", r1 * 1.18, r1 * 1.18, 0.14, 12, (x, y, bz + h + 0.07), mat_trim))
    objs.append(rp.add_cyl(f"{prefix}_lr", r1 * 0.78, r1 * 0.78, 0.52, 12, (x, y, bz + h + 0.40), mat_glass))
    objs.append(b3.add_round_dome(f"{prefix}_dm", r1 * 0.86, (x, y, bz + h + 0.66), mat_dome, stretch_z=0.72, segs=14))
    objs.append(rp.add_cyl(f"{prefix}_fn", 0.04, 0.015, 0.36, 8, (x, y, bz + h + 1.38), mat_trim))


def build_113():
    """Port Moresby: Papua New Guinea stilt spirit house (haus tambaran) w/ tall carved gable."""
    objs, m = _setup("tropical"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 2.45, m["drystone"], 1.55)
    for sx in (ox - 0.92, ox + 0.92):
        for sy in (oy - 0.82, oy + 0.82):
            objs.append(rp.add_cyl(f"st_{sx:.1f}_{sy:.1f}", 0.13, 0.11, 1.18, 8, (sx, sy, bz + 0.59), m["wood"]))
    objs.append(rp.add_box("deck", (2.28, 2.08, 0.18), (ox, oy, bz + 1.22), m["wood"]))
    objs.append(rp.add_box("hall", (2.05, 1.88, 0.48), (ox, oy, bz + 1.52), m["ochre_brick"]))
    objs.append(_add_prism_roof("rf", 2.58, 2.38, 1.72, (ox, oy, bz + 1.66), m["thatch"], style="thatch"))
    # Carved painted front gable mask panel
    objs.append(rp.add_box("msk", (0.76, 0.08, 0.82), (ox, oy - 1.18, bz + 2.08), m["wood_red"]))
    objs.append(rp.add_box("msk_t", (0.48, 0.10, 0.46), (ox, oy - 1.20, bz + 2.12), m["white_wall"]))
    # Horned peak finials
    objs.append(rp.add_cyl("fn_f", 0.06, 0.02, 0.55, 8, (ox, oy - 1.12, bz + 3.48), m["wood"]))
    objs.append(rp.add_cyl("fn_b", 0.06, 0.02, 0.55, 8, (ox, oy + 1.12, bz + 3.48), m["wood"]))
    b1.export_named(objs, "port_113.glb")


def build_114():
    """Korf: Arctic tapered timber lighthouse w/ slate dome + adjoining log shed."""
    objs, m = _setup("arctic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 2.35, m["drystone"], 1.60)
    objs.append(rp.add_box("rock", (3.05, 2.08, 0.42), (ox, oy, bz + 0.21), m["drystone"]))
    _add_lighthouse_tower(objs, "lh", ox - 0.68, oy, bz + 0.42, 0.88, 0.56, 2.75, m["stone"], m["trim"], m["glass"], m["slate_roof"])
    objs.append(rp.add_box("lh_w", (0.28, 0.06, 0.34), (ox - 0.68, oy - 0.72, bz + 1.85), m["glass"]))
    _add_flat_slate_house(objs, "sh", (ox + 0.72, oy + 0.12, bz + 0.42), 1.38, 1.15, 0.96, m["wood"], m["slate_roof"], m["trim"], m["glass"], m["sill"])
    objs.append(rp.add_box("door", (0.42, 0.08, 0.66), (ox + 0.72, oy - 0.48, bz + 0.76), m["door"]))
    b1.export_named(objs, "port_114.glb")


def build_115():
    """Wellington: white New Zealand clapboard station cottage w/ twin brick chimneys + tall white lighthouse."""
    objs, m = _setup("arctic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.35, m["drystone"], 1.60)
    _add_flat_slate_house(objs, "ct", (ox - 0.62, oy, bz + 0.06), 1.88, 1.36, 1.12, m["white_wall"], m["slate_roof"], m["trim"], m["glass"], m["sill"])
    objs.append(rp.add_box("ch1", (0.26, 0.26, 0.88), (ox - 1.12, oy + 0.18, bz + 1.82), m["red_brick"]))
    objs.append(rp.add_box("ch2", (0.26, 0.26, 0.88), (ox - 0.25, oy + 0.18, bz + 1.82), m["red_brick"]))
    objs.append(rp.add_box("pr", (1.88, 0.48, 0.12), (ox - 0.62, oy - 0.88, bz + 0.98), m["slate_roof"]))
    objs.append(rp.add_box("door", (0.42, 0.08, 0.74), (ox - 0.62, oy - 0.70, bz + 0.44), m["door"]))
    _add_lighthouse_tower(objs, "lh", ox + 0.92, oy + 0.10, bz + 0.06, 0.76, 0.52, 3.15, m["white_wall"], m["trim"], m["glass"], m["slate_roof"])
    b1.export_named(objs, "port_115.glb")


def build_116():
    """Suva: Fiji bure w/ very tall steep thatched roof on low stone plinth."""
    objs, m = _setup("tropical"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.35, m["drystone"], 1.55)
    objs.append(rp.add_box("pl", (2.58, 1.98, 0.36), (ox, oy, bz + 0.18), m["drystone"]))
    objs.append(rp.add_box("wl", (2.22, 1.66, 0.96), (ox, oy, bz + 0.84), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.46, 0.08, 0.76), (ox, oy - 0.85, bz + 0.74), m["door"]))
    objs.append(rp.add_box("st", (0.68, 0.36, 0.24), (ox, oy - 1.12, bz + 0.12), m["wood"]))
    objs.append(b1.add_hipped_roof("rf", 2.98, 2.38, 1.68, (ox, oy, bz + 1.24), m["thatch"]))
    b1.export_named(objs, "port_116.glb")


def build_117():
    """Nome: Arctic frontier log cabin w/ brick chimney, glowing lantern & cargo crates."""
    objs, m = _setup("arctic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.35, m["drystone"], 1.55)
    _add_flat_slate_house(objs, "cb", (ox, oy, bz + 0.06), 2.48, 1.68, 1.12, m["wood"], m["slate_roof"], m["trim"], m["glass"], m["sill"])
    objs.append(rp.add_box("ch", (0.42, 0.42, 1.18), (ox + 0.72, oy + 0.28, bz + 1.88), m["red_brick"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.82), (ox - 0.18, oy - 0.86, bz + 0.48), m["door"]))
    objs.append(rp.add_box("crt1", (0.52, 0.48, 0.48), (ox + 1.18, oy - 0.68, bz + 0.28), m["trim"]))
    objs.append(rp.add_box("crt2", (0.42, 0.42, 0.42), (ox + 1.18, oy - 0.68, bz + 0.72), m["ochre_brick"]))
    b1.export_named(objs, "port_117.glb")


def build_118():
    """Oahu: Hawaiian heiau 3-step volcanic stone terraced pyramid w/ open thatched pavilion on top."""
    objs, m = _setup("tropical"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.95, m["volc_stone"], 1.65)
    objs.append(rp.add_box("t1", (3.35, 2.65, 0.62), (ox, oy, bz + 0.31), m["volc_stone"]))
    objs.append(rp.add_box("t2", (2.68, 2.08, 0.62), (ox, oy + 0.08, bz + 0.92), m["volc_stone"]))
    objs.append(rp.add_box("t3", (2.02, 1.56, 0.52), (ox, oy + 0.12, bz + 1.48), m["volc_stone"]))
    # Front stone stair ramp
    for si in range(5):
        objs.append(rp.add_box(f"st_{si}", (0.72, 0.30, 0.32 + si * 0.28), (ox, oy - 1.38 + si * 0.22, bz + 0.16 + si * 0.14), m["drystone"]))
    # Open-sided thatched pavilion
    pz = bz + 1.74
    for sx in (ox - 0.62, ox + 0.62):
        for sy in (oy - 0.35, oy + 0.55):
            objs.append(rp.add_cyl(f"p_{sx:.1f}_{sy:.1f}", 0.08, 0.07, 0.86, 8, (sx, sy, pz + 0.43), m["wood"]))
    objs.append(_add_prism_roof("rf", 1.88, 1.52, 0.88, (ox, oy + 0.10, pz + 0.82), m["thatch"], style="thatch"))
    b1.export_named(objs, "port_118.glb")


def build_119():
    """Tahiti: Polynesian marae coral-stone terrace w/ 3 upright stone slabs + open thatched pavilion."""
    objs, m = _setup("tropical"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.55, m["drystone"], 1.55)
    objs.append(rp.add_box("pl", (3.28, 2.28, 0.52), (ox, oy, bz + 0.26), m["stone"]))
    objs.append(rp.add_box("st", (0.98, 0.34, 0.28), (ox - 0.55, oy - 1.24, bz + 0.14), m["stone"]))
    # 3 upright standing stones (ahu) on left
    for i, (sx, sh) in enumerate([(-1.28, 0.92), (-0.88, 1.15), (-0.48, 0.78)]):
        objs.append(rp.add_box(f"ahu_{i}", (0.28, 0.14, sh), (ox + sx, oy + 0.18, bz + 0.52 + sh * 0.5), m["drystone"]))
    # Open thatched pavilion on right
    for sx in (ox + 0.12, ox + 1.22):
        for sy in (oy - 0.52, oy + 0.52):
            objs.append(rp.add_cyl(f"p_{sx:.1f}_{sy:.1f}", 0.08, 0.07, 0.92, 8, (sx, sy, bz + 0.98), m["wood"]))
    objs.append(_add_prism_roof("rf", 1.72, 1.58, 0.88, (ox + 0.67, oy, bz + 1.40), m["thatch"], style="thatch"))
    b1.export_named(objs, "port_119.glb")


def build_120():
    """Juneau: Tlingit carved plank longhouse + tall painted eagle totem pole."""
    objs, m = _setup("arctic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.45, m["drystone"], 1.55)
    # Tall carved totem pole on left
    tx, ty = ox - 1.28, oy - 0.45
    objs.append(rp.add_cyl("tt_base", 0.42, 0.36, 0.32, 10, (tx, ty, bz + 0.16), m["drystone"]))
    objs.append(rp.add_cyl("tt_shaft", 0.24, 0.21, 3.05, 10, (tx, ty, bz + 1.82), m["wood"]))
    objs.append(rp.add_box("tt_band1", (0.50, 0.46, 0.34), (tx, ty, bz + 1.22), m["totem_teal"]))
    objs.append(rp.add_box("tt_band2", (0.52, 0.48, 0.36), (tx, ty, bz + 2.15), m["wood_red"]))
    objs.append(rp.add_box("tt_wings", (1.28, 0.16, 0.48), (tx, ty - 0.04, bz + 2.86), m["wood_red"]))
    # Timber plank longhouse on right
    objs.append(rp.add_box("lh_wl", (2.32, 2.02, 1.18), (ox + 0.32, oy + 0.05, bz + 0.59), m["wood"]))
    objs.append(rp.add_box("lh_art", (1.78, 0.08, 0.68), (ox + 0.32, oy - 0.98, bz + 0.72), m["totem_teal"]))
    objs.append(rp.add_box("lh_door", (0.52, 0.10, 0.78), (ox + 0.32, oy - 1.00, bz + 0.42), m["wood_red"]))
    objs.append(_add_prism_roof("lh_rf", 2.68, 2.38, 0.92, (ox + 0.32, oy + 0.05, bz + 1.18), m["slate_roof"]))
    b1.export_named(objs, "port_120.glb")


def build_121():
    """Bahia (Salvador): Colonial Baroque twin-bell-tower white church + elevated skybridge lookout tower."""
    objs, m = _setup("colonial"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.65, m["drystone"], 1.75)
    objs.append(rp.add_box("cliff", (3.45, 2.35, 1.05), (ox, oy, bz + 0.52), m["drystone"]))
    cz = bz + 1.05
    objs.append(rp.add_box("nave", (1.78, 1.65, 1.75), (ox - 0.25, oy + 0.10, cz + 0.88), m["white_wall"]))
    objs.append(rp.add_box("ped", (1.28, 0.32, 0.56), (ox - 0.25, oy - 0.76, cz + 1.98), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.86), (ox - 0.25, oy - 0.78, cz + 0.46), m["door"]))
    ip.add_windows_on_box(objs, "cw", ox - 0.25, oy + 0.10, cz + 1.02, 1.78, 1.65, 0.58, 1, 2, m["trim"], m["glass"], m["sill"])
    for tx in (ox - 1.12, ox + 0.62):
        objs.append(rp.add_box(f"bt_{tx:.1f}", (0.68, 0.68, 2.65), (tx, oy - 0.58, cz + 1.32), m["white_wall"]))
        objs.append(b3.add_round_dome(f"bd_{tx:.1f}", 0.34, (tx, oy - 0.58, cz + 2.65), m["white_wall"], stretch_z=0.95, segs=14))
        objs.append(rp.add_cyl(f"bf_{tx:.1f}", 0.03, 0.015, 0.42, 6, (tx, oy - 0.58, cz + 3.16), m["gold"]))
    # Elevated Lacerda-style lookout tower on right + skybridge
    objs.append(rp.add_box("lt", (0.62, 0.62, 3.05), (ox + 1.48, oy - 0.28, bz + 1.52), m["white_wall"]))
    objs.append(rp.add_box("lt_top", (0.86, 0.86, 0.48), (ox + 1.48, oy - 0.28, bz + 3.22), m["stone"]))
    objs.append(rp.add_box("brdg", (0.82, 0.34, 0.26), (ox + 1.02, oy - 0.35, bz + 2.96), m["white_wall"]))
    b1.export_named(objs, "port_121.glb")


def build_122():
    """Santa Barbara: Spanish California adobe mission w/ curved bell-gable & arched cloister arcade."""
    objs, m = _setup("colonial"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.45, m["drystone"], 1.55)
    # Main chapel
    objs.append(rp.add_box("nv", (1.68, 2.02, 1.48), (ox - 0.78, oy + 0.05, bz + 0.74), m["white_wall"]))
    objs.append(rp.add_box("door", (0.50, 0.08, 0.84), (ox - 0.78, oy - 0.98, bz + 0.45), m["door"]))
    objs.append(_add_prism_roof("nv_rf", 1.98, 2.28, 0.76, (ox - 0.78, oy + 0.05, bz + 1.48), m["roof_red"], style="tile"))
    # Stepped bell-gable (espadaña)
    objs.append(rp.add_box("bg1", (1.28, 0.26, 0.78), (ox - 0.78, oy - 0.88, bz + 2.08), m["white_wall"]))
    objs.append(rp.add_box("bg2", (0.76, 0.26, 0.56), (ox - 0.78, oy - 0.88, bz + 2.68), m["white_wall"]))
    objs.append(rp.add_cyl("cr_v", 0.035, 0.025, 0.48, 6, (ox - 0.78, oy - 0.88, bz + 3.16), m["trim"]))
    objs.append(rp.add_box("cr_h", (0.28, 0.05, 0.05), (ox - 0.78, oy - 0.88, bz + 3.22), m["trim"]))
    # Long right cloister arcade wing
    objs.append(rp.add_box("cl_b", (1.88, 1.02, 0.98), (ox + 0.92, oy + 0.12, bz + 0.49), m["white_wall"]))
    objs.append(b1.add_hipped_roof("cl_rf", 2.18, 1.32, 0.56, (ox + 0.92, oy + 0.12, bz + 0.98), m["roof_red"]))
    for ax in (ox + 0.28, ox + 0.72, ox + 1.16, ox + 1.60):
        objs.append(rp.add_box(f"ar_{ax:.2f}", (0.24, 0.08, 0.56), (ax, oy - 0.40, bz + 0.34), m["door"]))
    b1.export_named(objs, "port_122.glb")


def build_123():
    """Churchill: Arctic grey stone star bastion fort (Fort Prince of Wales) w/ twin barracks inside."""
    objs, m = _setup("arctic"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.65)
    # 4-point star fort walls
    objs.append(rp.add_box("fw", (3.25, 2.45, 0.98), (ox, oy, bz + 0.49), m["stone"]))
    for bx, by in [(ox - 1.52, oy - 1.12), (ox + 1.52, oy - 1.12), (ox - 1.52, oy + 1.12), (ox + 1.52, oy + 1.12)]:
        objs.append(_rot_z(rp.add_box(f"bs_{bx:.1f}_{by:.1f}", (0.86, 0.86, 1.04), (bx, by, bz + 0.52), m["drystone"]), math.pi / 4))
    objs.append(rp.add_box("door", (0.54, 0.10, 0.72), (ox, oy - 1.26, bz + 0.38), m["door"]))
    # Inner courtyard twin flat slate-roofed stone barracks (authentic Fort Prince of Wales!)
    _add_flat_slate_house(objs, "bk1", (ox - 0.62, oy + 0.18, bz + 0.52), 1.02, 0.72, 0.76, m["white_wall"], m["slate_roof"], m["trim"], m["glass"], m["sill"])
    _add_flat_slate_house(objs, "bk2", (ox + 0.62, oy + 0.18, bz + 0.52), 1.02, 0.72, 0.76, m["white_wall"], m["slate_roof"], m["trim"], m["glass"], m["sill"])
    b1.export_named(objs, "port_123.glb")


def build_124():
    """Callao: Peruvian Real Felipe red-brick bastion fort w/ 4 domed garita turrets & white gate arch."""
    objs, m = _setup("colonial"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.65)
    objs.append(rp.add_box("fw", (3.25, 2.45, 1.15), (ox, oy, bz + 0.58), m["red_brick"]))
    objs.append(rp.add_box("gate", (0.98, 0.28, 1.38), (ox, oy - 1.26, bz + 0.69), m["white_wall"]))
    objs.append(rp.add_box("door", (0.48, 0.08, 0.76), (ox, oy - 1.41, bz + 0.40), m["door"]))
    for tx, ty in [(ox - 1.56, oy - 1.16), (ox + 1.56, oy - 1.16), (ox - 1.56, oy + 1.16), (ox + 1.56, oy + 1.16)]:
        objs.append(rp.add_cyl(f"g_{tx:.1f}_{ty:.1f}", 0.36, 0.32, 1.28, 12, (tx, ty, bz + 0.88), m["red_brick"]))
        objs.append(b3.add_round_dome(f"c_{tx:.1f}_{ty:.1f}", 0.36, (tx, ty, bz + 1.52), m["roof_red"], stretch_z=0.72, segs=14))
    objs += rp.add_pitched_house("in", (ox, oy + 0.25, bz + 0.96), 0.0, 1.85, 0.96, 0.68, m["white_wall"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    _add_flag(objs, "fl", ox, oy + 1.18, bz + 1.88, 0.82, m["trim"], m["flag_red"])
    b1.export_named(objs, "port_124.glb")


def build_125():
    """Valparaiso: Chilean neoclassical ochre-yellow customs palace w/ central clock dome & flag."""
    objs, m = _setup("colonial"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.35, m["drystone"], 1.60)
    objs.append(rp.add_box("pal", (3.38, 1.88, 1.58), (ox, oy, bz + 0.79), m["ochre_brick"]))
    ip.add_windows_on_box(objs, "pw", ox, oy, bz + 0.88, 3.38, 1.88, 0.54, 1, 5, m["trim"], m["glass"], m["sill"])
    # Ground-floor arcade doors
    for ax in (ox - 1.12, ox - 0.56, ox, ox + 0.56, ox + 1.12):
        objs.append(rp.add_box(f"ar_{ax:.2f}", (0.34, 0.08, 0.64), (ax, oy - 0.96, bz + 0.36), m["door"]))
    objs.append(b1.add_hipped_roof("rf", 3.62, 2.12, 0.64, (ox, oy, bz + 1.58), m["slate_roof"]))
    # Central clock cupola
    objs.append(rp.add_box("cp", (0.86, 0.86, 0.88), (ox, oy, bz + 2.36), m["white_wall"]))
    objs.append(rp.add_box("clk", (0.48, 0.08, 0.48), (ox, oy - 0.45, bz + 2.42), m["clock"]))
    objs.append(b3.add_round_dome("cd", 0.48, (ox, oy, bz + 2.80), m["slate_roof"], stretch_z=0.86, segs=14))
    _add_flag(objs, "fl", ox, oy, bz + 3.22, 0.78, m["trim"], m["flag_red"])
    b1.export_named(objs, "port_125.glb")


def build_126():
    """Mollendo: white stone terracotta-roofed port warehouse w/ cantilevered quay veranda awning."""
    objs, m = _setup("colonial"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.35, m["drystone"], 1.55)
    objs.append(rp.add_box("wh", (2.88, 1.48, 1.38), (ox, oy + 0.25, bz + 0.69), m["white_wall"]))
    objs.append(rp.add_box("door", (0.72, 0.08, 0.88), (ox - 0.78, oy - 0.51, bz + 0.46), m["door"]))
    objs.append(_add_prism_roof("rf", 3.16, 1.76, 0.86, (ox, oy + 0.25, bz + 1.38), m["roof_red"], style="tile"))
    # Cantilevered timber veranda awning + quay posts
    objs.append(rp.add_box("aw", (2.56, 0.92, 0.14), (ox + 0.22, oy - 0.86, bz + 1.06), m["roof_red"]))
    for px in (ox - 0.88, ox - 0.15, ox + 0.58, ox + 1.32):
        objs.append(rp.add_cyl(f"vp_{px:.2f}", 0.07, 0.06, 1.02, 8, (px, oy - 1.24, bz + 0.51), m["wood"]))
    objs.append(rp.add_box("quay", (3.18, 0.88, 0.24), (ox, oy - 0.98, bz + 0.12), m["drystone"]))
    b1.export_named(objs, "port_126.glb")


def build_127():
    """St. John's: Newfoundland round stone Signal Hill/Martello tower w/ crenellations & flagpole."""
    objs, m = _setup("arctic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 2.75, m["drystone"], 1.65)
    objs.append(rp.add_cyl("mnd", 1.58, 1.18, 0.62, 14, (ox, oy, bz + 0.31), m["drystone"]))
    objs.append(rp.add_cyl("tw", 1.08, 0.94, 1.88, 16, (ox, oy, bz + 1.54), m["stone"]))
    objs.append(rp.add_box("door", (0.48, 0.10, 0.78), (ox, oy - 1.04, bz + 1.02), m["door"]))
    # Crenellations around top rim
    for k in range(10):
        ang = k * (2 * math.pi / 10)
        cx, cy = ox + math.cos(ang) * 0.88, oy + math.sin(ang) * 0.88
        objs.append(_rot_z(rp.add_box(f"cr_{k}", (0.28, 0.20, 0.28), (cx, cy, bz + 2.62), m["stone"]), ang))
    _add_flag(objs, "fl", ox, oy, bz + 2.48, 1.58, m["wood"], m["flag_red"])
    b1.export_named(objs, "port_127.glb")


def build_128():
    """Montevideo: Fortaleza del Cerro hilltop star bastion fort w/ central white lighthouse & flag."""
    objs, m = _setup("colonial"); ox, oy = -0.78, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.65)
    objs.append(rp.add_box("fw", (3.25, 2.45, 0.92), (ox, oy, bz + 0.46), m["stone"]))
    for bx, by in [(ox - 1.52, oy - 1.12), (ox + 1.52, oy - 1.12), (ox - 1.52, oy + 1.12), (ox + 1.52, oy + 1.12)]:
        objs.append(_rot_z(rp.add_box(f"bs_{bx:.1f}_{by:.1f}", (0.78, 0.78, 0.98), (bx, by, bz + 0.49), m["ochre_brick"]), math.pi / 4))
    objs.append(rp.add_box("gate", (0.86, 0.26, 1.08), (ox, oy - 1.26, bz + 0.54), m["ochre_brick"]))
    objs.append(rp.add_box("door", (0.44, 0.08, 0.68), (ox, oy - 1.40, bz + 0.36), m["door"]))
    _add_lighthouse_tower(objs, "lh", ox, oy + 0.12, bz + 0.92, 0.58, 0.40, 2.05, m["white_wall"], m["trim"], m["glass"], m["slate_roof"])
    _add_flag(objs, "fl", ox + 0.92, oy + 0.25, bz + 0.92, 1.02, m["trim"], m["flag_red"])
    b1.export_named(objs, "port_128.glb")


def build_129():
    """Cape Farewell: Arctic snow-dusted Nordic timber boathouse + red-domed coastal lighthouse."""
    objs, m = _setup("arctic"); ox, oy = -0.80, -0.20; bz = rp.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.55, m["drystone"], 1.65)
    objs.append(rp.add_box("rock", (3.15, 2.25, 0.48), (ox, oy, bz + 0.24), m["drystone"]))
    objs.append(rp.add_box("snow_c", (1.35, 1.15, 0.22), (ox - 1.02, oy - 0.55, bz + 0.50), m["snow"]))
    _add_flat_slate_house(objs, "bh", (ox - 0.35, oy - 0.10, bz + 0.48), 1.98, 1.52, 1.08, m["wood"], m["slate_roof"], m["trim"], m["glass"], m["sill"])
    objs.append(rp.add_box("door", (0.46, 0.08, 0.76), (ox - 0.35, oy - 0.88, bz + 0.86), m["door"]))
    _add_lighthouse_tower(objs, "lh", ox + 0.98, oy + 0.42, bz + 0.48, 0.56, 0.40, 2.38, m["white_wall"], m["trim"], m["glass"], m["roof_red"])
    b1.export_named(objs, "port_129.glb")


if __name__ == "__main__":
    for fn in (
        build_113, build_114, build_115, build_116, build_117, build_118,
        build_119, build_120, build_121, build_122, build_123, build_124,
        build_125, build_126, build_127, build_128, build_129,
    ):
        print(f"=== Bespoke Batch 8 (FINAL): {fn.__name__} ===")
        fn()
    print("[DONE] Batch 8 (17 final ports — 130/130 COMPLETE!) baked!")
