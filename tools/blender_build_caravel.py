"""Blender Python (bpy) hard-surface 16th-century Portuguese Caravel builder.
Crisp planked oak hull, fender rails, rudder, raised stern castle, stairs, ornate brass lantern,
billowed thin-shell UV-mapped sails (real Order-of-Christ red cross), pennant flags & rigging.

Usage:
  blender --background --python tools/blender_build_caravel.py
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
TEX_OAK = ROOT / "web" / "assets" / "art" / "3d" / "ship_oak.png"
TEX_SAIL = ROOT / "web" / "assets" / "art" / "3d" / "ship_sail_linen.png"
TEX_CROSS = ROOT / "web" / "assets" / "art" / "3d" / "ship_sail_cross.png"
OUT_GLB = ROOT / "web" / "assets" / "art" / "3d" / "glb" / "ship_caravel_blender.glb"
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_tex_mat(name: str, img_path: Path, nrm_path: Path | None = None, tint=(1.0, 1.0, 1.0), roughness=0.92, double_sided=False, nrm_str=0.85) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path))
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

    if nrm_path is not None and nrm_path.exists():
        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = bpy.data.images.load(str(nrm_path))
        n_tex.image.colorspace_settings.name = "Non-Color"
        n_tex.image.pack()
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = nrm_str
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_solid_mat(name: str, rgb, roughness=0.75, metallic=0.0, emission=None) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.4
    return mat


def box_uv(obj: bpy.types.Object, sx=0.85, sy=1.1) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv].uv = (c.x * sx, c.y * sy)
            elif ax >= ay:
                lp[uv].uv = (c.y * sx, c.z * sy)
            else:
                lp[uv].uv = (c.x * sx, c.z * sy)
    bm.to_mesh(obj.data)
    bm.free()


def add_box(name: str, size, loc, mat, rot=(0, 0, 0), bevel_w=0.014) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = min(bevel_w, min(size) * 0.18)
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    obj.data.materials.append(mat)
    box_uv(obj)
    return obj


def add_rod(name: str, p0: Vector, p1: Vector, r1: float, r2: float, segs: int, mat) -> bpy.types.Object:
    d = p1 - p0
    length = d.length
    mid = (p0 + p1) * 0.5
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=length, location=mid)
    obj = bpy.context.active_object
    obj.name = name
    quat = d.normalized().to_track_quat("Z", "Y")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = quat
    obj.data.materials.append(mat)
    box_uv(obj)
    return obj


def build_hull(mat_oak, mat_dark, mat_deck) -> None:
    """Loft a high-res smooth curved 16th-century caravel hull (28x12 stations, bow +X, stern -X, Z-up)."""
    L, B, H = 1.32, 0.50, 0.46
    us = [(-1.0 + 2.0 * i / 27.0) for i in range(28)]
    vs = [j / 11.0 for j in range(12)]

    def pt(u: float, v: float, side: float) -> Vector:
        x = u * L
        if u >= 0:
            bf = max(0.0, (1.0 - (u ** 1.72))) ** 0.76
        else:
            bf = 0.60 + 0.40 * (1.0 - ((-u) ** 1.50))
        yf = math.sin(v * math.pi * 0.52) if v < 1.0 else 0.96
        y = side * B * bf * yf
        sheer = H + 0.16 * (u ** 2) + (0.28 * ((-u - 0.32) / 0.68) ** 1.1 if u < -0.32 else 0.0)
        if u > 0.52:
            sheer += 0.14 * ((u - 0.52) / 0.48)
        z = -0.18 + (sheer + 0.18) * v
        return Vector((x, y, z))

    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()

    # Outer hull sides (starboard +Y, port -Y)
    for side in (1, -1):
        grid = [[bm.verts.new(pt(u, v, side)) for v in vs] for u in us]
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                a, b, c, d = grid[i][j], grid[i+1][j], grid[i+1][j+1], grid[i][j+1]
                f = bm.faces.new((a, b, c, d) if side == 1 else (a, d, c, b))
                for lp in f.loops:
                    lp[uv].uv = (lp.vert.co.x * 0.65, lp.vert.co.z * 1.15)
    # Transom stern cap (u = -1.0)
    st_l = [bm.verts.new(pt(-1.0, v, -1)) for v in vs]
    st_r = [bm.verts.new(pt(-1.0, v, 1)) for v in vs]
    for j in range(len(vs) - 1):
        f = bm.faces.new((st_l[j], st_r[j], st_r[j+1], st_l[j+1]))
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.y * 0.85, lp.vert.co.z * 1.15)

    mesh = bpy.data.meshes.new("CaravelHullMesh")
    bm.to_mesh(mesh)
    bm.free()
    hull = bpy.data.objects.new("CaravelHull", mesh)
    bpy.context.collection.objects.link(hull)
    hull.data.materials.append(mat_oak)

    # Planked main deck
    bm_d = bmesh.new()
    uv_d = bm_d.loops.layers.uv.verify()
    d_l = [bm_d.verts.new(pt(u, 0.90, -1)) for u in us]
    d_r = [bm_d.verts.new(pt(u, 0.90, 1)) for u in us]
    for i in range(len(us) - 1):
        f = bm_d.faces.new((d_l[i], d_r[i], d_r[i+1], d_l[i+1]))
        for lp in f.loops:
            lp[uv_d].uv = (lp.vert.co.x * 0.72, lp.vert.co.y * 1.25)
    dm = bpy.data.meshes.new("CaravelDeckMesh")
    bm_d.to_mesh(dm)
    bm_d.free()
    deck = bpy.data.objects.new("CaravelDeck", dm)
    bpy.context.collection.objects.link(deck)
    deck.data.materials.append(mat_deck)

    # Crisp thick dark-sepia gunwale cap rails + external hull wales
    for side in (-1, 1):
        for i in range(len(us) - 1):
            add_rod(f"rail_{side}_{i}", pt(us[i], 1.0, side), pt(us[i+1], 1.0, side), 0.032, 0.032, 6, mat_dark)
            add_rod(f"wale_{side}_{i}", pt(us[i], 0.68, side) * Vector((1, 1.03, 1)), pt(us[i+1], 0.68, side) * Vector((1, 1.03, 1)), 0.024, 0.024, 6, mat_dark)
            add_rod(f"wale2_{side}_{i}", pt(us[i], 0.42, side) * Vector((1, 1.03, 1)), pt(us[i+1], 0.42, side) * Vector((1, 1.03, 1)), 0.022, 0.022, 6, mat_dark)
        # Vertical external fender ribs along mid-hull
        for u in (-0.68, -0.44, -0.18, 0.08, 0.34):
            add_rod(f"rib_{side}_{u:.2f}", pt(u, 0.36, side) * Vector((1, 1.03, 1)), pt(u, 1.0, side) * Vector((1, 1.01, 1)), 0.018, 0.018, 5, mat_dark)

    # Curved bow stempost & hinged stern rudder blade
    add_rod("stempost", pt(0.92, 0.1, 0), pt(1.04, 1.12, 0), 0.055, 0.042, 6, mat_dark)
    add_box("rudder_blade", (0.28, 0.06, 0.56), (-L - 0.10, 0.0, 0.08), mat_dark)


def build_sail(name: str, center: Vector, w: float, h: float, billow: float, mat, yaw: float = 0.0) -> bpy.types.Object:
    """Thin-shell curved square sail with clean 0..1 UVs (NO inverted cross, NO puffy blob!)."""
    # High-res smoothly curved double-sided sail with natural wind ripples
    nx, nz = 20, 16
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    cy, sy = math.cos(yaw), math.sin(yaw)
    grid = []
    for iz in range(nz + 1):
        tz = iz / nz
        row = []
        for ix in range(nx + 1):
            tx = ix / nx
            ly = (tx * 2.0 - 1.0) * (w * 0.5)
            lz = (tz - 0.5) * h
            dx = billow * math.sin(tx * math.pi) * math.sin(tz * math.pi) + 0.012 * math.sin(tx * math.pi * 5.0) * math.sin(tz * math.pi)
            rx = dx * cy - ly * sy
            ry = dx * sy + ly * cy
            row.append(bm.verts.new(center + Vector((rx, ry, lz))))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix+1], grid[iz+1][ix+1], grid[iz+1][ix]))
            uvs = [(ix/nx, iz/nz), ((ix+1)/nx, iz/nz), ((ix+1)/nx, (iz+1)/nz), (ix/nx, (iz+1)/nz)]
            for lp, (u, v) in zip(f.loops, uvs):
                lp[uv].uv = (u, v)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    # Give crisp slight canvas thickness via Solidify modifier
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.016
    return obj


def build_jib(name: str, p_top: Vector, p_front: Vector, p_aft: Vector, mat) -> bpy.types.Object:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    mid = (p_top + p_front + p_aft) / 3.0 + Vector((0.0, 0.08, 0.0))
    vt, vf, va, vm = bm.verts.new(p_top), bm.verts.new(p_front), bm.verts.new(p_aft), bm.verts.new(mid)
    for tri, uvs in [
        ((vt, vf, vm), [(0.5, 1.0), (0.0, 0.0), (0.5, 0.35)]),
        ((vf, va, vm), [(0.0, 0.0), (1.0, 0.0), (0.5, 0.35)]),
        ((va, vt, vm), [(1.0, 0.0), (0.5, 1.0), (0.5, 0.35)]),
    ]:
        f = bm.faces.new(tri)
        for lp, (u, v) in zip(f.loops, uvs):
            lp[uv].uv = (u, v)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.014
    return obj


def build_pennant(name: str, mast_top: Vector, length: float, h: float, mat) -> None:
    bm = bmesh.new()
    segs = 5
    top_v, bot_v = [], []
    for i in range(segs + 1):
        t = i / segs
        x = mast_top.x - t * length
        y = mast_top.y + 0.045 * math.sin(t * math.pi * 2.0)
        hh = h * (1.0 - t * 0.72)
        top_v.append(bm.verts.new((x, y, mast_top.z + hh * 0.5)))
        bot_v.append(bm.verts.new((x, y, mast_top.z - hh * 0.5)))
    for i in range(segs):
        bm.faces.new((bot_v[i], bot_v[i+1], top_v[i+1], top_v[i]))
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.010


def build_caravel() -> None:
    clear_scene()
    mat_oak = make_tex_mat("HullOak", TEX_OAK, TEX_OAK.with_name("ship_oak_nrm.png"), tint=(0.76, 0.56, 0.35), roughness=0.92, nrm_str=0.95)
    mat_deck = make_tex_mat("DeckOak", TEX_OAK, TEX_OAK.with_name("ship_oak_nrm.png"), tint=(0.86, 0.70, 0.48), roughness=0.94, nrm_str=0.80)
    mat_dark = make_tex_mat("TrimSepia", TEX_OAK, TEX_OAK.with_name("ship_oak_nrm.png"), tint=(0.40, 0.28, 0.19), roughness=0.92, nrm_str=0.65)
    mat_sail = make_tex_mat("SailLinen", TEX_SAIL, TEX_SAIL.with_name("ship_sail_nrm.png"), roughness=0.96, double_sided=True, nrm_str=0.60)
    mat_cross = make_tex_mat("SailCross", TEX_CROSS, TEX_SAIL.with_name("ship_sail_nrm.png"), roughness=0.96, double_sided=True, nrm_str=0.60)
    mat_flag = make_solid_mat("PennantRed", (0.72, 0.31, 0.22), roughness=0.84)
    mat_brass = make_solid_mat("Brass", (0.80, 0.62, 0.26), roughness=0.35, metallic=0.72)
    mat_glass = make_solid_mat("LanternGlow", (0.98, 0.86, 0.52), roughness=0.2, emission=(1.0, 0.78, 0.36))
    mat_dark_win = make_solid_mat("CabinDark", (0.14, 0.10, 0.08), roughness=0.95)
    mat_rope = make_solid_mat("Rope", (0.44, 0.34, 0.24), roughness=0.92)

    build_hull(mat_oak, mat_dark, mat_deck)

    # Raised stern castle cabin + railings + recessed stern windows + ornate brass lantern
    add_box("stern_cabin", (0.68, 0.68, 0.44), (-0.98, 0.0, 0.80), mat_oak)
    add_box("stern_roof", (0.72, 0.72, 0.07), (-0.98, 0.0, 1.04), mat_dark)
    add_box("cabin_door", (0.06, 0.20, 0.30), (-0.64, 0.0, 0.74), mat_dark_win)
    # Recessed twin arched stern windows
    for wy in (-0.16, 0.16):
        add_box(f"st_win_{wy:.2f}", (0.06, 0.14, 0.20), (-1.31, wy, 0.82), mat_dark_win)
        add_box(f"st_win_f_{wy:.2f}", (0.04, 0.18, 0.04), (-1.32, wy, 0.72), mat_dark)
        add_box(f"st_win_t_{wy:.2f}", (0.04, 0.18, 0.04), (-1.32, wy, 0.92), mat_dark)
    # Stern poop railings
    for sx in (-1.28, -0.68):
        add_rod(f"st_r_{sx:.2f}", Vector((sx, -0.32, 1.18)), Vector((sx, 0.32, 1.18)), 0.02, 0.02, 5, mat_dark)
    for sy in (-0.32, 0.32):
        add_rod(f"st_rs_{sy:.2f}", Vector((-1.28, sy, 1.18)), Vector((-0.68, sy, 1.18)), 0.02, 0.02, 5, mat_dark)
    # Turned ornate hexagonal brass stern lantern
    add_rod("lan_post", Vector((-1.26, 0, 1.06)), Vector((-1.26, 0, 1.24)), 0.028, 0.024, 6, mat_dark)
    add_rod("lan_base", Vector((-1.26, 0, 1.23)), Vector((-1.26, 0, 1.28)), 0.075, 0.055, 6, mat_brass)
    add_rod("lan_glass", Vector((-1.26, 0, 1.28)), Vector((-1.26, 0, 1.44)), 0.065, 0.075, 6, mat_glass)
    add_rod("lan_cap", Vector((-1.26, 0, 1.44)), Vector((-1.26, 0, 1.56)), 0.088, 0.012, 6, mat_brass)

    # Deck grating hatch
    add_box("deck_hatch", (0.34, 0.30, 0.06), (0.34, 0.0, 0.44), mat_dark)

    # Bowsprit spar
    bow_base = Vector((1.05, 0.0, 0.62))
    bow_tip = Vector((1.95, 0.0, 1.06))
    add_rod("bowsprit", bow_base, bow_tip, 0.044, 0.024, 8, mat_dark)

    # Main mast + crow's nest + mainsail (Order of Christ cross!) + topsail + pennant
    main_x = 0.06
    add_rod("mast_main", Vector((main_x, 0, 0.40)), Vector((main_x, 0, 2.38)), 0.056, 0.032, 8, mat_dark)
    add_rod("crows_nest", Vector((main_x, 0, 1.62)), Vector((main_x, 0, 1.76)), 0.11, 0.14, 10, mat_oak)
    add_rod("yard_main", Vector((main_x + 0.06, -0.68, 1.60)), Vector((main_x + 0.06, 0.68, 1.60)), 0.028, 0.024, 6, mat_dark)
    build_sail("MainSail", Vector((main_x + 0.08, 0.0, 1.18)), 1.24, 0.84, 0.24, mat_cross, yaw=0.22)
    add_rod("yard_top", Vector((main_x + 0.05, -0.44, 2.18)), Vector((main_x + 0.05, 0.44, 2.18)), 0.022, 0.018, 6, mat_dark)
    build_sail("TopSail", Vector((main_x + 0.06, 0.0, 1.98)), 0.82, 0.42, 0.14, mat_sail, yaw=0.22)
    build_pennant("MainFlag", Vector((main_x, 0, 2.30)), 0.56, 0.16, mat_flag)

    # Fore mast + fore sail + pennant
    fore_x = 0.72
    add_rod("mast_fore", Vector((fore_x, 0, 0.44)), Vector((fore_x, 0, 1.88)), 0.044, 0.026, 8, mat_dark)
    add_rod("yard_fore", Vector((fore_x + 0.05, -0.48, 1.56)), Vector((fore_x + 0.05, 0.48, 1.56)), 0.024, 0.020, 6, mat_dark)
    build_sail("ForeSail", Vector((fore_x + 0.06, 0.0, 1.22)), 0.90, 0.68, 0.18, mat_sail, yaw=0.22)
    build_pennant("ForeFlag", Vector((fore_x, 0, 1.82)), 0.42, 0.12, mat_flag)

    # Mizzen mast + aft sail + pennant
    miz_x = -0.82
    add_rod("mast_mizzen", Vector((miz_x, 0, 0.88)), Vector((miz_x, 0, 1.92)), 0.036, 0.022, 8, mat_dark)
    add_rod("yard_mizzen", Vector((miz_x + 0.04, -0.34, 1.66)), Vector((miz_x + 0.04, 0.34, 1.66)), 0.020, 0.018, 6, mat_dark)
    build_sail("MizzenSail", Vector((miz_x + 0.05, 0.0, 1.40)), 0.62, 0.52, 0.13, mat_sail, yaw=0.22)
    build_pennant("MizzenFlag", Vector((miz_x, 0, 1.86)), 0.34, 0.11, mat_flag)

    # Bowsprit jib sail
    build_jib("JibSail", Vector((fore_x + 0.02, 0.0, 1.64)), bow_tip * 0.96, Vector((1.12, 0.0, 0.72)), mat_sail)

    # Crisp taut rigging stays
    add_rod("stay_jib", Vector((fore_x, 0, 1.72)), bow_tip, 0.010, 0.010, 4, mat_rope)
    add_rod("stay_main_fore", Vector((main_x, 0, 2.22)), Vector((fore_x, 0, 1.68)), 0.010, 0.010, 4, mat_rope)
    add_rod("stay_main_miz", Vector((main_x, 0, 2.18)), Vector((miz_x, 0, 1.74)), 0.010, 0.010, 4, mat_rope)
    for side in (-1, 1):
        add_rod(f"shroud_main_{side}", Vector((main_x, 0, 1.68)), Vector((main_x - 0.14, side * 0.48, 0.46)), 0.010, 0.010, 4, mat_rope)
        add_rod(f"shroud_fore_{side}", Vector((fore_x, 0, 1.56)), Vector((fore_x - 0.10, side * 0.40, 0.50)), 0.010, 0.010, 4, mat_rope)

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
    build_caravel()
