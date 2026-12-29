"""Blender Python (bpy) hard-surface architectural builder for Lisbon's Belém Tower.
Produces a crisp, zero-puffy, fully UV-mapped .glb with embedded 1024x1024 MOONTOWN textures.

Usage:
  blender --background --python tools/blender_build_belem_tower.py
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
TEX_STONE = ROOT / "web" / "assets" / "art" / "3d" / "port_stone_tex.png"
TEX_ROOF = ROOT / "web" / "assets" / "art" / "3d" / "port_roof_tex.png"
OUT_GLB = ROOT / "web" / "assets" / "art" / "3d" / "glb" / "port_000_belem_blender.glb"
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_textured_mat(name: str, img_path: Path, roughness: float = 0.88, tint=(1.0, 1.0, 1.0)) -> bpy.types.Material:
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
    return mat


def make_color_mat(name: str, rgb, roughness: float = 0.85, metallic: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def box_uv(obj: bpy.types.Object, scale: float = 0.65) -> None:
    """Apply clean world-scale tri-planar box UVs so masonry & roof tiles NEVER stretch."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(mesh)
    bm.free()


def add_box(name: str, size, loc, mat, uv_scale: float = 0.65) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    box_uv(obj, uv_scale)
    return obj


def add_cyl(name: str, r1: float, r2: float, h: float, segs: int, loc, mat, rot=(0, 0, 0), uv_scale: float = 0.75) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    box_uv(obj, uv_scale)
    return obj


def add_bartizan(name: str, loc, mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale: float = 1.0) -> None:
    x, y, z = loc
    s = scale
    # Stepped cantilevered corbel base
    add_cyl(f"{name}_c1", 0.08 * s, 0.22 * s, 0.22 * s, 10, (x, y, z - 0.14 * s), mat_trim)
    add_cyl(f"{name}_c2", 0.22 * s, 0.27 * s, 0.09 * s, 10, (x, y, z + 0.01 * s), mat_trim)
    # Cylindrical watchtower body
    add_cyl(f"{name}_body", 0.24 * s, 0.24 * s, 0.56 * s, 10, (x, y, z + 0.32 * s), mat_stone)
    # Upper overhanging ring cornice
    add_cyl(f"{name}_rim", 0.27 * s, 0.28 * s, 0.08 * s, 10, (x, y, z + 0.62 * s), mat_trim)
    # Conical terracotta dome/roof
    add_cyl(f"{name}_roof", 0.31 * s, 0.02 * s, 0.44 * s, 10, (x, y, z + 0.88 * s), mat_roof, uv_scale=1.15)
    # Brass finial
    add_cyl(f"{name}_fin", 0.035 * s, 0.01 * s, 0.16 * s, 8, (x, y, z + 1.15 * s), mat_gold)
    # Tiny dark arrow-loop slit
    add_box(f"{name}_slit", (0.06 * s, 0.04 * s, 0.18 * s), (x, y - 0.23 * s, z + 0.32 * s), mat_dark)


def add_window(name: str, loc, rot_z: float, mat_frame, mat_dark, w: float = 0.22, h: float = 0.42) -> None:
    # Recessed dark opening + crisp stone surround sill & jambs
    dx = -math.sin(rot_z)
    dy = math.cos(rot_z)
    x, y, z = loc
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, z), rotation=(0, 0, rot_z))
    dark = bpy.context.active_object
    dark.name = f"{name}_dark"
    dark.scale = (w, 0.08, h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    dark.data.materials.append(mat_dark)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x + dx * 0.02, y + dy * 0.02, z - h * 0.52), rotation=(0, 0, rot_z))
    sill = bpy.context.active_object
    sill.name = f"{name}_sill"
    sill.scale = (w + 0.10, 0.14, 0.07)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sill.data.materials.append(mat_frame)
    box_uv(sill, 0.8)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x + dx * 0.02, y + dy * 0.02, z + h * 0.52), rotation=(0, 0, rot_z))
    lintel = bpy.context.active_object
    lintel.name = f"{name}_lintel"
    lintel.scale = (w + 0.10, 0.13, 0.08)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    lintel.data.materials.append(mat_frame)
    box_uv(lintel, 0.8)


def add_merlons_line(name: str, p0: Vector, p1: Vector, z: float, count: int, mat_stone, thickness: float = 0.16, h: float = 0.24) -> None:
    d = p1 - p0
    length = d.length
    ang = math.atan2(d.y, d.x)
    w = (length / max(1, count)) * 0.52
    for i in range(count):
        t = (i + 0.5) / count
        p = p0.lerp(p1, t)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(p.x, p.y, z + h * 0.5), rotation=(0, 0, ang))
        m = bpy.context.active_object
        m.name = f"{name}_{i}"
        m.scale = (w, thickness, h)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        m.data.materials.append(mat_stone)
        box_uv(m, 0.85)


def build_belem() -> None:
    clear_scene()
    mat_stone = make_textured_mat("Limestone", TEX_STONE, roughness=0.90)
    mat_trim = make_textured_mat("LimestoneTrim", TEX_STONE, roughness=0.86, tint=(0.90, 0.86, 0.78))
    mat_roof = make_textured_mat("Terracotta", TEX_ROOF, roughness=0.80)
    mat_dark = make_color_mat("WindowDark", (0.14, 0.10, 0.08), roughness=0.95)
    mat_gold = make_color_mat("BrassFinial", (0.78, 0.62, 0.28), roughness=0.40, metallic=0.65)
    mat_flag = make_color_mat("BannerRed", (0.68, 0.26, 0.18), roughness=0.85)

    # 1. Deep battered bastion foundation (extends down to z = -1.2 for rock-solid coastal grounding!)
    add_box("bastion_skirt", (2.82, 3.65, 1.45), (0.0, 0.35, -0.56), mat_trim, 0.55)
    # Main bastion platform walls (front/lower courtyard facing -Y)
    add_box("bastion_body", (2.68, 2.55, 1.05), (0.0, -0.35, 0.62), mat_stone, 0.60)
    # Flush battered base trim hugging the lower bastion cleanly (no floating overhang!)
    add_box("bastion_prow_base", (2.84, 2.72, 0.42), (0.0, -0.35, 0.18), mat_trim, 0.55)
    # Bastion upper prow deck & cornice
    add_box("bastion_cornice", (2.82, 2.70, 0.12), (0.0, -0.35, 1.18), mat_trim, 0.70)
    # Recessed inner courtyard rim
    add_box("courtyard_floor", (2.25, 1.95, 0.10), (0.0, -0.35, 1.12), mat_trim, 0.65)
    add_box("courtyard_well_rim", (0.98, 0.92, 0.18), (0.0, -0.45, 1.24), mat_trim, 0.80)
    add_box("courtyard_well_dark", (0.74, 0.68, 0.20), (0.0, -0.45, 1.18), mat_dark)

    # Cannon embrasures along bastion walls
    for cx in (-0.82, 0.0, 0.82):
        add_window(f"emb_front_{cx:.1f}", (cx, -1.62, 0.72), math.pi, mat_trim, mat_dark, w=0.22, h=0.26)
    for cy in (-1.05, -0.32, 0.42):
        add_window(f"emb_l_{cy:.1f}", (-1.34, cy, 0.72), math.pi / 2, mat_trim, mat_dark, w=0.22, h=0.26)
        add_window(f"emb_r_{cy:.1f}", (1.34, cy, 0.72), -math.pi / 2, mat_trim, mat_dark, w=0.22, h=0.26)

    # Bastion crenellated merlons
    add_merlons_line("m_bf", Vector((-1.25, -1.60, 0)), Vector((1.25, -1.60, 0)), 1.24, 6, mat_stone)
    add_merlons_line("m_bl", Vector((-1.32, -1.48, 0)), Vector((-1.32, 0.82, 0)), 1.24, 6, mat_stone)
    add_merlons_line("m_br", Vector((1.32, -1.48, 0)), Vector((1.32, 0.82, 0)), 1.24, 6, mat_stone)

    # 4 Lower bastion corner bartizan turrets
    add_bartizan("bt_fl", (-1.34, -1.58, 1.12), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.95)
    add_bartizan("bt_fr", (1.34, -1.58, 1.12), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.95)
    add_bartizan("bt_ml", (-1.34, 0.72, 1.12), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.92)
    add_bartizan("bt_mr", (1.34, 0.72, 1.12), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.92)

    # 2. Tall central Manueline keep tower (sits flush at back y = +1.35)
    add_box("keep_base", (1.96, 1.82, 3.05), (0.0, 1.38, 1.62), mat_stone, 0.62)
    add_box("keep_mid_band", (2.06, 1.92, 0.14), (0.0, 1.38, 2.38), mat_trim, 0.70)
    # Corbelled machicolation gallery at top
    add_box("keep_gallery", (2.22, 2.08, 0.28), (0.0, 1.38, 3.16), mat_trim, 0.72)
    add_merlons_line("m_kf", Vector((-1.04, 0.36, 0)), Vector((1.04, 0.36, 0)), 3.30, 6, mat_stone)
    add_merlons_line("m_kb", Vector((-1.04, 2.40, 0)), Vector((1.04, 2.40, 0)), 3.30, 6, mat_stone)
    add_merlons_line("m_kl", Vector((-1.09, 0.44, 0)), Vector((-1.09, 2.32, 0)), 3.30, 5, mat_stone)
    add_merlons_line("m_kr", Vector((1.09, 0.44, 0)), Vector((1.09, 2.32, 0)), 3.30, 5, mat_stone)

    # Upper recessed crown story + crisp terracotta hip roof
    add_box("keep_crown", (1.72, 1.58, 0.96), (0.0, 1.38, 3.74), mat_stone, 0.68)
    add_box("keep_crown_rim", (1.84, 1.70, 0.12), (0.0, 1.38, 4.24), mat_trim, 0.75)
    add_merlons_line("m_cf", Vector((-0.82, 0.56, 0)), Vector((0.82, 0.56, 0)), 4.30, 5, mat_stone, thickness=0.12, h=0.20)
    add_merlons_line("m_cb", Vector((-0.82, 2.20, 0)), Vector((0.82, 2.20, 0)), 4.30, 5, mat_stone, thickness=0.12, h=0.20)
    add_merlons_line("m_cl", Vector((-0.88, 0.62, 0)), Vector((-0.88, 2.14, 0)), 4.30, 4, mat_stone, thickness=0.12, h=0.20)
    add_merlons_line("m_cr", Vector((0.88, 0.62, 0)), Vector((0.88, 2.14, 0)), 4.30, 4, mat_stone, thickness=0.12, h=0.20)
    # Terracotta hip pyramid roof
    add_cyl("keep_roof", 1.18, 0.05, 0.88, 4, (0.0, 1.38, 4.66), mat_roof, rot=(0, 0, math.pi / 4), uv_scale=1.15)
    add_cyl("keep_finial", 0.05, 0.015, 0.32, 8, (0.0, 1.38, 5.18), mat_gold)

    # 4 Upper corner bartizan turrets on the keep
    add_bartizan("bt_kfl", (-0.88, 0.56, 4.02), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.72)
    add_bartizan("bt_kfr", (0.88, 0.56, 4.02), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.72)
    add_bartizan("bt_kbl", (-0.88, 2.20, 4.02), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.72)
    add_bartizan("bt_kbr", (0.88, 2.20, 4.02), mat_stone, mat_trim, mat_roof, mat_gold, mat_dark, scale=0.72)

    # Projecting Manueline loggia balcony on the front (-Y) keep facade
    add_box("loggia_floor", (1.42, 0.48, 0.14), (0.0, 0.28, 1.92), mat_trim, 0.8)
    add_box("loggia_rail", (1.40, 0.12, 0.24), (0.0, 0.08, 2.10), mat_trim, 0.85)
    add_box("loggia_back", (1.28, 0.12, 0.62), (0.0, 0.46, 2.28), mat_dark)
    for px in (-0.60, -0.30, 0.0, 0.30, 0.60):
        add_cyl(f"log_col_{px:.2f}", 0.045, 0.042, 0.62, 8, (px, 0.10, 2.28), mat_stone)
    # Sloped terracotta loggia awning roof
    add_box("loggia_roof", (1.48, 0.54, 0.10), (0.0, 0.26, 2.66), mat_roof, 1.2)
    bpy.data.objects["loggia_roof"].rotation_euler = (0.36, 0.0, 0.0)

    # Main keep front doorway & upper twin windows on all 4 facades
    add_window("door_keep", (0.0, 0.46, 1.48), math.pi, mat_trim, mat_dark, w=0.34, h=0.56)
    for wx in (-0.36, 0.36):
        add_window(f"win_f_{wx:.2f}", (wx, 0.46, 2.92), math.pi, mat_trim, mat_dark, w=0.22, h=0.38)
        add_window(f"win_b_{wx:.2f}", (wx, 2.30, 2.92), 0.0, mat_trim, mat_dark, w=0.22, h=0.38)
    for wy in (1.02, 1.74):
        add_window(f"win_l_{wy:.2f}", (-0.98, wy, 2.25), math.pi / 2, mat_trim, mat_dark, w=0.22, h=0.40)
        add_window(f"win_r_{wy:.2f}", (0.98, wy, 2.25), -math.pi / 2, mat_trim, mat_dark, w=0.22, h=0.40)
    add_window("win_crown_f", (0.0, 0.58, 3.72), math.pi, mat_trim, mat_dark, w=0.26, h=0.38)
    add_window("win_crown_b", (0.0, 2.18, 3.72), 0.0, mat_trim, mat_dark, w=0.26, h=0.38)

    # Flagstaff & crisp pennant
    add_cyl("flagpole", 0.028, 0.022, 1.10, 6, (0.0, 1.38, 5.42), mat_gold)
    add_box("pennant", (0.72, 0.03, 0.28), (0.38, 1.38, 5.78), mat_flag, 1.0)

    # Export clean crisp hard-surface GLB with embedded 1024x1024 textures!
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
    build_belem()
