"""Builds 6 distinct historically-accurate 16th-century ship GLBs matching the REAL
25 shipTypes (0..24) in Uncharted Waters II world.json, in matte Morandi gouache:
  - ship_lateen_blender.glb     (0/1/2/4/13/18: sleek single/twin-mast triangular lateen boat)
  - ship_junk_blender.glb       (17 中国式帆船: battened bamboo lug sails, upturned stern)
  - ship_galley_blender.glb     (20 威尼斯炮舰: long low hull, twin banks of oars, ram bow)
  - ship_atakebune_blender.glb  (23 安宅船: heavy armored timber deckhouse fortress + oars)
  - ship_sekibune_blender.glb   (24 关船: sleek fast Japanese coastal galley + single sail)
  - ship_ironclad_blender.glb   (16 大型轮船 / 22 铁甲船: iron-plated hull, twin funnels, paddlewheels)

Usage:
  blender --background --python tools/blender_build_real_ships.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_build_caravel as bc

OUT_DIR = bc.ROOT / "web" / "assets" / "art" / "3d" / "glb"


def export_glb(filename: str) -> None:
    out_glb = OUT_DIR / filename
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[OK] {filename} ({out_glb.stat().st_size / 1024:.1f} KB)")


def common_mats(oak_tint=(0.74, 0.56, 0.36), sail_tint=(0.94, 0.90, 0.80), flag_rgb=(0.64, 0.28, 0.22)):
    oak = bc.make_tex_mat("HullOak", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=oak_tint, roughness=1.0, double_sided=True, nrm_str=0.18)
    deck = bc.make_tex_mat("DeckOak", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=(oak_tint[0]*1.08, oak_tint[1]*1.08, oak_tint[2]*1.08), roughness=1.0, double_sided=True, nrm_str=0.15)
    dark = bc.make_tex_mat("TrimSepia", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=(0.34, 0.25, 0.18), roughness=1.0, double_sided=True, nrm_str=0.15)
    sail = bc.make_tex_mat("SailLinen", bc.TEX_SAIL, bc.TEX_SAIL.with_name("ship_sail_nrm.png"), tint=sail_tint, roughness=1.0, double_sided=True, nrm_str=0.14)
    flag = bc.make_solid_mat("PennantFlag", flag_rgb, roughness=1.0)
    iron = bc.make_solid_mat("IronPlate", (0.28, 0.31, 0.34), roughness=0.85, metallic=0.35)
    brass = bc.make_solid_mat("Brass", (0.76, 0.60, 0.28), roughness=0.55, metallic=0.45)
    win = bc.make_solid_mat("CabinDark", (0.12, 0.10, 0.08), roughness=1.0)
    return oak, deck, dark, sail, flag, iron, brass, win


def build_lateen_sail(name: str, p_top: Vector, p_fwd: Vector, p_aft: Vector, mat) -> None:
    bm = bmesh.new()
    v0 = bm.verts.new(p_top)
    v1 = bm.verts.new(p_fwd)
    v2 = bm.verts.new(p_aft)
    vm = bm.verts.new((p_top + p_fwd + p_aft) / 3.0 + Vector((0.0, 0.14, 0.0)))
    bm.faces.new((v0, v1, vm))
    bm.faces.new((v1, v2, vm))
    bm.faces.new((v2, v0, vm))
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.014


def build_junk_battened_sail(name: str, base_x: float, z0: float, h: float, w: float, mat_sail, mat_batten) -> None:
    """Real Chinese Junk battened bamboo lug sail (flat slatted silhouette!)."""
    bm = bmesh.new()
    rows = 5
    for r in range(rows):
        t0, t1 = r / rows, (r + 1) / rows
        z_a, z_b = z0 + h * t0, z0 + h * t1
        bulge_a = 0.14 * math.sin(t0 * math.pi)
        bulge_b = 0.14 * math.sin(t1 * math.pi)
        va = bm.verts.new((base_x + bulge_a, -w * 0.46, z_a))
        vb = bm.verts.new((base_x + bulge_a, w * 0.54, z_a))
        vc = bm.verts.new((base_x + bulge_b, w * 0.48, z_b))
        vd = bm.verts.new((base_x + bulge_b, -w * 0.44, z_b))
        bm.faces.new((va, vb, vc, vd))
        # Horizontal bamboo batten rib!
        bc.add_rod(f"{name}_bat_{r}", Vector((base_x + bulge_b + 0.015, -w * 0.46, z_b)), Vector((base_x + bulge_b + 0.015, w * 0.52, z_b)), 0.014, 0.014, 5, mat_batten)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_sail)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.015


def build_oars(count_per_side: int, x0: float, x1: float, y_out: float, z_deck: float, mat_dark) -> None:
    for side in (-1, 1):
        for i in range(count_per_side):
            t = i / max(1, count_per_side - 1)
            x = x0 + (x1 - x0) * t
            bc.add_rod(f"oar_{side}_{i}", Vector((x, side * 0.36, z_deck)), Vector((x - 0.12, side * y_out, 0.04)), 0.014, 0.020, 5, mat_dark)


def build_lateen():
    bc.clear_scene()
    oak, deck, dark, sail, flag, *_ = common_mats(oak_tint=(0.78, 0.62, 0.42), flag_rgb=(0.38, 0.54, 0.60))
    bc.build_hull(oak, dark, deck)
    bc.add_box("stern_low", (0.48, 0.56, 0.28), (-0.88, 0.0, 0.62), oak)
    bc.add_rod("mast_main", Vector((0.05, 0, 0.42)), Vector((0.05, 0, 2.05)), 0.045, 0.026, 8, dark)
    bc.add_rod("lateen_yard", Vector((-0.82, 0, 1.05)), Vector((0.92, 0, 2.28)), 0.026, 0.018, 6, dark)
    build_lateen_sail("LateenMain", Vector((0.92, 0, 2.26)), Vector((-0.80, 0, 1.05)), Vector((-0.18, 0, 0.72)), sail)
    bc.build_pennant("MainFlag", Vector((0.05, 0, 2.02)), 0.44, 0.14, flag)
    export_glb("ship_lateen_blender.glb")


def build_junk():
    bc.clear_scene()
    oak, deck, dark, sail, flag, _, _, win = common_mats(oak_tint=(0.66, 0.44, 0.28), sail_tint=(0.86, 0.76, 0.58), flag_rgb=(0.68, 0.26, 0.20))
    bc.build_hull(oak, dark, deck)
    # High upturned Chinese poop deckhouse with dark arched windows & curved tile roof!
    bc.add_box("junk_stern", (0.78, 0.76, 0.58), (-0.98, 0.0, 0.86), oak)
    bc.add_box("junk_roof", (0.92, 0.88, 0.12), (-0.98, 0.0, 1.20), dark)
    for wy in (-0.20, 0.0, 0.20):
        bc.add_box(f"jw_{wy:.2f}", (0.06, 0.12, 0.18), (-1.38, wy, 0.90), win)
    # 3 classic staggered bamboo-battened lug sails!
    for idx, (mx, mh, sw, sh, z0) in enumerate([
        (-0.78, 1.92, 0.72, 0.95, 0.98),
        (0.08, 2.38, 1.05, 1.28, 0.68),
        (0.86, 1.88, 0.74, 0.96, 0.66),
    ]):
        bc.add_rod(f"jmast_{idx}", Vector((mx, 0, 0.42)), Vector((mx, 0, mh)), 0.048, 0.028, 8, dark)
        build_junk_battened_sail(f"JunkSail_{idx}", mx + 0.04, z0, sh, sw, sail, dark)
        bc.build_pennant(f"jflag_{idx}", Vector((mx, 0, mh - 0.04)), 0.44, 0.14, flag)
    export_glb("ship_junk_blender.glb")


def build_galley():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, *_ = common_mats(oak_tint=(0.64, 0.48, 0.34), flag_rgb=(0.66, 0.24, 0.22))
    hull = bc.build_hull(oak, dark, deck)
    bpy.ops.object.select_all(action="SELECT")
    for o in bpy.context.selected_objects:
        if o.type == "MESH":
            o.scale = (1.35, 0.80, 0.78)
    bpy.ops.object.transform_apply(scale=True)
    # Sharp bronze/iron ramming prow!
    bc.add_rod("ram_prow", Vector((1.65, 0, 0.26)), Vector((2.28, 0, 0.30)), 0.09, 0.015, 6, iron)
    # Twin long banks of wooden oars!
    build_oars(10, -0.75, 0.95, 0.95, 0.36, dark)
    # Low twin lateen sails
    for idx, (mx, mh) in enumerate([(0.12, 2.08), (-0.75, 1.72)]):
        bc.add_rod(f"gmast_{idx}", Vector((mx, 0, 0.36)), Vector((mx, 0, mh)), 0.044, 0.024, 8, dark)
        bc.add_rod(f"gyard_{idx}", Vector((mx - 0.65, 0, mh - 0.85)), Vector((mx + 0.72, 0, mh + 0.15)), 0.024, 0.018, 6, dark)
        build_lateen_sail(f"GSail_{idx}", Vector((mx + 0.70, 0, mh + 0.12)), Vector((mx - 0.62, 0, mh - 0.82)), Vector((mx - 0.08, 0, 0.62)), sail)
        bc.build_pennant(f"gflag_{idx}", Vector((mx, 0, mh - 0.02)), 0.48, 0.14, flag)
    export_glb("ship_galley_blender.glb")


def build_atakebune():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = common_mats(oak_tint=(0.48, 0.38, 0.28), sail_tint=(0.90, 0.88, 0.82), flag_rgb=(0.24, 0.36, 0.52))
    bc.build_hull(oak, dark, deck)
    # Iconic Japanese heavy armored rectangular deckhouse fortress (yagura)!
    bc.add_box("yagura_lower", (1.68, 0.84, 0.52), (-0.08, 0.0, 0.74), iron)
    bc.add_box("yagura_upper", (1.12, 0.74, 0.42), (-0.28, 0.0, 1.20), oak)
    bc.add_box("yagura_roof", (1.28, 0.88, 0.12), (-0.28, 0.0, 1.44), dark)
    for gx in (-0.68, -0.28, 0.12, 0.52):
        for side in (-1, 1):
            bc.add_box(f"slit_{gx:.2f}_{side}", (0.14, 0.05, 0.10), (gx, side * 0.43, 0.80), win)
    build_oars(7, -0.68, 0.68, 0.88, 0.42, dark)
    # Square Japanese mast + broad crest sail
    bc.add_rod("amast", Vector((0.46, 0, 1.00)), Vector((0.46, 0, 2.38)), 0.054, 0.032, 8, dark)
    bc.add_rod("ayard", Vector((0.52, -0.62, 2.18)), Vector((0.52, 0.62, 2.18)), 0.028, 0.024, 6, dark)
    bc.build_sail("AtakeSail", Vector((0.54, 0, 1.72)), 1.18, 0.86, 0.18, sail, yaw=0.06)
    bc.build_pennant("AFlag", Vector((0.46, 0, 2.32)), 0.52, 0.18, flag)
    export_glb("ship_atakebune_blender.glb")


def build_sekibune():
    bc.clear_scene()
    oak, deck, dark, sail, flag, *_ = common_mats(oak_tint=(0.64, 0.48, 0.34), sail_tint=(0.92, 0.88, 0.80), flag_rgb=(0.62, 0.28, 0.24))
    bc.build_hull(oak, dark, deck)
    bpy.ops.object.select_all(action="SELECT")
    for o in bpy.context.selected_objects:
        if o.type == "MESH":
            o.scale = (1.22, 0.82, 0.82)
    bpy.ops.object.transform_apply(scale=True)
    bc.add_box("sk_shield", (1.25, 0.66, 0.26), (-0.12, 0.0, 0.58), dark)
    build_oars(8, -0.65, 0.78, 0.86, 0.38, dark)
    bc.add_rod("smast", Vector((0.18, 0, 0.42)), Vector((0.18, 0, 2.12)), 0.044, 0.026, 8, dark)
    bc.add_rod("syard", Vector((0.22, -0.52, 1.92)), Vector((0.22, 0.52, 1.92)), 0.024, 0.020, 6, dark)
    bc.build_sail("SekiSail", Vector((0.24, 0, 1.48)), 0.96, 0.76, 0.18, sail, yaw=0.06)
    bc.build_pennant("SFlag", Vector((0.18, 0, 2.08)), 0.44, 0.14, flag)
    export_glb("ship_sekibune_blender.glb")


def build_ironclad():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = common_mats(oak_tint=(0.30, 0.33, 0.36), sail_tint=(0.82, 0.80, 0.76), flag_rgb=(0.58, 0.22, 0.20))
    bc.build_hull(iron, dark, deck)
    # Armored sloped iron casemate + twin brass-rimmed steam funnels + side paddlewheels!
    bc.add_box("casemate", (1.68, 0.76, 0.46), (-0.10, 0.0, 0.72), iron)
    bc.add_box("case_roof", (1.56, 0.68, 0.08), (-0.10, 0.0, 0.98), dark)
    for fx in (-0.32, 0.22):
        bc.add_rod(f"funnel_{fx:.2f}", Vector((fx, 0, 1.00)), Vector((fx, 0, 1.95)), 0.13, 0.12, 12, iron)
        bc.add_rod(f"f_rim_{fx:.2f}", Vector((fx, 0, 1.88)), Vector((fx, 0, 1.98)), 0.14, 0.14, 12, brass)
    for side in (-1, 1):
        bc.add_rod(f"paddle_{side}", Vector((-0.05, side * 0.56, 0.32)), Vector((-0.05, side * 0.74, 0.32)), 0.38, 0.38, 12, dark)
        bc.add_box(f"pbox_{side}", (0.78, 0.22, 0.48), (-0.05, side * 0.52, 0.52), iron)
    for gx in (-0.65, -0.25, 0.15, 0.52):
        for side in (-1, 1):
            bc.add_box(f"igun_{gx:.2f}_{side}", (0.12, 0.06, 0.10), (gx, side * 0.40, 0.72), win)
    bc.add_rod("imast", Vector((0.88, 0, 0.44)), Vector((0.88, 0, 2.22)), 0.044, 0.024, 8, dark)
    bc.build_pennant("IFlag", Vector((0.88, 0, 2.16)), 0.52, 0.16, flag)
    export_glb("ship_ironclad_blender.glb")


if __name__ == "__main__":
    build_lateen()
    build_junk()
    build_galley()
    build_atakebune()
    build_sekibune()
    build_ironclad()
