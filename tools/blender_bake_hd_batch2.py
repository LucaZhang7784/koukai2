"""HD Batch 2 (12 Iconic Gold-Standard 45k+ tris / 2048x2048 Cycles GI + Soft Sepia Ink!):
  013 威尼斯, 016 雅典 (NO roof!), 018 亚力山卓, 029 伦敦, 033 阿母斯特丹, 075 开罗,
  085 果阿, 094 泉州, 095 澳门, 097 长安 (low flat crown!), 010 那不勒斯, 008 热那亚.

Usage:
  blender --background --python tools/blender_bake_hd_batch2.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector, Matrix

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_regional_ports as rp
import blender_bake_batch2_bespoke as b2
import blender_bake_batch3_bespoke as b3
import blender_bake_showcase_3 as s3

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _mats():
    m = s3.make_crisp_mats()
    m["brick_red"] = lb.make_tex_mat("BrickRed", "mt_limestone_real.png", tint=(0.82, 0.36, 0.26), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.88)
    m["ochre"] = lb.make_tex_mat("Ochre", "mt_ochre_real.png", tint=(1.00, 0.92, 0.76), roughness=1.0, nrm_str=0.0, sat=0.80, val=1.00)
    m["lisbon_sienna"] = lb.make_tex_mat("RoofSienna", "mt_terracotta_real.png", tint=(0.86, 0.62, 0.50), roughness=1.0, nrm_str=0.0, sat=0.66, val=0.80)
    m["lisbon_clay"] = lb.make_tex_mat("RoofClay", "mt_terracotta_real.png", tint=(0.78, 0.56, 0.46), roughness=1.0, nrm_str=0.0, sat=0.62, val=0.76)
    m["lisbon_rose"] = lb.make_tex_mat("RoofRose", "mt_terracotta_real.png", tint=(0.84, 0.58, 0.52), roughness=1.0, nrm_str=0.0, sat=0.62, val=0.78)
    # Matte dusty clay shader specifically for 3D-ribbed village roofs (NO double-stacked puffy tile texture!)
    m["rib_sienna"] = lb.make_tex_mat("RibSienna", "mt_limestone_real.png", tint=(0.74, 0.36, 0.25), roughness=1.0, nrm_str=0.0, sat=0.70, val=0.76)
    m["rib_clay"] = lb.make_tex_mat("RibClay", "mt_limestone_real.png", tint=(0.66, 0.34, 0.24), roughness=1.0, nrm_str=0.0, sat=0.64, val=0.72)
    m["rib_rose"] = lb.make_tex_mat("RibRose", "mt_limestone_real.png", tint=(0.72, 0.35, 0.28), roughness=1.0, nrm_str=0.0, sat=0.64, val=0.74)
    m["clock"] = lb.make_tex_mat("Clock", "mt_clock_real.png", tint=(1.0, 1.0, 1.0), roughness=1.0, nrm_str=0.0, sat=1.0, val=1.0)
    m["rose"] = lb.make_tex_mat("Rose", "mt_window_rose_real.png", tint=(1.0, 1.0, 1.0), roughness=1.0, nrm_str=0.0, sat=1.0, val=1.0)
    m["dome_bronze"] = lb.make_tex_mat("DomeBronze", "mt_dome_real.png", tint=(1.04, 0.84, 0.46), roughness=0.78, nrm_str=0.0, sat=0.76, val=0.96)
    m["glass"] = lb.make_tex_mat("WindowReal", "mt_window_real.png", tint=(1.0, 1.0, 1.0), roughness=1.0, nrm_str=0.0, sat=1.0, val=1.0)
    m["door"] = lb.make_tex_mat("DoorReal", "mt_door_real.png", tint=(1.0, 1.0, 1.0), roughness=1.0, nrm_str=0.0, sat=1.0, val=1.0)
    m["flag_red"] = lb.make_solid_mat("FlagRed", (0.72, 0.22, 0.18), roughness=0.92)
    return m


def _add_clean_hipped_house(objs, name: str, loc, rot_z: float, w: float, d: float, h: float, mat_wall, mat_roof, mat_trim, mat_dark):
    """Clean cohesive Mediterranean / Goan village house with smooth 4-slope hipped roof (NO clunky bargeboards or pegs!)."""
    import blender_bake_batch1_bespoke as b1
    ox, oy, oz = loc
    rm = Matrix.Rotation(rot_z, 4, "Z")

    def place(lx, ly, lz):
        return Vector((ox, oy, oz)) + (rm @ Vector((lx, ly, lz)))

    objs.append(lb.add_box(f"{name}_fnd", (w * 1.04, d * 1.04, 1.15), place(0, 0, -0.45), mat_trim, rot=(0, 0, rot_z), bevel_w=0.015))
    objs.append(lb.add_box(f"{name}_bd", (w, d, h), place(0, 0, h * 0.5 + 0.06), mat_wall, rot=(0, 0, rot_z), bevel_w=0.02))
    objs.append(lb.add_box(f"{name}_blt", (w + 0.08, d + 0.08, 0.08), place(0, 0, h + 0.06), mat_trim, rot=(0, 0, rot_z), bevel_w=0.012))
    for wx in (-w * 0.25, w * 0.25):
        objs.append(lb.add_box(f"{name}_wf_{wx:.1f}", (0.18, 0.06, 0.26), place(wx, -d * 0.5 - 0.02, h * 0.62), mat_dark, rot=(0, 0, rot_z), bevel_w=0.005))
        objs.append(lb.add_box(f"{name}_ws_{wx:.1f}", (0.24, 0.10, 0.05), place(wx, -d * 0.5 - 0.03, h * 0.62 - 0.15), mat_trim, rot=(0, 0, rot_z), bevel_w=0.008))
    rf = b1.add_hipped_roof(f"{name}_rf", w + 0.28, d + 0.28, max(0.42, d * 0.44), place(0, 0, h + 0.09), mat_roof)
    rf.rotation_euler.z = rot_z
    objs.append(rf)


def _add_village(region: str):
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = _mats()
    objs = []
    objs += lb.add_hillside_terrain(m["meadow"], m["cobble"])
    objs += lb.add_pier_and_quay(m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    house_specs = [
        ("h1", (1.28, -0.58), 0.16, 1.24, 0.94, 0.84),
        ("h2", (2.38, 0.10), -0.26, 1.12, 0.88, 0.78),
        ("h3", (1.28, 0.92), 0.05, 1.40, 1.02, 0.94),
        ("h4", (2.44, 1.54), 0.24, 1.20, 0.92, 0.82),
        ("h5", (-2.50, 0.78), 0.34, 1.14, 0.88, 0.80),
        ("h6", (-2.18, 1.98), -0.14, 1.32, 0.96, 0.90),
        ("h7", (0.32, 2.24), 0.12, 1.38, 1.00, 0.92),
        ("h8", (-1.00, 2.62), -0.20, 1.16, 0.90, 0.78),
        ("h9", (1.60, 2.66), -0.08, 1.22, 0.92, 0.86),
    ]
    plasters = [m["cream_wall"], m["peach_wall"], m["white_wall"]]
    med_roofs = [m["rib_sienna"], m["rib_clay"], m["rib_rose"]]
    for i, (name, (hx, hy), rz, w, d, h) in enumerate(house_specs):
        hz = lb.hill_height(hx, hy) - 0.08
        if region == "med":
            objs += lb.add_house(name, (hx, hy, hz), rz, w, d, h, plasters[i % 3], med_roofs[i % 3], m["trim"], m["dark"])
        elif region == "india":
            objs += lb.add_house(name, (hx, hy, hz), rz, w, d, h, m["brick_red"] if i % 2 == 0 else m["cream_wall"], med_roofs[i % 3], m["trim"], m["dark"])
        elif region == "islamic":
            s3.add_ottoman_house_hd(objs, name, (hx, hy, hz), w, d, h, plasters[i % 3], m["trim"], m["dome_patina"], m["dark"], rot_z=rz, with_dome=True)
        elif region == "north":
            s3.add_shingled_slate_house_hd(objs, name, (hx, hy, hz), w, d, h, m["brick_red"] if i % 2 == 0 else m["cream_wall"], m["slate_flat"], m["trim"], m["dark"], rot_z=rz, chimney=True, mat_snow=None)
        elif region == "china":
            s3.add_japanese_machiya_hd(objs, name, (hx, hy, hz), w, d, h, m, rot_z=rz)
    for i, (cx, cy, ch) in enumerate([(-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58), (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65), (-2.28, -0.88, 1.75)]):
        objs += lb.add_cypress(f"cyp_{i}", (cx, cy, lb.hill_height(cx, cy) - 0.06), ch, m["cypress"], m["trim"])
    for i, (ox_, oy_, os_) in enumerate([(1.88, -1.05, 0.95), (2.95, 0.75, 1.05), (-3.15, 0.45, 0.98), (0.98, 1.82, 0.92), (-2.65, 2.68, 1.12), (2.75, 2.65, 0.96), (0.18, -1.48, 0.78)]):
        objs += lb.add_olive_tree(f"ol_{i}", (ox_, oy_, lb.hill_height(ox_, oy_) - 0.05), os_, m["olive"], m["trim"])
    return objs, m


def _fit_quad_unit_uv(obj):
    """Map front (-Y) face of a single clock/rose box cleanly upright to [0,1]x[0,1]."""
    me = obj.data
    if len(me.uv_layers) == 0:
        me.uv_layers.new(name="UVMap")
    uv_layer = me.uv_layers[0].data
    xs = [v.co.x for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    dx = max(1e-5, x1 - x0)
    dz = max(1e-5, z1 - z0)
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv_layer[li].uv = ((v.x - x0) / dx, (v.z - z0) / dz)
    return obj


def _seat_dome_finial(objs, prefix, x, y, dm_z, dm_r, stretch_z, mat_dome, mat_fin, segs=24):
    objs.append(b3.add_round_dome(f"{prefix}_dm", dm_r, (x, y, dm_z), mat_dome, stretch_z=stretch_z, segs=segs))
    cz = dm_z + dm_r * stretch_z
    objs.append(lb.add_cyl(f"{prefix}_fb", 0.08, 0.05, 0.10, 10, (x, y, cz + 0.01), mat_fin))
    objs.append(lb.add_cyl(f"{prefix}_fn", 0.035, 0.012, 0.36, 8, (x, y, cz + 0.18), mat_fin))


def build_013():
    """Venice: Doge's Palace — lower white marble Gothic arcade + upper peach wall + crenellated parapet."""
    objs, m = _add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.35, m["drystone"], 1.65)
    objs.append(lb.add_box("low", (3.45, 1.98, 1.05), (ox, oy, bz + 0.52), m["white_wall"], bevel_w=0.02))
    for i in range(7):
        ax = ox - 1.38 + i * 0.46
        objs.append(lb.add_box(f"ar_{i}", (0.28, 0.08, 0.72), (ax, oy - 1.00, bz + 0.38), m["dark"], bevel_w=0.005))
        objs.append(lb.add_box(f"up_{i}", (0.18, 0.06, 0.42), (ax, oy - 1.00, bz + 1.24), m["dark"], bevel_w=0.005))
    objs.append(lb.add_box("blt", (3.56, 2.08, 0.12), (ox, oy, bz + 1.06), m["stone"], bevel_w=0.016))
    objs.append(lb.add_box("up", (3.45, 1.98, 1.48), (ox, oy, bz + 1.82), m["peach_wall"], bevel_w=0.02))
    for wx in (-1.05, 0.0, 1.05):
        objs.append(lb.add_box(f"mw_{wx:.1f}", (0.34, 0.08, 0.68), (ox + wx, oy - 1.00, bz + 1.92), m["dark"], bevel_w=0.006))
        objs.append(lb.add_box(f"ms_{wx:.1f}", (0.44, 0.12, 0.08), (ox + wx, oy - 1.01, bz + 1.56), m["white_wall"], bevel_w=0.01))
    objs.append(lb.add_box("rf", (3.32, 1.84, 0.16), (ox, oy, bz + 2.60), m["dome_patina"], bevel_w=0.018))
    for i in range(9):
        mx = ox - 1.56 + i * 0.39
        objs.append(lb.add_box(f"mf_{i}", (0.14, 0.12, 0.28), (mx, oy - 0.96, bz + 2.74), m["white_wall"], bevel_w=0.012))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_013_venice.glb", TEX_DIR / "port_013_venice_atlas.png", PREVIEW_DIR / "hd2_013.png")


def build_016():
    """Athens: Parthenon — stepped marble stylobate + open Doric colonnade (NO ROOF per user rule!)."""
    objs, m = _add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.35, m["drystone"], 1.65)
    for si, (sw, sd, sh) in enumerate([(3.45, 2.08, 0.24), (3.25, 1.88, 0.22), (3.05, 1.68, 0.20)]):
        objs.append(lb.add_box(f"st_{si}", (sw, sd, sh), (ox, oy, bz + 0.12 + si * 0.22), m["cream_wall"], bevel_w=0.016))
    cz = bz + 0.66
    for i in range(6):
        cx = ox - 1.32 + i * 0.528
        for sy in (-0.68, 0.68):
            objs.append(lb.add_cyl(f"cl_{i}_{sy:.1f}", 0.13, 0.11, 1.58, 16, (cx, oy + sy, cz + 0.79), m["cream_wall"]))
    for j in (1, 2):
        cy = oy - 0.68 + j * 0.453
        for sx in (-1.32, 1.32):
            objs.append(lb.add_cyl(f"cs_{j}_{sx:.1f}", 0.13, 0.11, 1.58, 16, (ox + sx, cy, cz + 0.79), m["cream_wall"]))
    # Open ruined entablature beams around perimeter (hollow open sky inside — NO ROOF!)
    objs.append(lb.add_box("eb_f", (2.98, 0.28, 0.30), (ox, oy - 0.68, cz + 1.72), m["stone"], bevel_w=0.018))
    objs.append(lb.add_box("eb_b", (2.98, 0.28, 0.30), (ox, oy + 0.68, cz + 1.72), m["stone"], bevel_w=0.018))
    objs.append(lb.add_box("eb_l", (0.28, 1.62, 0.30), (ox - 1.32, oy, cz + 1.72), m["stone"], bevel_w=0.018))
    objs.append(lb.add_box("eb_r", (0.28, 1.62, 0.30), (ox + 1.32, oy, cz + 1.72), m["stone"], bevel_w=0.018))
    # Clean classical Greek marble triangular pediments (front & rear, NO crossed sticks, open ruined colonnade center!)
    import bmesh
    for py_s, tag in ((-0.68, "f"), (0.68, "b")):
        bm_p = bmesh.new()
        hw, hd, ph = 1.56, 0.16, 0.64
        v0 = bm_p.verts.new((-hw, -hd, 0.0))
        v1 = bm_p.verts.new((hw, -hd, 0.0))
        v2 = bm_p.verts.new((0.0, -hd, ph))
        v3 = bm_p.verts.new((-hw, hd, 0.0))
        v4 = bm_p.verts.new((hw, hd, 0.0))
        v5 = bm_p.verts.new((0.0, hd, ph))
        bm_p.faces.new((v0, v1, v2))
        bm_p.faces.new((v4, v3, v5))
        bm_p.faces.new((v0, v2, v5, v3))
        bm_p.faces.new((v1, v4, v5, v2))
        bm_p.faces.new((v0, v3, v4, v1))
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        mp = bpy.data.meshes.new(f"pd_{tag}_m")
        bm_p.to_mesh(mp)
        bm_p.free()
        po = bpy.data.objects.new(f"pd_{tag}", mp)
        po.location = (ox, oy + py_s, cz + 1.87)
        bpy.context.collection.objects.link(po)
        po.data.materials.append(m["cream_wall"])
        lb.box_uv(po, 0.60)
        objs.append(po)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_016_athens.glb", TEX_DIR / "port_016_athens_atlas.png", PREVIEW_DIR / "hd2_016.png")


def build_018():
    """Alexandria: Citadel of Qaitbay — 4 round crenellated corner towers + textured patina dome!"""
    objs, m = _add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fw", (3.15, 2.35, 1.38), (ox, oy, bz + 0.69), m["cream_wall"], bevel_w=0.025))
    objs.append(lb.add_box("dr", (0.56, 0.08, 0.88), (ox, oy - 1.19, bz + 0.46), m["dark"], bevel_w=0.008))
    for tx, ty in [(ox - 1.48, oy - 1.08), (ox + 1.48, oy - 1.08), (ox - 1.48, oy + 1.08), (ox + 1.48, oy + 1.08)]:
        objs.append(lb.add_cyl(f"t_{tx:.1f}_{ty:.1f}", 0.48, 0.46, 1.88, 18, (tx, ty, bz + 0.94), m["cream_wall"]))
        for k in range(8):
            ang = k * (2 * math.pi / 8)
            objs.append(lb.add_box(f"m_{tx:.1f}_{ty:.1f}_{k}", (0.18, 0.12, 0.22), (tx + math.cos(ang) * 0.42, ty + math.sin(ang) * 0.42, bz + 1.98), m["stone"], rot=(0, 0, ang), bevel_w=0.012))
    objs.append(lb.add_box("mosq", (1.68, 1.42, 0.88), (ox, oy + 0.15, bz + 1.72), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_cyl("drum", 0.62, 0.60, 0.44, 18, (ox, oy + 0.15, bz + 2.34), m["cream_wall"]))
    objs.append(rp.add_dome("dm", 0.64, (ox, oy + 0.15, bz + 2.54), m["dome_patina"], stretch_z=0.78, segs=24))
    cz = bz + 2.54 + 0.64 * 0.78
    objs.append(lb.add_cyl("fn", 0.035, 0.012, 0.42, 8, (ox, oy + 0.15, cz + 0.18), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_018_alexandria.glb", TEX_DIR / "port_018_alexandria_atlas.png", PREVIEW_DIR / "hd2_018.png")


def build_029():
    """London: White Tower — pale-stone square keep w/ 4 domed corner turrets & seated weathervanes!"""
    objs, m = _add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.75, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("kp", (2.88, 2.28, 2.95), (ox, oy, bz + 1.48), m["white_wall"], bevel_w=0.028))
    for hz in (1.15, 2.15, 2.96):
        objs.append(lb.add_box(f"bl_{hz:.1f}", (3.02, 2.42, 0.12), (ox, oy, bz + hz), m["stone_cool"], bevel_w=0.016))
    for wz in (1.62, 2.52):
        for wx in (-0.86, 0.0, 0.86):
            objs.append(lb.add_box(f"w_{wz:.1f}_{wx:.2f}", (0.28, 0.06, 0.48), (ox + wx, oy - 1.15, bz + wz), m["dark"], bevel_w=0.006))
            objs.append(lb.add_box(f"s_{wz:.1f}_{wx:.2f}", (0.36, 0.10, 0.06), (ox + wx, oy - 1.16, bz + wz - 0.25), m["stone_cool"], bevel_w=0.01))
    for tx, ty in [(ox - 1.38, oy - 1.08), (ox + 1.38, oy - 1.08), (ox - 1.38, oy + 1.08), (ox + 1.38, oy + 1.08)]:
        objs.append(lb.add_box(f"t_{tx:.1f}_{ty:.1f}", (0.64, 0.64, 3.72), (tx, ty, bz + 1.86), m["white_wall"], bevel_w=0.02))
        _seat_dome_finial(objs, f"td_{tx:.1f}_{ty:.1f}", tx, ty, bz + 3.72, 0.34, 0.92, m["dome_slate"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_029_london.glb", TEX_DIR / "port_029_london_atlas.png", PREVIEW_DIR / "hd2_029.png")


def build_033():
    """Amsterdam: Westerkerk red-brick clock tower w/ white stone trim, clock dial & patina cupola!"""
    objs, m = _add_village("north"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.25, 2.25, m["drystone_cool"], 1.65)
    objs.append(lb.add_box("tw1", (1.68, 1.68, 2.85), (ox, oy, bz + 1.42), m["brick_red"], bevel_w=0.024))
    for hz in (1.45, 2.86):
        objs.append(lb.add_box(f"bl_{hz:.1f}", (1.84, 1.84, 0.14), (ox, oy, bz + hz), m["white_wall"], bevel_w=0.016))
    objs.append(lb.add_box("tw2", (1.36, 1.36, 1.24), (ox, oy, bz + 3.48), m["brick_red"], bevel_w=0.02))
    objs.append(_fit_quad_unit_uv(lb.add_box("clk", (0.64, 0.08, 0.64), (ox, oy - 0.69, bz + 3.54), m["clock"], bevel_w=0.0)))
    objs.append(lb.add_cyl("lt", 0.56, 0.52, 0.78, 12, (ox, oy, bz + 4.48), m["white_wall"]))
    _seat_dome_finial(objs, "cp", ox, oy, bz + 4.86, 0.54, 0.92, m["dome_patina"], m["dome_bronze"], segs=22)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_033_amsterdam.glb", TEX_DIR / "port_033_amsterdam_atlas.png", PREVIEW_DIR / "hd2_033.png")


def build_075():
    """Cairo: Citadel of Saladin / Muhammad Ali Mosque (NOT pyramids!) + 2 tall Ottoman minarets."""
    objs, m = _add_village("islamic"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.75, 2.85, m["drystone"], 1.75)
    objs.append(lb.add_box("cit", (3.55, 2.65, 1.48), (ox, oy, bz + 0.74), m["cream_wall"], bevel_w=0.026))
    for wx in (-1.22, -0.68, 0.68, 1.22):
        objs.append(_fit_quad_unit_uv(lb.add_box(f"cw_{wx:.2f}", (0.26, 0.06, 0.44), (ox + wx, oy - 1.34, bz + 0.88), m["glass"], bevel_w=0.0)))
        objs.append(lb.add_box(f"cs_{wx:.2f}", (0.34, 0.10, 0.06), (ox + wx, oy - 1.35, bz + 0.64), m["stone"], bevel_w=0.01))
    for i in range(7):
        mx = ox - 1.56 + i * 0.52
        objs.append(lb.add_box(f"cm_{i}", (0.22, 0.16, 0.22), (mx, oy - 1.30, bz + 1.58), m["stone"], bevel_w=0.012))
    objs.append(_fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.90), (ox, oy - 1.34, bz + 0.48), m["door"], bevel_w=0.0)))
    mz = bz + 1.48
    objs.append(lb.add_box("mq", (2.48, 1.98, 1.24), (ox, oy + 0.12, mz + 0.62), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_cyl("dr_m", 0.86, 0.84, 0.52, 24, (ox, oy + 0.12, mz + 1.48), m["cream_wall"]))
    objs.append(rp.add_dome("md", 0.88, (ox, oy + 0.12, mz + 1.74), m["dome_slate"], stretch_z=0.78, segs=28))
    for dy_s in (-0.84, 0.84):
        objs.append(rp.add_dome(f"hd_{dy_s:.1f}", 0.52, (ox, oy + 0.12 + dy_s, mz + 1.28), m["dome_slate"], stretch_z=0.68, segs=20))
    for mi, mx in enumerate((ox - 1.36, ox + 1.36)):
        objs.append(lb.add_cyl(f"mn_{mi}", 0.16, 0.11, 3.65, 14, (mx, oy - 0.62, mz + 1.82), m["cream_wall"]))
        objs.append(lb.add_cyl(f"mc_{mi}", 0.13, 0.02, 0.92, 14, (mx, oy - 0.62, mz + 4.10), m["dome_slate"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_075_cairo.glb", TEX_DIR / "port_075_cairo_atlas.png", PREVIEW_DIR / "hd2_075.png")


def build_085():
    """Goa: Basilica of Bom Jesus — red & cream Baroque facade w/ rose window & Lisbon terracotta nave."""
    objs, m = _add_village("india"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("nv", (2.68, 2.15, 1.98), (ox, oy + 0.22, bz + 0.99), m["brick_red"], bevel_w=0.024))
    objs.append(lb.add_box("fac", (2.82, 0.36, 2.88), (ox, oy - 0.88, bz + 1.44), m["cream_wall"], bevel_w=0.022))
    objs.append(_fit_quad_unit_uv(lb.add_box("dr", (0.62, 0.08, 0.98), (ox, oy - 1.08, bz + 0.52), m["door"], bevel_w=0.0)))
    for wx in (-0.86, 0.86):
        objs.append(_fit_quad_unit_uv(lb.add_box(f"gw_{wx:.2f}", (0.28, 0.06, 0.48), (ox + wx, oy - 1.08, bz + 1.56), m["glass"], bevel_w=0.0)))
        objs.append(lb.add_box(f"gs_{wx:.2f}", (0.36, 0.10, 0.06), (ox + wx, oy - 1.09, bz + 1.30), m["stone"], bevel_w=0.01))
    # Paired pilasters framing Baroque facade
    for px in (-1.28, -0.58, 0.58, 1.28):
        objs.append(lb.add_box(f"pl_{px:.2f}", (0.14, 0.12, 2.78), (ox + px, oy - 1.06, bz + 1.44), m["stone"], bevel_w=0.012))
    objs.append(_fit_quad_unit_uv(lb.add_box("rs", (0.58, 0.08, 0.58), (ox, oy - 1.08, bz + 1.78), m["rose"], bevel_w=0.0)))
    objs.append(lb.add_box("gb", (1.68, 0.34, 0.88), (ox, oy - 0.88, bz + 3.28), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_box("crv", (0.08, 0.08, 0.52), (ox, oy - 0.88, bz + 3.92), m["dome_bronze"], bevel_w=0.008))
    objs.append(lb.add_box("crh", (0.34, 0.08, 0.08), (ox, oy - 0.88, bz + 3.98), m["dome_bronze"], bevel_w=0.008))
    # Rear bell turret with smooth round dome
    objs.append(lb.add_box("bt", (0.64, 0.64, 3.05), (ox - 1.18, oy + 0.92, bz + 1.52), m["brick_red"], bevel_w=0.02))
    _seat_dome_finial(objs, "btd", ox - 1.18, oy + 0.92, bz + 3.05, 0.32, 0.86, m["dome_bronze"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_085.glb", TEX_DIR / "port_085_atlas.png", PREVIEW_DIR / "hd2_085.png")


def build_094():
    """Quanzhou: Kaiyuan Twin 5-tier Octagonal Stone Pagodas w/ broad upturned stone eaves!"""
    objs, m = _add_village("china"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.35, m["drystone"], 1.65)
    for pi, px in enumerate((ox - 1.02, ox + 0.82)):
        zc = bz
        objs.append(lb.add_cyl(f"p{pi}_pl", 0.92, 0.88, 0.36, 8, (px, oy, zc + 0.18), m["drystone"]))
        zc += 0.36
        for ti in range(5):
            rad = 0.72 - ti * 0.095
            th = 0.64 - ti * 0.04
            objs.append(lb.add_cyl(f"p{pi}_b{ti}", rad, rad * 0.94, th, 8, (px, oy, zc + th * 0.5), m["stone"]))
            objs.append(lb.add_cyl(f"p{pi}_e{ti}", rad + 0.24, rad + 0.06, 0.16, 8, (px, oy, zc + th + 0.06), m["stone_cool"]))
            objs.append(lb.add_box(f"p{pi}_d{ti}", (0.18, 0.06, 0.34), (px, oy - rad * 0.92, zc + th * 0.45), m["dark"], bevel_w=0.005))
            zc += th + 0.12
        objs.append(lb.add_cyl(f"p{pi}_fn", 0.06, 0.018, 0.68, 8, (px, oy, zc + 0.28), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_094_quanzhou.glb", TEX_DIR / "port_094_quanzhou_atlas.png", PREVIEW_DIR / "hd2_094.png")


def build_095():
    """Macao: Ruins of St. Paul's — wide ornate 3-tier granite Baroque facade atop broad front stairs!"""
    objs, m = _add_village("china"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.35, m["drystone"], 1.65)
    for si in range(5):
        objs.append(lb.add_box(f"st_{si}", (3.25, 0.28, 0.18 + si * 0.14), (ox, oy - 1.15 + si * 0.24, bz + 0.09 + si * 0.07), m["stone"], bevel_w=0.012))
    fz = bz + 0.64
    objs.append(lb.add_box("f1", (3.15, 0.42, 1.38), (ox, oy + 0.10, fz + 0.69), m["cream_wall"], bevel_w=0.022))
    objs.append(lb.add_box("f2", (2.68, 0.40, 1.18), (ox, oy + 0.10, fz + 1.98), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_box("f3", (1.68, 0.36, 0.88), (ox, oy + 0.10, fz + 3.00), m["cream_wall"], bevel_w=0.02))
    for cx in (-1.28, -0.54, 0.54, 1.28):
        objs.append(lb.add_cyl(f"c1_{cx:.2f}", 0.09, 0.08, 1.32, 12, (ox + cx, oy - 0.14, fz + 0.69), m["stone"]))
    for dx in (-0.88, 0.0, 0.88):
        objs.append(lb.add_box(f"dr_{dx:.2f}", (0.40 if dx == 0 else 0.28, 0.08, 0.84 if dx == 0 else 0.66), (ox + dx, oy - 0.13, fz + 0.44), m["dark"], bevel_w=0.006))
    objs.append(lb.add_box("crv", (0.08, 0.08, 0.56), (ox, oy + 0.10, fz + 3.68), m["dome_bronze"], bevel_w=0.008))
    objs.append(lb.add_box("crh", (0.34, 0.08, 0.08), (ox, oy + 0.10, fz + 3.74), m["dome_bronze"], bevel_w=0.008))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_095_macao.glb", TEX_DIR / "port_095_macao_atlas.png", PREVIEW_DIR / "hd2_095.png")


def build_097():
    """Chang'an: Big Wild Goose Pagoda — broad 7-tier ochre brick pagoda + LOW FLAT dark-grey brick crown!"""
    objs, m = _add_village("china"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.15, 3.15, m["drystone"], 1.65)
    objs.append(lb.add_box("plat", (2.88, 2.88, 0.46), (ox, oy, bz + 0.23), m["stone"], bevel_w=0.02))
    zc = bz + 0.46
    for ti in range(7):
        tw = 2.08 - ti * 0.16
        th = 0.66 - ti * 0.025
        objs.append(lb.add_box(f"b{ti}", (tw, tw, th), (ox, oy, zc + th * 0.5), m["ochre"], bevel_w=0.018))
        objs.append(lb.add_box(f"e{ti}", (tw + 0.28, tw + 0.28, 0.11), (ox, oy, zc + th + 0.04), m["ochre"], bevel_w=0.014))
        objs.append(lb.add_box(f"d{ti}", (0.24, 0.06, 0.36), (ox, oy - tw * 0.5 - 0.02, zc + th * 0.44), m["dark"], bevel_w=0.005))
        zc += th + 0.08
    # LOW FLAT dark-grey brick stepped crown (NO tall pointed spire!)
    objs.append(lb.add_box("cap1", (0.98, 0.98, 0.14), (ox, oy, zc + 0.07), m["roof_black"], bevel_w=0.015))
    objs.append(lb.add_box("cap2", (0.64, 0.64, 0.12), (ox, oy, zc + 0.19), m["roof_black"], bevel_w=0.015))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_097.glb", TEX_DIR / "port_097_atlas.png", PREVIEW_DIR / "hd2_097.png")


def build_010():
    """Naples: Castel Nuovo — wide fortress w/ massive twin round towers framing pale-marble triumphal gate!"""
    objs, m = _add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("body", (2.88, 2.15, 2.15), (ox, oy + 0.12, bz + 1.08), m["ochre"], bevel_w=0.024))
    for tx in (ox - 1.32, ox + 1.32):
        objs.append(lb.add_cyl(f"tw_{tx:.1f}", 0.72, 0.68, 2.68, 22, (tx, oy - 0.72, bz + 1.34), m["ochre"]))
        for k in range(10):
            ang = k * (2 * math.pi / 10)
            objs.append(lb.add_box(f"cm_{tx:.1f}_{k}", (0.20, 0.14, 0.24), (tx + math.cos(ang) * 0.62, oy - 0.72 + math.sin(ang) * 0.62, bz + 2.76), m["stone"], rot=(0, 0, ang), bevel_w=0.012))
    # Pale-marble Renaissance triumphal arch squeezed heroically between the twin towers
    objs.append(lb.add_box("arc", (1.28, 0.36, 2.48), (ox, oy - 0.96, bz + 1.24), m["white_wall"], bevel_w=0.022))
    objs.append(lb.add_box("arc_corn", (1.42, 0.44, 0.16), (ox, oy - 0.96, bz + 2.52), m["stone"], bevel_w=0.016))
    objs.append(_fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 1.02), (ox, oy - 1.15, bz + 0.54), m["door"], bevel_w=0.0)))
    objs.append(_fit_quad_unit_uv(lb.add_box("aw_top", (0.34, 0.06, 0.46), (ox, oy - 1.15, bz + 1.88), m["glass"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_010.glb", TEX_DIR / "port_010_atlas.png", PREVIEW_DIR / "hd2_010.png")


def build_008():
    """Genoa: Palazzo San Giorgio — wide terracotta arcade palace w/ central clock cupola!"""
    objs, m = _add_village("med"); ox, oy = -1.05, -0.35; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.35, m["drystone"], 1.65)
    objs.append(lb.add_box("low", (3.38, 1.98, 1.05), (ox, oy, bz + 0.52), m["cream_wall"], bevel_w=0.022))
    objs.append(lb.add_box("up", (3.38, 1.98, 1.18), (ox, oy, bz + 1.64), m["brick_red"], bevel_w=0.022))
    for i in range(5):
        ax = ox - 1.22 + i * 0.61
        objs.append(_fit_quad_unit_uv(lb.add_box(f"ar_{i}", (0.34, 0.08, 0.72), (ax, oy - 1.00, bz + 0.38), m["door"] if i == 2 else m["glass"], bevel_w=0.0)))
        objs.append(_fit_quad_unit_uv(lb.add_box(f"uw_{i}", (0.28, 0.08, 0.54), (ax, oy - 1.00, bz + 1.64), m["glass"], bevel_w=0.0)))
        objs.append(lb.add_box(f"us_{i}", (0.36, 0.12, 0.06), (ax, oy - 1.01, bz + 1.35), m["stone"], bevel_w=0.01))
    import blender_bake_batch1_bespoke as b1
    objs.append(b1.add_hipped_roof("rf", 3.72, 2.28, 0.68, (ox, oy, bz + 2.23), m["lisbon_sienna"]))
    objs.append(lb.add_box("ct", (0.96, 0.96, 1.12), (ox, oy, bz + 2.98), m["cream_wall"], bevel_w=0.02))
    objs.append(_fit_quad_unit_uv(lb.add_box("clk", (0.56, 0.08, 0.56), (ox, oy - 0.49, bz + 3.06), m["clock"], bevel_w=0.0)))
    _seat_dome_finial(objs, "cd", ox, oy, bz + 3.54, 0.48, 0.88, m["dome_patina"], m["dome_bronze"], segs=22)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_008.glb", TEX_DIR / "port_008_atlas.png", PREVIEW_DIR / "hd2_008.png")


if __name__ == "__main__":
    for fn in (build_013, build_016, build_018, build_029, build_033, build_075, build_085, build_094, build_095, build_097, build_010, build_008):
        print(f"=== HD Batch 2: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 2 (12 Gold-Standard 45k+ tris iconic ports) baked!")
