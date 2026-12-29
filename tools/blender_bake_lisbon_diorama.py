"""Route A Proof-of-Concept: Cycles-Baked Painterly 3D Lisbon Coastal Diorama.

Key differences vs the old 'Might & Magic 6' shoebox:
  1. NO 90-degree rectangular retaining wall box.
     Organic sloping coastal hillside mound curving down to a stone quay & wooden pier.
  2. Multi-elevation clustered Mediterranean village (lower harbor bastion, mid terrace, upper hill).
  3. Varied gouache-tinted plaster walls & terracotta roofs (no single monotonous repeating tile).
  4. Real layered organic foliage (clustered olive canopies & soft tapered cypresses).
  5. Blender Cycles OptiX Global Illumination + soft Sky Bounce + Ambient Occlusion baked
     into ONE unified 2048x2048 lightmap atlas (`lisbon_baked_atlas.png`).
     Exported as a single ultra-fast 1-draw-call GLB (`port_000_lisbon_baked.glb`) that Three.js
     displays unlit (MeshBasicMaterial) so baked warm-sun vs cool-lavender-shadow GI stays 100% intact!

Usage:
  blender --background --python tools/blender_bake_lisbon_diorama.py
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
TEX_DIR = ROOT / "web" / "assets" / "art" / "3d"
OUT_GLB = TEX_DIR / "glb" / "port_000_lisbon_baked.glb"
OUT_ATLAS = TEX_DIR / "lisbon_baked_atlas.png"
OUT_PREVIEW = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos\blender_route_a_preview.png")
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
OUT_PREVIEW.parent.mkdir(parents=True, exist_ok=True)

rng = random.Random(1522)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_tex_mat(
    name: str,
    filename: str,
    tint=(1.0, 1.0, 1.0),
    roughness=1.0,
    nrm_filename: str | None = None,
    nrm_str=0.12,
    sat=1.0,
    val=1.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        # Matte gouache pigment on rough watercolor paper: ZERO plastic specular sheen!
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(TEX_DIR / filename))
    img.pack()
    tex.image = img

    src_out = tex.outputs["Color"]
    if sat != 1.0 or val != 1.0:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        hsv.inputs["Value"].default_value = val
        nt.links.new(src_out, hsv.inputs["Color"])
        src_out = hsv.outputs["Color"]

    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(src_out, mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(src_out, bsdf.inputs["Base Color"])

    if nrm_filename and (TEX_DIR / nrm_filename).exists() and nrm_str > 0.0:
        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_img = bpy.data.images.load(str(TEX_DIR / nrm_filename))
        n_img.colorspace_settings.name = "Non-Color"
        n_img.pack()
        n_tex.image = n_img
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = nrm_str
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_solid_mat(name: str, rgb, roughness=0.90, metallic=0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    return mat


def box_uv(obj: bpy.types.Object, scale: float = 0.55) -> None:
    me = obj.data
    while len(me.uv_layers) > 0:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    uv = bm.loops.layers.uv.active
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
    bm.to_mesh(me)
    bm.free()


def hill_height(x: float, y: float) -> float:
    """Organic sloping Portuguese coastal hillside:
    - Low flat harbor edge along front (-Y) around y <= -2.1
    - Gently rises toward the back-right (+Y, +X)
    - Smoothly tapers downward past radius ~4.4 so edges tuck cleanly under terrain
    """
    # Gentle rise toward back-right village slope
    slope = max(0.0, (y + 1.8) * 0.24) + max(0.0, (x + 0.4) * 0.08)
    # Soft ridge bump for upper cluster
    ridge = 0.68 * math.exp(-((x - 1.0) ** 2 / 7.5 + (y - 2.0) ** 2 / 6.0))
    # Harbor terrace flattening around Belém Tower (-1.0, -0.5)
    t_dist = math.hypot((x + 1.05) * 0.72, (y + 0.65) * 0.85)
    terrace_w = max(0.0, min(1.0, 1.0 - t_dist / 1.85))
    base_h = 0.22 + slope + ridge
    h = base_h * (1.0 - terrace_w * 0.78) + 0.36 * (terrace_w * 0.78)
    # Organic ripples
    h += 0.08 * math.sin(x * 0.9 + 0.4) * math.cos(y * 0.8 - 0.3)
    # Organic rounded apron drop-off (NO square green sticker edge!)
    ang = math.atan2(y - 0.65, x)
    wobble = 1.0 + 0.08 * math.sin(ang * 5.0 + 0.6) + 0.05 * math.cos(ang * 3.0 - 0.4)
    rx = x / (3.95 * wobble)
    ry = (y - 0.72) / (3.40 * wobble)
    r = math.hypot(rx, ry)
    if r > 0.58:
        t = min(1.0, (r - 0.58) / 0.28)
        s = t * t * (3.0 - 2.0 * t)
        h = h * (1.0 - s) + (-1.05) * s
    # Extra soft slope into ocean along front harbor (-Y)
    if y < -1.25:
        ft = min(1.0, (-1.25 - y) / 1.15)
        fs = ft * ft * (3.0 - 2.0 * ft)
        h = h * (1.0 - fs) + (-0.95) * fs
    return h


def add_hillside_terrain(mat_meadow, mat_cobble) -> list[bpy.types.Object]:
    objs = []
    bm = bmesh.new()
    nx, ny = 48, 44
    x0, x1 = -5.2, 5.2
    y0, y1 = -3.4, 4.9
    verts = []
    for j in range(ny + 1):
        row = []
        v = j / ny
        y = y0 + (y1 - y0) * v
        for i in range(nx + 1):
            u = i / nx
            x = x0 + (x1 - x0) * u
            z = hill_height(x, y)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    uv = bm.loops.layers.uv.verify()
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x * 0.36, lp.vert.co.y * 0.36)
    mesh = bpy.data.meshes.new("hill_m")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.uv_layers) > 0:
        mesh.uv_layers[0].name = "UVMap"
    obj = bpy.data.objects.new("hillside_terrain", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_meadow)
    objs.append(obj)

    # Winding cobblestone path from pier (-0.8, -1.6) up past Belém Tower into village plaza
    path_pts = [
        (-0.85, -1.75), (-0.45, -1.15), (0.15, -0.55), (0.55, 0.25),
        (0.72, 1.05), (0.35, 1.75), (-0.35, 2.15),
    ]
    for i in range(len(path_pts) - 1):
        p0 = Vector(path_pts[i])
        p1 = Vector(path_pts[i + 1])
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        ang = math.atan2(seg.y, seg.x)
        z = hill_height(mid.x, mid.y) + 0.04
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(mid.x, mid.y, z), rotation=(0, 0, ang))
        po = bpy.context.active_object
        po.name = f"path_seg_{i}"
        po.scale = (seg.length + 0.32, 0.72, 0.14)
        bpy.ops.object.transform_apply(scale=True)
        po.data.materials.append(mat_cobble)
        box_uv(po, 0.65)
        objs.append(po)
    return objs


def add_box(name: str, size, loc, mat, rot=(0, 0, 0), uv_scale=0.55, bevel_w=0.020) -> bpy.types.Object:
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
    for p in obj.data.polygons:
        p.use_smooth = segs >= 10
    box_uv(obj, uv_scale)
    return obj


def add_pier_and_quay(mat_stone, mat_drystone, mat_wood, mat_trim, mat_lantern) -> list[bpy.types.Object]:
    objs = []
    # Organic curved low stone seawall hugging the front harbor cove
    wall_pts = [
        (-2.95, -1.55), (-2.15, -1.78), (-1.25, -1.92), (-0.30, -1.85),
        (0.65, -1.72), (1.65, -1.52), (2.60, -1.20),
    ]
    for i in range(len(wall_pts) - 1):
        p0, p1 = Vector(wall_pts[i]), Vector(wall_pts[i + 1])
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        ang = math.atan2(seg.y, seg.x)
        z = hill_height(mid.x, mid.y) - 0.12
        w = add_box(f"quay_{i}", (seg.length + 0.18, 0.36, 0.92), (mid.x, mid.y, z), mat_drystone, rot=(0, 0, ang), uv_scale=0.58)
        objs.append(w)
        # Limestone coping cap along seawall top
        cap = add_box(f"quay_cap_{i}", (seg.length + 0.22, 0.44, 0.10), (mid.x, mid.y, z + 0.48), mat_stone, rot=(0, 0, ang), uv_scale=0.62, bevel_w=0.018)
        objs.append(cap)

    # Projecting timber harbor pier reaching out toward the ship!
    deck = add_box("pier_deck", (1.28, 1.85, 0.14), (-0.82, -2.62, 0.18), mat_wood, uv_scale=0.65, bevel_w=0.015)
    objs.append(deck)
    for px in (-1.34, -0.30):
        for py in (-2.05, -2.62, -3.28):
            objs.append(add_cyl(f"pier_piling_{px:.1f}_{py:.1f}", 0.085, 0.078, 1.15, 10, (px, py, -0.22), mat_trim))
            objs.append(add_cyl(f"pier_bollard_{px:.1f}_{py:.1f}", 0.095, 0.082, 0.22, 10, (px, py, 0.36), mat_trim))
    # Warm harbor lantern post at pier end
    objs.append(add_cyl("pier_lamp_post", 0.04, 0.032, 1.05, 8, (-1.32, -3.38, 0.78), mat_trim))
    objs.append(add_box("pier_lamp_glow", (0.16, 0.16, 0.22), (-1.32, -3.38, 1.32), mat_lantern, bevel_w=0.02))
    # Cargo crates & barrel on pier
    objs.append(add_box("pier_crate", (0.28, 0.26, 0.24), (-0.42, -2.95, 0.37), mat_wood, rot=(0, 0, 0.25), bevel_w=0.01))
    objs.append(add_cyl("pier_barrel", 0.11, 0.10, 0.28, 10, (-0.45, -2.62, 0.39), mat_trim))
    return objs


def add_belem_tower(loc, mat_stone, mat_cobble, mat_trim, mat_dark, mat_gold, mat_banner) -> list[bpy.types.Object]:
    objs = []
    ox, oy, oz = loc
    # Hero monument scale: taller, bolder Belém Tower clearly crowning the Lisbon skyline!
    S = 1.24
    H = 1.36
    objs.append(add_box("bt_skirt", (2.08 * S, 1.92 * S, 0.96), (ox, oy - 0.15 * S, oz + 0.06), mat_stone, uv_scale=0.50, bevel_w=0.032))
    objs.append(add_box("bt_lower", (1.86 * S, 1.72 * S, 0.66 * 1.15), (ox, oy - 0.10 * S, oz + 0.80), mat_stone, uv_scale=0.52, bevel_w=0.026))
    objs.append(add_box("bt_keep", (1.38 * S, 1.32 * S, 2.48 * H), (ox, oy + 0.56 * S, oz + 0.42 + 1.24 * H), mat_stone, uv_scale=0.50, bevel_w=0.026))
    objs.append(add_box("bt_mid_cornice", (1.52 * S, 1.44 * S, 0.14), (ox, oy + 0.56 * S, oz + 2.38 * H), mat_stone, uv_scale=0.58, bevel_w=0.018))
    objs.append(add_box("bt_gallery", (1.64 * S, 1.56 * S, 0.24), (ox, oy + 0.56 * S, oz + 2.94 * H), mat_stone, uv_scale=0.52, bevel_w=0.020))
    # Authentic FLAT recessed cobblestone roof terrace (NO red pyramid!)
    top_z = oz + 3.06 * H
    objs.append(add_box("bt_terrace", (1.34 * S, 1.26 * S, 0.09), (ox, oy + 0.56 * S, top_z), mat_cobble, uv_scale=0.62, bevel_w=0.01))
    # Merlons
    for i in range(5):
        mx = ox + (-0.64 + i * 0.32) * S
        objs.append(add_box(f"bt_mf_{i}", (0.18 * S, 0.13 * S, 0.26), (mx, oy - 0.14 * S, top_z + 0.12), mat_stone, bevel_w=0.015))
        objs.append(add_box(f"bt_mb_{i}", (0.18 * S, 0.13 * S, 0.26), (mx, oy + 1.26 * S, top_z + 0.12), mat_stone, bevel_w=0.015))
    for i in range(4):
        my = oy + (0.10 + i * 0.31) * S
        objs.append(add_box(f"bt_ml_{i}", (0.13 * S, 0.18 * S, 0.26), (ox - 0.75 * S, my, top_z + 0.12), mat_stone, bevel_w=0.015))
        objs.append(add_box(f"bt_mr_{i}", (0.13 * S, 0.18 * S, 0.26), (ox + 0.75 * S, my, top_z + 0.12), mat_stone, bevel_w=0.015))
    for i in range(5):
        mx = ox + (-0.76 + i * 0.38) * S
        objs.append(add_box(f"bt_bmf_{i}", (0.19 * S, 0.12 * S, 0.22), (mx, oy - 0.90 * S, oz + 1.28), mat_stone, bevel_w=0.015))
    # Manueline loggia balcony
    objs.append(add_box("bt_loggia", (0.98 * S, 0.36 * S, 0.13), (ox, oy - 0.16 * S, oz + 1.68 * 1.18), mat_stone, bevel_w=0.016))
    objs.append(add_box("bt_loggia_rail", (0.98 * S, 0.09 * S, 0.22), (ox, oy - 0.30 * S, oz + 1.84 * 1.18), mat_stone, bevel_w=0.012))
    for lx in (ox - 0.38 * S, ox, ox + 0.38 * S):
        objs.append(add_cyl(f"bt_lcol_{lx:.2f}", 0.038 * S, 0.034 * S, 0.50, 10, (lx, oy - 0.28 * S, oz + 2.04 * 1.18), mat_stone))
    # 6 Stone bartizan watchtowers with rounded stone cupolas
    def bart(name, bx, by, bz, s):
        objs.append(add_cyl(f"{name}_corb", 0.07 * s, 0.21 * s, 0.22 * s, 16, (bx, by, bz - 0.12 * s), mat_trim))
        objs.append(add_cyl(f"{name}_body", 0.21 * s, 0.21 * s, 0.52 * s, 16, (bx, by, bz + 0.22 * s), mat_stone))
        objs.append(add_cyl(f"{name}_rim", 0.25 * s, 0.25 * s, 0.07 * s, 16, (bx, by, bz + 0.48 * s), mat_stone))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.23 * s, location=(bx, by, bz + 0.52 * s))
        cup = bpy.context.active_object
        cup.name = f"{name}_cupola"
        cup.scale = (1.0, 1.0, 1.18)
        bpy.ops.object.transform_apply(scale=True)
        for p in cup.data.polygons:
            p.use_smooth = True
        cup.data.materials.append(mat_stone)
        box_uv(cup, 0.72)
        objs.append(cup)
        objs.append(add_cyl(f"{name}_fin", 0.026 * s, 0.009 * s, 0.18 * s, 8, (bx, by, bz + 0.84 * s), mat_gold))

    bart("bt_t1", ox - 0.90 * S, oy - 0.90 * S, oz + 1.08, 0.84)
    bart("bt_t2", ox + 0.90 * S, oy - 0.90 * S, oz + 1.08, 0.84)
    bart("bt_t3", ox - 0.74 * S, oy - 0.14 * S, oz + 2.82 * H, 0.68)
    bart("bt_t4", ox + 0.74 * S, oy - 0.14 * S, oz + 2.82 * H, 0.68)
    bart("bt_t5", ox - 0.74 * S, oy + 1.26 * S, oz + 2.82 * H, 0.68)
    bart("bt_t6", ox + 0.74 * S, oy + 1.26 * S, oz + 2.82 * H, 0.68)
    # Recessed dark windows & arched door
    for wx in (ox - 0.29 * S, ox + 0.29 * S):
        objs.append(add_box(f"bt_win_{wx:.2f}", (0.20, 0.07, 0.42), (wx, oy - 0.10 * S, oz + 2.58 * H), mat_dark, bevel_w=0.006))
    objs.append(add_box("bt_door", (0.34, 0.09, 0.56), (ox, oy - 0.96 * S, oz + 0.66), mat_dark, bevel_w=0.006))
    # Flagpole & warm terracotta Portuguese pennant on flat roof
    objs.append(add_cyl("bt_pole", 0.032, 0.022, 1.25, 8, (ox, oy + 0.56 * S, top_z + 0.64), mat_gold))
    objs.append(add_box("bt_banner", (0.72, 0.032, 0.26), (ox + 0.36, oy + 0.56 * S, top_z + 1.08), mat_banner, bevel_w=0.005))
    return objs


def add_house(name: str, loc, rot_z: float, w: float, d: float, h: float, mat_wall, mat_roof, mat_trim, mat_dark) -> list[bpy.types.Object]:
    """Storybook European half-timbered house with soft painterly pitched gable roof & deep stone foundation."""
    objs = []
    ox, oy, oz = loc
    rot_m = Matrix.Rotation(rot_z, 4, "Z")

    def place(obj, lx, ly, lz, lrot=(0, 0, 0)):
        wp = Vector((ox, oy, oz)) + (rot_m @ Vector((lx, ly, lz)))
        obj.location = wp
        obj.rotation_euler = (lrot[0], lrot[1], lrot[2] + rot_z)
        objs.append(obj)
        return obj

    # Deep stone foundation tucked seamlessly into hillside slope (warmer stone tint)
    place(add_box(f"{name}_base", (w * 1.04, d * 1.04, 1.15), (0, 0, 0), mat_wall, uv_scale=0.52, bevel_w=0.015), 0, 0, -0.44)
    # Main stucco wall body
    place(add_box(f"{name}_body", (w, d, h), (0, 0, 0), mat_wall, uv_scale=0.45, bevel_w=0.022), 0, 0, h * 0.5 + 0.08)
    # Horizontal timber belt beam
    place(add_box(f"{name}_belt", (w + 0.06, d + 0.06, 0.06), (0, 0, 0), mat_trim, bevel_w=0.008), 0, 0, h * 0.54)
    # Corner timber posts
    for px in (-w * 0.49, w * 0.49):
        for py in (-d * 0.49, d * 0.49):
            place(add_box(f"{name}_p_{px:.1f}_{py:.1f}", (0.07, 0.07, h + 0.04), (0, 0, 0), mat_trim, bevel_w=0.008), px, py, h * 0.5 + 0.08)

    # Real 3D pitched gable roof WITH physical corrugated barrel-tile ribs & stepped courses!
    # Matte Morandi gouache pigment + REAL Cycles self-shadowing/AO in every tile trough (zero plastic!)
    bm = bmesh.new()
    rh = max(0.48, d * 0.54)
    oh = 0.17
    hw, hd = w * 0.5 + oh, d * 0.5 + oh
    v0 = bm.verts.new((-hw, -hd, 0.0))
    v1 = bm.verts.new((hw, -hd, 0.0))
    v2 = bm.verts.new((hw, hd, 0.0))
    v3 = bm.verts.new((-hw, hd, 0.0))
    v4 = bm.verts.new((-hw, 0.0, rh))
    v5 = bm.verts.new((hw, 0.0, rh))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v0, v4, v3))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v3, v2, v1, v0))

    # Build true 3D curved barrel-tile ridges running down BOTH slopes (2 stepped overlapping courses!)
    slope_len = math.hypot(hd, rh)
    slope_ang = math.atan2(rh, hd)
    n_cols = max(8, int((hw * 2.0) / 0.16))
    n_courses = 4
    rib_w = (hw * 2.0) / n_cols
    rib_r = rib_w * 0.34
    for side in (-1.0, 1.0):
        # Outward unit normal for this roof slope
        ny = side * rh / slope_len
        nz = hd / slope_len
        for ci in range(n_cols):
            cx = -hw + (ci + 0.5) * rib_w
            for row in range(n_courses):
                t0 = row / n_courses
                t1 = (row + 1) / n_courses
                # Slight step overlap: bottom edge of upper tile lifts slightly above lower tile!
                y_top = side * hd * t0
                z_top = rh * (1.0 - t0)
                y_bot = side * hd * t1
                z_bot = rh * (1.0 - t1)
                lip_top = 0.012
                lip_bot = 0.042
                # Cross-section arch (3 verts across rib width: left trough, raised crest, right trough)
                x_l = cx - rib_w * 0.44
                x_r = cx + rib_w * 0.44
                # Subtle organic variation per tile so roof feels hand-laid
                h_var = 1.0 + 0.12 * math.sin(ci * 2.3 + row * 1.7 + ox * 3.1)
                rt_l = bm.verts.new((x_l, y_top + ny * 0.008, z_top + nz * 0.008))
                rt_m = bm.verts.new((cx, y_top + ny * (rib_r * 0.65 * h_var + lip_top), z_top + nz * (rib_r * 0.65 * h_var + lip_top)))
                rt_r = bm.verts.new((x_r, y_top + ny * 0.008, z_top + nz * 0.008))
                rb_l = bm.verts.new((x_l, y_bot + ny * 0.016, z_bot + nz * 0.016))
                rb_m = bm.verts.new((cx, y_bot + ny * (rib_r * 0.85 * h_var + lip_bot), z_bot + nz * (rib_r * 0.85 * h_var + lip_bot)))
                rb_r = bm.verts.new((x_r, y_bot + ny * 0.016, z_bot + nz * 0.016))
                # Drop bottom cap to create crisp horizontal shadow lip!
                rd_l = bm.verts.new((x_l, y_bot, z_bot))
                rd_m = bm.verts.new((cx, y_bot, z_bot))
                rd_r = bm.verts.new((x_r, y_bot, z_bot))
                if side < 0:
                    f1 = bm.faces.new((rt_l, rb_l, rb_m, rt_m))
                    f2 = bm.faces.new((rt_m, rb_m, rb_r, rt_r))
                    f3 = bm.faces.new((rb_l, rd_l, rd_m, rb_m))
                    f4 = bm.faces.new((rb_m, rd_m, rd_r, rb_r))
                else:
                    f1 = bm.faces.new((rt_m, rb_m, rb_l, rt_l))
                    f2 = bm.faces.new((rt_r, rb_r, rb_m, rt_m))
                    f3 = bm.faces.new((rb_m, rd_m, rd_l, rb_l))
                    f4 = bm.faces.new((rb_r, rd_r, rd_m, rb_m))
                f1.smooth = True
                f2.smooth = True
                f3.smooth = False
                f4.smooth = False

    rm = bpy.data.meshes.new(f"{name}_roof_m")
    bm.to_mesh(rm)
    bm.free()
    roof = bpy.data.objects.new(f"{name}_roof", rm)
    bpy.context.collection.objects.link(roof)
    roof.data.materials.append(mat_roof)
    box_uv(roof, 0.52)
    place(roof, 0, 0, h + 0.06)

    # Individual rounded ridge-cap tiles running along the roof peak!
    n_ridge = max(6, int((hw * 2.0) / 0.22))
    r_step = (hw * 2.02) / n_ridge
    for ri in range(n_ridge):
        rx = -hw * 1.01 + (ri + 0.5) * r_step
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.068, depth=r_step * 1.08, location=(0, 0, 0), rotation=(0, math.pi * 0.5, 0))
        rc = bpy.context.active_object
        rc.name = f"{name}_rcap_{ri}"
        rc.scale = (1.0, 1.0, 0.85)
        bpy.ops.object.transform_apply(scale=True)
        for p in rc.data.polygons:
            p.use_smooth = True
        rc.data.materials.append(mat_roof)
        box_uv(rc, 0.85)
        place(rc, rx, 0, h + 0.08 + rh + 0.015, (0, math.pi * 0.5, 0))

    # Warm gable bargeboards
    for sx in (-hw + 0.02, hw - 0.02):
        place(add_box(f"{name}_bf_{sx:.1f}", (0.06, slope_len + 0.04, 0.08), (0, 0, 0), mat_trim, bevel_w=0.01), sx, -hd * 0.5, h + 0.06 + rh * 0.5, (slope_ang, 0, 0))
        place(add_box(f"{name}_bb_{sx:.1f}", (0.06, slope_len + 0.04, 0.08), (0, 0, 0), mat_trim, bevel_w=0.01), sx, hd * 0.5, h + 0.06 + rh * 0.5, (-slope_ang, 0, 0))
    # Subtle stone chimney
    place(add_box(f"{name}_chim", (0.19, 0.19, 0.44), (0, 0, 0), mat_wall, bevel_w=0.012), w * 0.26, -d * 0.14, h + 0.08 + rh * 0.72)
    # Recessed dark windows front & back
    for wx in (-w * 0.24, w * 0.24):
        place(add_box(f"{name}_wf_{wx:.1f}", (0.16, 0.06, 0.24), (0, 0, 0), mat_dark, bevel_w=0.004), wx, -d * 0.50, h * 0.64)
        place(add_box(f"{name}_wb_{wx:.1f}", (0.16, 0.06, 0.24), (0, 0, 0), mat_dark, bevel_w=0.004), wx, d * 0.50, h * 0.64)
    return objs


def add_olive_tree(name: str, loc, scale: float, mat_foliage, mat_bark) -> list[bpy.types.Object]:
    """Storybook multi-cluster painterly Mediterranean olive tree (NO bare sphere!)."""
    objs = []
    ox, oy, oz = loc
    objs.append(add_cyl(f"{name}_trunk", 0.09 * scale, 0.055 * scale, 0.68 * scale, 10, (ox, oy, oz + 0.26 * scale), mat_bark))
    clusters = [
        (0.0, 0.0, 0.76, 0.42),
        (-0.28, -0.10, 0.64, 0.30),
        (0.26, 0.12, 0.68, 0.31),
        (0.06, -0.24, 0.62, 0.27),
        (-0.14, 0.22, 0.72, 0.26),
    ]
    # Soft painterly foliage cluster displacement (RELATIVE to cluster center — no spikes!)
    for i, (cx, cy, cz, r) in enumerate(clusters):
        center = Vector((ox + cx * scale, oy + cy * scale, oz + cz * scale))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r * scale, location=center)
        b = bpy.context.active_object
        b.name = f"{name}_c{i}"
        b.scale = (1.16, 1.08, 0.74)
        bpy.ops.object.transform_apply(scale=True)
        bm = bmesh.new()
        bm.from_mesh(b.data)
        for v in bm.verts:
            d = v.co - center
            d *= 1.0 + 0.12 * math.sin(d.x * 13.0 + ox) * math.cos(d.y * 12.0 + oy)
            v.co = center + d
        bm.to_mesh(b.data)
        bm.free()
        for p in b.data.polygons:
            p.use_smooth = True
        b.data.materials.append(mat_foliage)
        box_uv(b, 0.95)
        objs.append(b)
    return objs


def add_cypress(name: str, loc, height: float, mat_foliage, mat_bark) -> list[bpy.types.Object]:
    """Soft painterly multi-lobe slender Mediterranean cypress (NO harsh single cone!)."""
    objs = []
    ox, oy, oz = loc
    objs.append(add_cyl(f"{name}_trunk", 0.07, 0.05, 0.55, 8, (ox, oy, oz + 0.15), mat_bark))
    lobes = [
        (0.0, 0.0, 0.32, 0.28, 0.28, 0.42),
        (0.03, -0.02, 0.56, 0.24, 0.24, 0.44),
        (-0.02, 0.02, 0.78, 0.17, 0.17, 0.38),
        (0.0, 0.0, 0.94, 0.09, 0.09, 0.24),
    ]
    for i, (dx, dy, fz, rx, ry, rz) in enumerate(lobes):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(ox + dx, oy + dy, oz + 0.28 + height * fz))
        s = bpy.context.active_object
        s.name = f"{name}_l{i}"
        s.scale = (rx, ry, height * rz)
        bpy.ops.object.transform_apply(scale=True)
        bm = bmesh.new()
        bm.from_mesh(s.data)
        for v in bm.verts:
            ang = math.atan2(v.co.y - oy, v.co.x - ox)
            bump = 1.0 + 0.14 * math.sin(ang * 5.0 + v.co.z * 8.0 + ox)
            v.co.x = ox + (v.co.x - ox) * bump
            v.co.y = oy + (v.co.y - oy) * bump
        bm.to_mesh(s.data)
        bm.free()
        for p in s.data.polygons:
            p.use_smooth = True
        s.data.materials.append(mat_foliage)
        box_uv(s, 0.95)
        objs.append(s)
    return objs


def setup_cycles_lighting() -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.refresh_devices()
    used_gpu = False
    for dev_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev_type
            for d in prefs.devices:
                d.use = (d.type == dev_type)
            if any(d.use for d in prefs.devices):
                scene.cycles.device = "GPU"
                used_gpu = True
                break
        except Exception:
            pass
    if not used_gpu:
        scene.cycles.device = "CPU"
    print(f"[Cycles] device={scene.cycles.device}, type={prefs.compute_device_type}")

    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        scene.cycles.use_denoising = False

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.08

    # Soft cerulean-lavender MOONTOWN sky hemisphere bounce (cool luminous shadows!)
    world = bpy.data.worlds.new("MoontownSky")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree
    wn.nodes.clear()
    bg = wn.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.58, 0.68, 0.80, 1.0)
    bg.inputs["Strength"].default_value = 0.88
    wout = wn.nodes.new("ShaderNodeOutputWorld")
    wn.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    # Warm golden-cream key sunlight from front-left-high (soft painted shadows!)
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 3.15
    sun_data.color = (1.0, 0.91, 0.76)
    sun_data.angle = math.radians(5.5)
    sun = bpy.data.objects.new("SunKey", sun_data)
    sun.rotation_euler = (math.radians(50), math.radians(-10), math.radians(-38))
    bpy.context.collection.objects.link(sun)

    # Gentle warm horizon fill from harbor side
    fill_data = bpy.data.lights.new("HarborBounce", type="SUN")
    fill_data.energy = 0.42
    fill_data.color = (0.78, 0.88, 0.95)
    fill_data.angle = math.radians(35)
    fill = bpy.data.objects.new("HarborBounce", fill_data)
    fill.rotation_euler = (math.radians(72), math.radians(0), math.radians(145))
    bpy.context.collection.objects.link(fill)


def bake_and_export(all_objs: list[bpy.types.Object]) -> None:
    scene = bpy.context.scene

    # Join all diorama geometry into ONE single clean mesh for unified BakeUV atlas!
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_objs:
        if o.type == "MESH":
            o.select_set(True)
    bpy.context.view_layer.objects.active = all_objs[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = "LisbonDioramaBaked"

    # Keep original UVMap for tiling textures during bake, add second UV layer `BakeUV`
    me = joined.data
    if len(me.uv_layers) == 0:
        me.uv_layers.new(name="UVMap")
    orig_uv = me.uv_layers[0]
    bake_uv = me.uv_layers.new(name="BakeUV")
    me.uv_layers.active = bake_uv
    bake_uv.active_render = False

    # Smart UV Project packed tightly (tiny margin so walls/roofs get rich crisp pixels!)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(78), island_margin=0.0012, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Explicitly bind every existing Image Texture node to the original tiling UVMap
    # so Cycles preview AND bake BOTH sample original tiling UVs cleanly while writing to BakeUV!
    orig_uv_name = me.uv_layers[0].name
    for slot in joined.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        uv_orig_node = nt.nodes.new("ShaderNodeUVMap")
        uv_orig_node.uv_map = orig_uv_name
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and not n.inputs["Vector"].is_linked:
                nt.links.new(uv_orig_node.outputs["UV"], n.inputs["Vector"])

    # Render direct Cycles preview BEFORE baking!
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 38
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    cam.location = (-6.2, -9.8, 5.6)
    direction = Vector((0.0, 0.35, 0.85)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 760
    scene.render.filepath = str(OUT_PREVIEW)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Rendered Cycles preview -> {OUT_PREVIEW}")

    # Create target 2048x2048 bake images
    res = 2048
    img_diff = bpy.data.images.new("BakeDiff", width=res, height=res, alpha=False, float_buffer=False)
    img_diff.colorspace_settings.name = "sRGB"

    img_ao = bpy.data.images.new("BakeAO", width=res, height=res, alpha=False, float_buffer=False)
    img_ao.colorspace_settings.name = "Non-Color"

    # Insert an active Image Texture node into EVERY material pointing to img_diff
    temp_nodes = []
    for slot in joined.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        uv_node = nt.nodes.new("ShaderNodeUVMap")
        uv_node.uv_map = "BakeUV"
        t_node = nt.nodes.new("ShaderNodeTexImage")
        t_node.image = img_diff
        nt.links.new(uv_node.outputs["UV"], t_node.inputs["Vector"])
        for n in nt.nodes:
            n.select = False
        t_node.select = True
        nt.nodes.active = t_node
        temp_nodes.append((nt, t_node, uv_node))

    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 6
    scene.render.bake.use_clear = True

    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined

    print("[Bake] Baking DIFFUSE (Direct + Indirect + Color) 2048x2048 ...")
    bpy.ops.object.bake(type="DIFFUSE")

    # Switch target to AO and bake soft ambient occlusion crevices
    for nt, t_node, _ in temp_nodes:
        t_node.image = img_ao
        nt.nodes.active = t_node
    scene.cycles.samples = 24
    print("[Bake] Baking AO 2048x2048 ...")
    bpy.ops.object.bake(type="AO")

    # Composite Diffuse * soft lavender-sepia AO + gentle painterly lift via numpy
    import numpy as np
    diff = np.array(img_diff.pixels[:], dtype=np.float32).reshape((res, res, 4))
    ao = np.array(img_ao.pixels[:], dtype=np.float32).reshape((res, res, 4))[:, :, 0:1]

    # Cool sepia-lavender AO tint in crevices (never muddy black!)
    ao_tint = np.array([0.78, 0.74, 0.80], dtype=np.float32).reshape((1, 1, 3))
    ao_mix = ao_tint + (1.0 - ao_tint) * np.clip(ao ** 0.88, 0.0, 1.0)
    out_rgb = np.clip(diff[:, :, :3] * ao_mix, 0.0, 1.0)

    # Subtle matte watercolor cotton-paper tooth + gentle gouache softening (kills plastic look!)
    np_rng = np.random.default_rng(1522)
    grain = np_rng.normal(0.0, 0.016, size=(res, res, 1)).astype(np.float32)
    # Softly pull extreme bright highlights & deep darks slightly toward paper mid-tone
    out_rgb = np.clip(out_rgb * 0.96 + 0.032 + grain, 0.0, 1.0)

    final_img = bpy.data.images.new("LisbonBakedFinal", width=res, height=res, alpha=False)
    rgba = np.ones((res, res, 4), dtype=np.float32)
    rgba[:, :, :3] = out_rgb
    final_img.pixels.foreach_set(rgba.ravel())
    final_img.filepath_raw = str(OUT_ATLAS)
    final_img.file_format = "PNG"
    final_img.save()
    print(f"[OK] Saved baked atlas -> {OUT_ATLAS}")

    # Replace mesh UV with BakeUV safely (avoid stale RNA pointer after join)
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers[0].name = "UVMap"
    me.uv_layers[0].active = True
    me.uv_layers[0].active_render = True

    baked_mat = bpy.data.materials.new("LisbonBakedMat")
    baked_mat.use_nodes = True
    nt = baked_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    loaded = bpy.data.images.load(str(OUT_ATLAS))
    loaded.colorspace_settings.name = "sRGB"
    loaded.pack()
    tex.image = loaded
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    joined.data.materials.clear()
    joined.data.materials.append(baked_mat)

    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[OK] Exported {OUT_GLB} ({OUT_GLB.stat().st_size / 1024:.1f} KB)")


def build_lisbon_diorama() -> None:
    clear_scene()
    setup_cycles_lighting()

    mat_meadow = make_tex_mat("Meadow", "mt_meadow_real.png", tint=(0.48, 0.50, 0.34), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.92)
    mat_cobble = make_tex_mat("Cobble", "mt_cobble_real.png", tint=(0.94, 0.88, 0.78), roughness=1.0, nrm_str=0.10, sat=0.84)
    mat_stone = make_tex_mat("Limestone", "mt_limestone_real.png", tint=(0.98, 0.93, 0.84), roughness=1.0, nrm_filename="mt_limestone_nrm.png", nrm_str=0.14, sat=0.80)
    mat_drystone = make_tex_mat("DryStone", "mt_drystone_real.png", tint=(0.90, 0.86, 0.78), roughness=1.0, nrm_filename="mt_drystone_nrm.png", nrm_str=0.18, sat=0.82)
    mat_wood = make_tex_mat("Wood", "ship_oak.png", tint=(0.76, 0.56, 0.38), roughness=1.0, sat=0.84)

    # Powdery matte Morandi gouache plaster & terracotta palettes (ZERO glossy plastic!)
    plasters = [
        make_tex_mat("PlasterCream", "mt_limestone_real.png", tint=(1.02, 0.98, 0.88), roughness=1.0, nrm_str=0.0, sat=0.68),
        make_tex_mat("PlasterPeach", "mt_limestone_real.png", tint=(0.99, 0.90, 0.79), roughness=1.0, nrm_str=0.0, sat=0.72),
        make_tex_mat("PlasterIvory", "mt_limestone_real.png", tint=(1.04, 1.01, 0.93), roughness=1.0, nrm_str=0.0, sat=0.60),
    ]
    roofs = [
        make_tex_mat("RoofSienna", "mt_terracotta_real.png", tint=(0.98, 0.80, 0.68), roughness=1.0, nrm_filename="mt_terracotta_nrm.png", nrm_str=0.08, sat=0.62, val=0.90),
        make_tex_mat("RoofClay", "mt_terracotta_real.png", tint=(0.90, 0.74, 0.62), roughness=1.0, nrm_filename="mt_terracotta_nrm.png", nrm_str=0.08, sat=0.58, val=0.88),
        make_tex_mat("RoofRose", "mt_terracotta_real.png", tint=(0.96, 0.74, 0.68), roughness=1.0, nrm_filename="mt_terracotta_nrm.png", nrm_str=0.08, sat=0.60, val=0.89),
    ]
    mat_cypress = make_tex_mat("Cypress", "mt_olive_real.png", tint=(0.74, 0.84, 0.66), roughness=0.95)
    mat_olive = make_tex_mat("Olive", "mt_olive_real.png", tint=(0.96, 1.02, 0.78), roughness=0.95)
    mat_trim = make_solid_mat("DarkBeam", (0.34, 0.25, 0.18), roughness=0.92)
    mat_dark = make_solid_mat("WindowDark", (0.20, 0.17, 0.16), roughness=0.96)
    mat_gold = make_solid_mat("Brass", (0.80, 0.64, 0.30), roughness=0.50, metallic=0.4)
    mat_banner = make_solid_mat("Banner", (0.72, 0.26, 0.19), roughness=0.88)
    mat_lantern = make_solid_mat("LanternGlow", (1.0, 0.88, 0.56), roughness=0.4)

    all_objs: list[bpy.types.Object] = []
    all_objs += add_hillside_terrain(mat_meadow, mat_cobble)
    all_objs += add_pier_and_quay(mat_stone, mat_drystone, mat_wood, mat_trim, mat_lantern)

    # Belém Tower resting firmly on the harbor terrace
    bz = hill_height(-1.05, -0.65)
    all_objs += add_belem_tower((-1.05, -0.65, bz - 0.16), mat_stone, mat_cobble, mat_trim, mat_dark, mat_gold, mat_banner)

    # 9 multi-elevation houses following the hillside contour organically!
    house_specs = [
        ("h1", (1.15, -0.55), 0.16, 1.28, 0.96, 0.84, 0, 0),
        ("h2", (2.32, 0.08), -0.28, 1.12, 0.88, 0.76, 1, 1),
        ("h3", (1.18, 0.88), 0.05, 1.48, 1.04, 0.96, 2, 0),
        ("h4", (2.42, 1.55), 0.24, 1.22, 0.94, 0.82, 0, 2),
        ("h5", (-2.42, 0.55), 0.38, 1.16, 0.90, 0.80, 1, 1),
        ("h6", (-2.18, 1.82), -0.14, 1.38, 0.98, 0.90, 2, 0),
        ("h7", (0.28, 2.22), 0.12, 1.44, 1.02, 0.92, 0, 2),
        ("h8", (-1.02, 2.58), -0.22, 1.18, 0.90, 0.78, 1, 1),
        ("h9", (1.58, 2.65), -0.08, 1.24, 0.92, 0.86, 2, 0),
    ]
    for name, (hx, hy), rz, w, d, h, pi, ri in house_specs:
        hz = hill_height(hx, hy)
        all_objs += add_house(name, (hx, hy, hz - 0.08), rz, w, d, h, plasters[pi], roofs[ri], mat_trim, mat_dark)

    # Organic slender cypresses framing the village silhouette
    cypress_pts = [
        (-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20),
        (0.08, 0.42, 1.95), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58),
        (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65),
        (-2.22, -0.82, 1.75),
    ]
    for i, (cx, cy, ch) in enumerate(cypress_pts):
        all_objs += add_cypress(f"cyp_{i}", (cx, cy, hill_height(cx, cy) - 0.06), ch, mat_cypress, mat_trim)

    # Lush multi-cluster Mediterranean olive trees softening walls & slopes
    olive_pts = [
        (1.88, -1.05, 0.95), (2.95, 0.75, 1.05), (-3.15, 0.45, 0.98),
        (-1.62, 1.45, 0.88), (0.98, 1.82, 0.92), (-2.65, 2.68, 1.12),
        (2.75, 2.65, 0.96), (0.18, -1.48, 0.78),
    ]
    for i, (ox, oy, os) in enumerate(olive_pts):
        all_objs += add_olive_tree(f"olive_{i}", (ox, oy, hill_height(ox, oy) - 0.05), os, mat_olive, mat_trim)

    bake_and_export(all_objs)


if __name__ == "__main__":
    build_lisbon_diorama()
