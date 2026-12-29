"""Blender Python (bpy) builder for the complete Lisbon MOONTOWN Coastal Village 3D Diorama.
Uses REAL hand-painted MOONTOWN atlas textures (NO procedural math bricks!):
  - mt_limestone_real.png   (faceted ivory-ochre ashlar stone)
  - mt_terracotta_real.png  (faceted burnt-sienna barrel tiles)
  - mt_cobble_real.png      (hand-painted cobblestone plaza)
  - mt_drystone_real.png    (hand-painted dry-stone retaining wall)
  - mt_meadow_real.png      (hand-painted sunlit sage meadow)
  - mt_olive_real.png       (hand-painted dark olive foliage)
  - mt_ochre_real.png       (hand-painted warm ochre path/earth)

Builds a rich storybook cluster matching the MOONTOWN screenshots:
  - Belém Tower anchored at the harbor edge
  - 8 varied red-roofed half-timbered European village townhouses
  - Terraced cobblestone plaza & curved dry-stone retaining walls
  - 18 tall slender dark-olive cypress trees + olive bush clusters
  - Golden wheat & terracotta farmland patches on the upper slope

Usage:
  blender --background --python tools/blender_build_lisbon_village.py
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
TEX_DIR = ROOT / "web" / "assets" / "art" / "3d"
OUT_GLB = TEX_DIR / "glb" / "port_000_lisbon_village.glb"
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_tex_mat(name: str, filename: str, nrm_filename: str | None = None, roughness=0.95, tint=(1.0, 1.0, 1.0), nrm_str=1.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TEX_DIR / filename))
    tex.image.pack()
    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(tex.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if nrm_filename and (TEX_DIR / nrm_filename).exists():
        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = bpy.data.images.load(str(TEX_DIR / nrm_filename))
        n_tex.image.colorspace_settings.name = "Non-Color"
        n_tex.image.pack()
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = nrm_str
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_solid_mat(name: str, rgb, roughness=0.92, metallic=0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def box_uv(obj: bpy.types.Object, scale: float = 0.55) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv].uv = (c.x * scale, c.y * scale)
            elif ax >= ay:
                lp[uv].uv = (c.y * scale, c.z * scale)
            else:
                lp[uv].uv = (c.x * scale, c.z * scale)
    bm.to_mesh(obj.data)
    bm.free()


def add_box(name: str, size, loc, mat, rot=(0, 0, 0), uv_scale=0.55, bevel_w=0.024) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = min(bevel_w, min(size) * 0.16)
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    obj.data.materials.append(mat)
    box_uv(obj, uv_scale)
    return obj


def add_cyl(name: str, r1: float, r2: float, h: float, segs: int, loc, mat, rot=(0, 0, 0), uv_scale=0.65) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    box_uv(obj, uv_scale)
    return obj


def add_house(name: str, loc, rot_z: float, w: float, d: float, h: float, mat_wall, mat_roof, mat_trim, mat_dark) -> None:
    """European half-timbered red-roofed village house with pitched gable roof, chimney & dark windows."""
    parent = bpy.data.objects.new(name, None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    bpy.context.collection.objects.link(parent)

    def attach(o):
        o.parent = parent
        return o

    # Solid lower stone foundation extending deep below zero so zero floating on hills!
    attach(add_box(f"{name}_base", (w * 1.04, d * 1.04, 0.85), (0, 0, -0.32), mat_trim, uv_scale=0.5))
    # Main stucco wall body
    attach(add_box(f"{name}_body", (w, d, h), (0, 0, h * 0.5 + 0.08), mat_wall, uv_scale=0.5))
    # Subtle dark sepia timber cornice band
    attach(add_box(f"{name}_beam", (w + 0.06, d + 0.06, 0.07), (0, 0, h * 0.52), mat_trim, uv_scale=0.8))

    # Crisp pitched gable roof with REAL 3D barrel-tile ridges, ridge-cap spine & timber eaves!
    bm = bmesh.new()
    rh = max(0.46, d * 0.52)
    oh = 0.16
    hw, hd = w * 0.5 + oh, d * 0.5 + oh
    z0 = h + 0.06
    v0 = bm.verts.new((-hw, -hd, z0))
    v1 = bm.verts.new((hw, -hd, z0))
    v2 = bm.verts.new((hw, hd, z0))
    v3 = bm.verts.new((-hw, hd, z0))
    v4 = bm.verts.new((-hw, 0, z0 + rh))
    v5 = bm.verts.new((hw, 0, z0 + rh))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v0, v4, v3))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v3, v2, v1, v0))
    rm = bpy.data.meshes.new(f"{name}_roof_m")
    bm.to_mesh(rm)
    bm.free()
    roof = bpy.data.objects.new(f"{name}_roof", rm)
    bpy.context.collection.objects.link(roof)
    roof.data.materials.append(mat_roof)
    box_uv(roof, 0.72)
    attach(roof)

    # Thick sculpted ridge-cap spine beam along peak
    attach(add_box(f"{name}_ridge", (hw * 2.02, 0.12, 0.10), (0, 0, z0 + rh + 0.03), mat_roof, uv_scale=0.8, bevel_w=0.02))
    # Actual 3D overlapping barrel-tile ribs running down BOTH roof slopes!
    slope_len = math.hypot(hd, rh)
    slope_ang = math.atan2(rh, hd)
    n_ribs = max(6, int((hw * 2.0) / 0.22))
    for ri in range(n_ribs):
        rx = -hw + (ri + 0.5) * (hw * 2.0 / n_ribs)
        # Front slope (-Y)
        attach(add_box(
            f"{name}_trf_{ri}", (0.075, slope_len + 0.02, 0.065),
            (rx, -hd * 0.5, z0 + rh * 0.5 + 0.025),
            mat_roof, rot=(slope_ang, 0, 0), uv_scale=0.95, bevel_w=0.015,
        ))
        # Back slope (+Y)
        attach(add_box(
            f"{name}_trb_{ri}", (0.075, slope_len + 0.02, 0.065),
            (rx, hd * 0.5, z0 + rh * 0.5 + 0.025),
            mat_roof, rot=(-slope_ang, 0, 0), uv_scale=0.95, bevel_w=0.015,
        ))
    # Crisp dark-sepia gable bargeboards & corner timber posts (MOONTOWN fine ink framing!)
    for sx in (-hw + 0.02, hw - 0.02):
        attach(add_box(f"{name}_bgf_{sx:.2f}", (0.06, slope_len + 0.04, 0.08), (sx, -hd * 0.5, z0 + rh * 0.5), mat_trim, rot=(slope_ang, 0, 0), bevel_w=0.01))
        attach(add_box(f"{name}_bgb_{sx:.2f}", (0.06, slope_len + 0.04, 0.08), (sx, hd * 0.5, z0 + rh * 0.5), mat_trim, rot=(-slope_ang, 0, 0), bevel_w=0.01))
    for px in (-w * 0.49, w * 0.49):
        for py in (-d * 0.49, d * 0.49):
            attach(add_box(f"{name}_post_{px:.2f}_{py:.2f}", (0.07, 0.07, h + 0.02), (px, py, h * 0.5 + 0.08), mat_trim, bevel_w=0.008))

    # Small stone chimney
    attach(add_box(f"{name}_chim", (0.18, 0.18, 0.42), (w * 0.28, -d * 0.15, z0 + rh * 0.72), mat_trim, uv_scale=0.8))
    # Tiny dark recessed windows front & back
    for wx in (-w * 0.24, w * 0.24):
        attach(add_box(f"{name}_wf_{wx:.2f}", (0.16, 0.06, 0.22), (wx, -d * 0.50, h * 0.62), mat_dark))
        attach(add_box(f"{name}_wb_{wx:.2f}", (0.16, 0.06, 0.22), (wx, d * 0.50, h * 0.62), mat_dark))


def add_cypress(name: str, loc, height: float, mat_foliage, mat_bark) -> None:
    """High-res slender organic Mediterranean cypress with gentle foliage displacement."""
    x, y, z = loc
    add_cyl(f"{name}_trunk", 0.08, 0.06, 0.65, 12, (x, y, z + 0.15), mat_bark)
    for ti, (r1, r2, hh, zoff) in enumerate([
        (0.30, 0.21, height * 0.42, 0.40 + height * 0.21),
        (0.25, 0.13, height * 0.40, 0.40 + height * 0.50),
        (0.16, 0.02, height * 0.34, 0.40 + height * 0.79),
    ]):
        c = add_cyl(f"{name}_c{ti}", r1, r2, hh, 18, (x, y, z + zoff), mat_foliage, uv_scale=0.85)
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True)
        for v in bm.verts:
            ang = math.atan2(v.co.y, v.co.x)
            bump = 1.0 + 0.09 * math.sin(ang * 5.0 + v.co.z * 7.0 + x * 2.0)
            v.co.x *= bump
            v.co.y *= bump
        bm.to_mesh(c.data)
        bm.free()
        box_uv(c, 0.85)


def add_bush(name: str, loc, r: float, mat_foliage) -> None:
    x, y, z = loc
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, z + r * 0.45))
    b = bpy.context.active_object
    b.name = name
    b.scale = (1.18, 1.06, 0.74)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new()
    bm.from_mesh(b.data)
    for v in bm.verts:
        ripple = 1.0 + 0.10 * math.sin(v.co.x * 9.0 + x) * math.cos(v.co.y * 8.0 + y)
        v.co *= ripple
    bm.to_mesh(b.data)
    bm.free()
    b.data.materials.append(mat_foliage)
    box_uv(b, 0.9)


def add_bartizan(name: str, loc, mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.85) -> None:
    x, y, z = loc
    s = scale
    add_cyl(f"{name}_c1", 0.07 * s, 0.21 * s, 0.22 * s, 20, (x, y, z - 0.12 * s), mat_trim)
    add_cyl(f"{name}_b", 0.22 * s, 0.22 * s, 0.54 * s, 20, (x, y, z + 0.24 * s), mat_stone)
    add_cyl(f"{name}_rim", 0.25 * s, 0.26 * s, 0.07 * s, 20, (x, y, z + 0.50 * s), mat_trim)
    add_cyl(f"{name}_r", 0.30 * s, 0.02 * s, 0.42 * s, 20, (x, y, z + 0.72 * s), mat_roof, uv_scale=0.95)
    add_cyl(f"{name}_f", 0.03 * s, 0.01 * s, 0.14 * s, 10, (x, y, z + 0.98 * s), mat_gold)
    add_box(f"{name}_s", (0.05 * s, 0.04 * s, 0.16 * s), (x, y - 0.21 * s, z + 0.24 * s), mat_dark, bevel_w=0.005)


def build_lisbon_village() -> None:
    clear_scene()
    mat_stone = make_tex_mat("Limestone", "mt_limestone_real.png", "mt_limestone_nrm.png", roughness=0.95, nrm_str=1.05)
    mat_plaster = make_tex_mat("Plaster", "mt_limestone_real.png", "mt_limestone_nrm.png", roughness=0.96, tint=(1.04, 1.01, 0.94), nrm_str=0.85)
    mat_roof = make_tex_mat("Terracotta", "mt_terracotta_real.png", "mt_terracotta_nrm.png", roughness=0.92, nrm_str=1.25)
    mat_cobble = make_tex_mat("Cobble", "mt_cobble_real.png", "mt_cobble_nrm.png", roughness=0.96, nrm_str=1.10)
    mat_drystone = make_tex_mat("DryStone", "mt_drystone_real.png", "mt_drystone_nrm.png", roughness=0.96, nrm_str=1.35)
    mat_cypress = make_tex_mat("Cypress", "mt_olive_real.png", "mt_olive_nrm.png", roughness=0.96, tint=(0.76, 0.80, 0.64), nrm_str=0.90)
    mat_bush = make_tex_mat("Bush", "mt_olive_real.png", "mt_olive_nrm.png", roughness=0.96, tint=(0.94, 0.96, 0.78), nrm_str=0.90)
    mat_wheat = make_tex_mat("WheatField", "mt_ochre_real.png", roughness=0.96, tint=(1.06, 0.98, 0.68))
    mat_soil = make_tex_mat("SoilField", "mt_terracotta_real.png", roughness=0.96, tint=(0.92, 0.84, 0.72))
    mat_trim = make_solid_mat("DarkBeam", (0.34, 0.26, 0.19), roughness=0.92)
    mat_dark = make_solid_mat("WindowDark", (0.18, 0.14, 0.11), roughness=0.96)
    mat_gold = make_solid_mat("Brass", (0.76, 0.60, 0.28), roughness=0.55, metallic=0.4)

    # 1. Terraced cobblestone harbor plaza (extends deep down into hill!)
    add_box("plaza_base", (6.8, 5.2, 1.45), (0.0, 0.6, -0.58), mat_drystone, uv_scale=0.48)
    add_box("plaza_top", (6.6, 5.0, 0.12), (0.0, 0.6, 0.18), mat_cobble, uv_scale=0.42)
    # Dry-stone retaining wall wrapping front/sides of village terrace
    add_box("wall_front", (6.8, 0.26, 0.44), (0.0, -1.85, 0.36), mat_drystone, uv_scale=0.55)
    add_box("wall_left", (0.26, 4.9, 0.44), (-3.32, 0.6, 0.36), mat_drystone, uv_scale=0.55)
    add_box("wall_right", (0.26, 4.9, 0.44), (3.32, 0.6, 0.36), mat_drystone, uv_scale=0.55)

    # 2. Hero Belém Tower keep anchored at the front-left harbor side
    #    Authentic FLAT crenellated stone terrace roof (NO red pyramid house roof!)
    add_box("bt_lower", (1.88, 1.72, 0.84), (-0.85, -0.45, 0.58), mat_stone, uv_scale=0.52)
    add_box("bt_keep", (1.42, 1.36, 2.58), (-0.85, 0.68, 1.50), mat_stone, uv_scale=0.52)
    add_box("bt_mid_cornice", (1.52, 1.46, 0.12), (-0.85, 0.68, 2.18), mat_stone, uv_scale=0.60)
    # Corbelled upper parapet & FLAT recessed limestone terrace deck
    add_box("bt_gallery", (1.62, 1.56, 0.22), (-0.85, 0.68, 2.82), mat_stone, uv_scale=0.55)
    add_box("bt_terrace_floor", (1.34, 1.28, 0.10), (-0.85, 0.68, 2.94), mat_cobble, uv_scale=0.60)
    # Full ring of squared crenellated stone merlons around the flat upper roof!
    for i in range(5):
        mx = -1.48 + i * 0.315
        add_box(f"bt_mf_{i}", (0.17, 0.13, 0.22), (mx, -0.04, 3.04), mat_stone, uv_scale=0.8, bevel_w=0.015)
        add_box(f"bt_mb_{i}", (0.17, 0.13, 0.22), (mx, 1.40, 3.04), mat_stone, uv_scale=0.8, bevel_w=0.015)
    for i in range(4):
        my = 0.20 + i * 0.32
        add_box(f"bt_ml_{i}", (0.13, 0.17, 0.22), (-1.60, my, 3.04), mat_stone, uv_scale=0.8, bevel_w=0.015)
        add_box(f"bt_mr_{i}", (0.13, 0.17, 0.22), (-0.10, my, 3.04), mat_stone, uv_scale=0.8, bevel_w=0.015)
    # Lower bastion merlons
    for i in range(5):
        mx = -1.62 + i * 0.38
        add_box(f"bt_bmf_{i}", (0.19, 0.13, 0.20), (mx, -1.24, 1.08), mat_stone, uv_scale=0.8, bevel_w=0.015)
    # Small flat-terrace central flagstaff & pennant (NO pyramid roof!)
    add_cyl("bt_pole", 0.025, 0.018, 0.95, 8, (-0.85, 0.68, 3.44), mat_gold)
    add_box("bt_flag", (0.52, 0.03, 0.18), (-0.58, 0.68, 3.78), mat_trim, bevel_w=0.005)
    # Projecting Manueline loggia balcony on front keep facade
    add_box("bt_loggia", (0.96, 0.34, 0.12), (-0.85, -0.06, 1.56), mat_stone, uv_scale=0.7)
    add_box("bt_loggia_rail", (0.96, 0.08, 0.20), (-0.85, -0.20, 1.70), mat_stone, uv_scale=0.7)
    for lx in (-1.24, -0.85, -0.46):
        add_cyl(f"bt_lcol_{lx:.2f}", 0.035, 0.032, 0.44, 10, (lx, -0.18, 1.88), mat_stone)
    # 6 Stone bartizan watchtowers with small stone cupolas (matches real Lisbon Belém Tower!)
    add_bartizan("bt_t1", (-1.74, -1.24, 0.94), mat_stone, mat_trim, mat_stone, mat_gold, mat_dark, 0.72)
    add_bartizan("bt_t2", (0.04, -1.24, 0.94), mat_stone, mat_trim, mat_stone, mat_gold, mat_dark, 0.72)
    add_bartizan("bt_t3", (-1.58, -0.04, 2.74), mat_stone, mat_trim, mat_stone, mat_gold, mat_dark, 0.56)
    add_bartizan("bt_t4", (-0.12, -0.04, 2.74), mat_stone, mat_trim, mat_stone, mat_gold, mat_dark, 0.56)
    add_bartizan("bt_t5", (-1.58, 1.40, 2.74), mat_stone, mat_trim, mat_stone, mat_gold, mat_dark, 0.56)
    add_bartizan("bt_t6", (-0.12, 1.40, 2.74), mat_stone, mat_trim, mat_stone, mat_gold, mat_dark, 0.56)
    for wx in (-1.15, -0.55):
        add_box(f"bt_wf_{wx:.2f}", (0.18, 0.06, 0.34), (wx, -0.02, 2.42), mat_dark, bevel_w=0.006)
    add_box("bt_door", (0.28, 0.06, 0.44), (-0.85, -1.30, 0.52), mat_dark, bevel_w=0.006)

    # 3. 8 varied European half-timbered red-roofed village houses clustered organically!
    houses = [
        ("h1", (1.28, -0.72, 0.22), 0.14, 1.35, 1.05, 0.88),
        ("h2", (2.32, 0.22, 0.22), -0.32, 1.15, 0.92, 0.76),
        ("h3", (1.12, 0.95, 0.22), 0.06, 1.50, 1.08, 0.96),
        ("h4", (2.18, 1.65, 0.22), 0.28, 1.22, 0.96, 0.84),
        ("h5", (-2.28, 0.42, 0.22), 0.42, 1.18, 0.94, 0.82),
        ("h6", (-2.15, 1.68, 0.22), -0.18, 1.38, 1.02, 0.92),
        ("h7", (0.35, 2.22, 0.22), 0.12, 1.44, 1.06, 0.88),
        ("h8", (-0.98, 2.38, 0.22), -0.24, 1.16, 0.90, 0.78),
    ]
    for name, loc, rz, w, d, h in houses:
        add_house(name, loc, rz, w, d, h, mat_plaster, mat_roof, mat_trim, mat_dark)

    # 4. Keep village terrace flush to hillside (remove floating rectangular outer field slabs)

    # 5. Signature tall slender dark-olive Mediterranean cypress trees & olive bushes!
    cypresses = [
        (-2.9, -0.9, 2.45), (-2.6, -1.2, 1.95), (-2.95, 1.1, 2.75), (-1.55, 2.65, 2.25),
        (0.15, 0.18, 2.05), (0.38, 0.08, 1.65), (2.95, -0.65, 2.35), (3.08, 1.05, 2.65),
        (1.62, 2.68, 2.30), (2.82, 2.55, 1.95), (-0.42, 3.05, 2.45), (-3.15, 2.05, 2.10),
        (0.62, -1.48, 1.75), (-2.05, -1.48, 1.62),
    ]
    for i, (cx, cy, ch) in enumerate(cypresses):
        add_cypress(f"cyp_{i}", (cx, cy, 0.18), ch, mat_cypress, mat_trim)

    bushes = [
        (-2.45, -1.35, 0.42), (-1.85, -1.42, 0.34), (0.42, -1.42, 0.36), (2.05, -1.35, 0.40),
        (2.85, -1.22, 0.35), (-0.05, 1.82, 0.44), (1.88, 0.92, 0.36), (-2.85, 0.12, 0.38),
        (0.92, 1.82, 0.34), (-1.62, 2.12, 0.38),
    ]
    for i, (bx, by, br) in enumerate(bushes):
        add_bush(f"bush_{i}", (bx, by, 0.20), br, mat_bush)

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[OK] Exported {OUT_GLB} ({OUT_GLB.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_lisbon_village()
