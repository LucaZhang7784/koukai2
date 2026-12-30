"""Builds 10 additional historically distinct 16th-century ship GLBs so ALL 25 UW2 shipTypes
have authentic silhouettes & rigs in matte Morandi gouache matching MOONTOWN:
  - ship_balsa_blender.glb         (0 轻木船 / coastal skiff)
  - ship_hansa_cog_blender.glb     (1 汉萨柯克船 / Northern European single-square cog)
  - ship_dhow_blender.glb          (2 阿拉伯单桅帆船 / curved Arab lateen dhow)
  - ship_pinaza_blender.glb        (4 轻型三角帆船 / twin-lateen pinnace)
  - ship_barque_blender.glb        (6 巴克船 / 3-mast mixed square + lateen mizzen)
  - ship_brig_blender.glb          (7 双桅横帆船 / twin square-rigged fast cruiser)
  - ship_fluyte_blender.glb        (8 弗鲁特船 / pear-bellied Dutch merchantman)
  - ship_frigate_blender.glb       (10 护卫舰 / sleek broadside gun-deck warship)
  - ship_ship_of_line_blender.glb  (15 战列舰 / double-deck ornate gilded battleship)
  - ship_clipper_blender.glb       (21 飞剪船 / sharp-bowed 4-mast ocean clipper)

Usage:
  blender --background --python tools/blender_build_extra_ships.py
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
import blender_build_real_ships as rs

PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


def _add_square_sail(name: str, x: float, z_bot: float, z_top: float, half_w: float, bulge: float, mat_sail, mat_yard):
    bc.add_rod(f"{name}_y_t", Vector((x, -half_w * 1.08, z_top)), Vector((x, half_w * 1.08, z_top)), 0.022, 0.018, 8, mat_yard)
    bc.add_rod(f"{name}_y_b", Vector((x, -half_w * 1.02, z_bot)), Vector((x, half_w * 1.02, z_bot)), 0.016, 0.014, 6, mat_yard)
    bm = bmesh.new()
    nx, nz = 10, 8
    grid = []
    for iz in range(nz + 1):
        tz = iz / nz
        z = z_bot + (z_top - z_bot) * tz
        row = []
        for ix in range(nx + 1):
            tx = (ix / nx) * 2.0 - 1.0
            y = half_w * tx * (0.94 + 0.06 * tz)
            bx = bulge * math.sin(tz * math.pi) * (1.0 - 0.55 * tx * tx)
            row.append(bm.verts.new((x + bx, y, z)))
        grid.append(row)
    uv_layer = bm.loops.layers.uv.verify()
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
            f.smooth = True
            uvs = ((ix / nx, iz / nz), ((ix + 1) / nx, iz / nz), ((ix + 1) / nx, (iz + 1) / nz), (ix / nx, (iz + 1) / nz))
            for lp, uv_val in zip(f.loops, uvs):
                lp[uv_layer].uv = uv_val
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat_sail)
    sol = o.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.014
    return o


def _add_stern_details(x_center: float, w: float, d: float, z_top: float, mat_oak, mat_dark, mat_brass, mat_win, has_lantern=True):
    """Add overhanging cornice roof, cabin doorway, poop-deck railings & glowing brass stern lantern matching Caravel!"""
    # Overhanging cornice trim
    bc.add_box("stern_cornice", (w + 0.08, d + 0.08, 0.055), (x_center, 0.0, z_top + 0.02), mat_dark)
    # Recessed front cabin doorway facing bow (+X)
    bc.add_box("stern_door", (0.04, 0.18, 0.24), (x_center + w * 0.5 + 0.01, 0.0, z_top - 0.16), mat_win)
    # Delicate wooden railing posts & top rail around poop deck
    rz = z_top + 0.13
    for px in (-w * 0.44, 0.0, w * 0.44):
        for py in (-d * 0.44, d * 0.44):
            bc.add_rod(f"rp_{px:.2f}_{py:.2f}", Vector((x_center + px, py, z_top + 0.04)), Vector((x_center + px, py, rz)), 0.013, 0.013, 6, mat_dark)
    for py in (-d * 0.44, d * 0.44):
        bc.add_rod(f"rr_{py:.2f}", Vector((x_center - w * 0.44, py, rz)), Vector((x_center + w * 0.44, py, rz)), 0.014, 0.014, 6, mat_dark)
    bc.add_rod("rr_aft", Vector((x_center - w * 0.44, -d * 0.44, rz)), Vector((x_center - w * 0.44, d * 0.44, rz)), 0.014, 0.014, 6, mat_dark)
    # Glowing warm brass stern lantern!
    if has_lantern:
        lx = x_center - w * 0.46
        bc.add_rod("lant_pole", Vector((lx, 0.0, z_top + 0.04)), Vector((lx, 0.0, z_top + 0.22)), 0.016, 0.014, 8, mat_dark)
        bc.add_rod("lant_base", Vector((lx, 0.0, z_top + 0.21)), Vector((lx, 0.0, z_top + 0.25)), 0.055, 0.068, 8, mat_brass)
        glow_mat = bc.make_solid_mat("LanternGlow", (1.0, 0.90, 0.56), roughness=0.35)
        if glow_mat.use_nodes:
            bsdf = glow_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.86, 0.48, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 3.2
        bc.add_rod("lant_glass", Vector((lx, 0.0, z_top + 0.25)), Vector((lx, 0.0, z_top + 0.41)), 0.056, 0.062, 8, glow_mat)
        bc.add_rod("lant_cap", Vector((lx, 0.0, z_top + 0.41)), Vector((lx, 0.0, z_top + 0.50)), 0.072, 0.012, 8, mat_brass)


def _add_rigging(mast_tops, bow_tip: Vector, stern_pt: Vector, mat_rope, shroud_y: float = 0.36, shroud_z: float = 0.44):
    """Add crisp diagonal forestays, backstays & inter-mast stays matching approved Caravel!"""
    for i, top in enumerate(mast_tops):
        if i == 0:
            bc.add_rod(f"rig_bow_{i}", top, bow_tip, 0.011, 0.011, 6, mat_rope)
        else:
            prev_base = Vector((mast_tops[i - 1].x, 0.0, mast_tops[i - 1].z * 0.52))
            bc.add_rod(f"rig_stay_{i}", top, prev_base, 0.010, 0.010, 6, mat_rope)
        if i == len(mast_tops) - 1:
            bc.add_rod(f"rig_aft_{i}", top, stern_pt, 0.010, 0.010, 6, mat_rope)
        # Side shroud stays anchoring masthead to gunwales
        for side in (-1.0, 1.0):
            bc.add_rod(f"rig_sh_{i}_{side:.0f}", Vector((top.x, 0.0, top.z * 0.82)), Vector((top.x - 0.08, side * shroud_y, shroud_z)), 0.009, 0.009, 5, mat_rope)


def _add_deck_hatch(x: float, mat_dark, mat_oak):
    bc.add_box("deck_hatch_frame", (0.34, 0.32, 0.06), (x, 0.0, 0.45), mat_dark)
    bc.add_box("deck_hatch_lid", (0.28, 0.26, 0.04), (x, 0.0, 0.49), mat_oak)


def _add_crows_nest(x: float, z: float, mat_dark):
    bc.add_rod(f"cn_{x:.2f}", Vector((x, 0.0, z)), Vector((x, 0.0, z + 0.16)), 0.10, 0.13, 10, mat_dark)


def _hull_half_beam(x: float, z: float) -> float:
    """Exact outer hull half-beam matching blender_build_caravel.build_hull()."""
    L, B, H = 1.32, 0.50, 0.46
    u = max(-1.0, min(1.0, x / L))
    if u >= 0:
        bf = max(0.0, (1.0 - (u ** 1.72))) ** 0.76
    else:
        bf = 0.60 + 0.40 * (1.0 - ((-u) ** 1.50))
    sheer = H + 0.16 * (u ** 2) + (0.28 * ((-u - 0.32) / 0.68) ** 1.1 if u < -0.32 else 0.0)
    if u > 0.52:
        sheer += 0.14 * ((u - 0.52) / 0.48)
    v = max(0.0, min(1.0, (z + 0.18) / (sheer + 0.18)))
    yf = math.sin(v * math.pi * 0.52) if v < 1.0 else 0.96
    return B * bf * yf


def _add_gunports(x_start: float, x_end: float, z: float, n: int, y_side: float | None, mat_dark):
    brass = bpy.data.materials.get("Brass") or bc.make_solid_mat("Brass", (0.82, 0.62, 0.22), roughness=0.38, metallic=0.65)
    for side in (-1.0, 1.0):
        for i in range(n):
            t = i / max(1, n - 1)
            x = x_start + (x_end - x_start) * t
            ys = _hull_half_beam(x, z) if y_side is None else y_side
            # Flush brass rim + recessed dark cannon opening mounted cleanly on hull flank
            bc.add_box(f"gp_rim_{side:.0f}_{i}_{z:.2f}", (0.105, 0.024, 0.092), (x, side * (ys + 0.008), z), brass)
            bc.add_box(f"gp_{side:.0f}_{i}_{z:.2f}", (0.074, 0.030, 0.064), (x, side * (ys + 0.011), z), mat_dark)


def _rich_mats(hull_rgb, sail_rgb=(0.94, 0.88, 0.74), flag_rgb=(0.74, 0.20, 0.18), trim_rgb=(0.24, 0.16, 0.10)):
    """Rich, saturated, matte MOONTOWN gouache ship materials (warm aged oak, stitched cream linen, deep walnut trim!)."""
    oak = bc.make_tex_mat("HullOak", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=hull_rgb, roughness=0.92, double_sided=True, nrm_str=0.28)
    deck = bc.make_tex_mat("DeckOak", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=(hull_rgb[0] * 1.18, hull_rgb[1] * 1.12, hull_rgb[2] * 1.02), roughness=0.95, double_sided=True, nrm_str=0.20)
    dark = bc.make_tex_mat("TrimSepia", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=trim_rgb, roughness=0.92, double_sided=True, nrm_str=0.22)
    sail = bc.make_tex_mat("SailLinen", bc.TEX_SAIL, bc.TEX_SAIL.with_name("ship_sail_nrm.png"), tint=sail_rgb, roughness=0.96, double_sided=True, nrm_str=0.20)
    flag = bc.make_solid_mat("PennantFlag", flag_rgb, roughness=0.88)
    iron = bc.make_solid_mat("IronPlate", (0.18, 0.20, 0.23), roughness=0.65, metallic=0.55)
    brass = bc.make_solid_mat("Brass", (0.82, 0.62, 0.22), roughness=0.38, metallic=0.65)
    win = bc.make_solid_mat("CabinDark", (0.09, 0.08, 0.07), roughness=0.92)
    return oak, deck, dark, sail, flag, iron, brass, win


def _upsample_ship_36k(target_tris: int = 36000):
    def _cnt(o):
        return sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    cur = sum(_cnt(o) for o in meshes)
    ordered = sorted([o for o in meshes if _cnt(o) >= 4], key=_cnt, reverse=True)
    for pass_idx in (1, 2, 3, 4):
        if cur >= target_tris:
            break
        for o in ordered:
            if cur >= target_tris:
                break
            cb = _cnt(o)
            if cb == 0 or cb > 40000:
                continue
            sub = o.modifiers.new(f"SubShip36k_{pass_idx}", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = 1
            sub.render_levels = 1
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=sub.name)
            cur += (_cnt(o) - cb)
    if cur < target_tris:
        raise RuntimeError(f"[REJECTED < {target_tris}] only {cur} tris!")
    return cur


def _render_preview(preview_name: str):
    """Rich Cycles OptiX sunlit ocean render (warm golden key sun + cool cerulean sky + watercolor sea plane!)."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("ShipWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.58, 0.72, 0.82, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    # Warm golden afternoon key sun casting crisp shadows across hull planks & billowing sails
    sun_data = bpy.data.lights.new("KeySun", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.90, 0.72)
    sun_data.angle = math.radians(2.2)
    sun = bpy.data.objects.new("KeySun", sun_data)
    sun.rotation_euler = (math.radians(52), math.radians(14), math.radians(40))
    scene.collection.objects.link(sun)

    # Cool cerulean water plane ONLY for the preview render (deleted before? No — exported BEFORE render!)
    sea_tex_path = bc.ROOT / "web" / "assets" / "art" / "3d" / "sea_3d_tex.png"
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.08))
    sea = bpy.context.active_object
    sea.name = "_PreviewSea"
    if sea_tex_path.exists():
        sea_mat = bc.make_tex_mat("PreviewSeaMat", sea_tex_path, None, tint=(0.68, 0.86, 0.94), roughness=0.45, double_sided=False, nrm_str=0.0)
    else:
        sea_mat = bc.make_solid_mat("PreviewSeaMat", (0.16, 0.34, 0.44), roughness=0.42)
    sea.data.materials.append(sea_mat)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 32
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = Vector((3.85, -4.55, 2.55))
    cam.rotation_euler = (Vector((0.0, 0.0, 1.25)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = str(PREVIEW_DIR / f"{preview_name}.png")
    bpy.ops.render.render(write_still=True)


def _finish(glb_name: str, preview_name: str):
    tris = _upsample_ship_36k(36000)
    rs.export_glb(glb_name)
    print(f"[SHIP >=36K] {glb_name}: {tris} tris")
    _render_preview(preview_name)


def build_balsa():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(
        hull_rgb=(0.56, 0.36, 0.20),
        sail_rgb=(0.95, 0.88, 0.74),
        flag_rgb=(0.76, 0.36, 0.14),
    )
    # Proper small curved wooden coastal sailboat (uniformly scaled around world origin!)
    from mathutils import Matrix
    bc.build_hull(oak, dark, deck)
    hull_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    scale_mat = Matrix.Diagonal((0.78, 0.76, 0.74, 1.0))
    for o in hull_objs:
        o.data.transform(scale_mat @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.data.update()

    # Low stern transom seat & wooden tiller/rudder
    bc.add_box("balsa_stern_seat", (0.28, 0.42, 0.10), (-0.72, 0.0, 0.38), oak)
    bc.add_box("balsa_rudder_blade", (0.14, 0.04, 0.30), (-1.04, 0.0, 0.18), dark)
    bc.add_rod("balsa_tiller", Vector((-1.02, 0.0, 0.38)), Vector((-0.74, 0.0, 0.48)), 0.018, 0.014, 6, dark)

    # Cross-thwart wooden benches + compact cargo hatch
    for tx, tw in ((0.38, 0.48), (-0.34, 0.56)):
        bc.add_box(f"balsa_bench_{tx:.2f}", (0.14, tw, 0.045), (tx, 0.0, 0.34), dark)
    bc.add_box("balsa_hatch_frame", (0.24, 0.24, 0.045), (0.18, 0.0, 0.34), dark)
    bc.add_box("balsa_hatch_lid", (0.19, 0.19, 0.03), (0.18, 0.0, 0.37), oak)

    # Single stout mast + forestay, backstay & side shrouds + billowing stitched square sail
    bc.add_rod("mast", Vector((0.02, 0, 0.28)), Vector((0.02, 0, 1.88)), 0.044, 0.024, 10, dark)
    _add_rigging([Vector((0.02, 0, 1.82))], Vector((0.88, 0, 0.50)), Vector((-0.90, 0, 0.62)), dark, shroud_y=0.29, shroud_z=0.35)
    _add_square_sail("BalsaSail", 0.07, 0.66, 1.56, 0.62, 0.24, sail, dark)
    bc.build_pennant("Flag", Vector((0.02, 0, 1.86)), 0.40, 0.13, flag)
    _finish("ship_balsa_blender.glb", "ship_balsa")


def build_hansa_cog():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.44, 0.28, 0.16), flag_rgb=(0.78, 0.16, 0.16))
    bc.build_hull(oak, dark, deck)
    # High boxy Northern European fore & aft fighting castles
    bc.add_box("fore_castle", (0.58, 0.62, 0.46), (0.78, 0.0, 0.72), oak)
    bc.add_box("fore_cornice", (0.64, 0.68, 0.05), (0.78, 0.0, 0.96), dark)
    bc.add_box("aft_castle", (0.68, 0.72, 0.62), (-0.82, 0.0, 0.80), oak)
    _add_stern_details(-0.82, 0.68, 0.72, 1.11, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.28, dark, oak)
    bc.add_rod("mast", Vector((0.0, 0, 0.42)), Vector((0.0, 0, 2.38)), 0.055, 0.030, 10, dark)
    _add_crows_nest(0.0, 2.02, dark)
    _add_rigging([Vector((0.0, 0, 2.32))], Vector((1.05, 0, 0.85)), Vector((-1.14, 0, 1.12)), dark)
    _add_square_sail("CogMain", 0.08, 0.78, 1.98, 0.78, 0.28, sail, dark)
    bc.build_pennant("Flag", Vector((0.0, 0, 2.36)), 0.48, 0.15, flag)
    _finish("ship_hansa_cog_blender.glb", "ship_hansa_cog")


def build_dhow():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.52, 0.32, 0.17), sail_rgb=(0.96, 0.92, 0.80), flag_rgb=(0.14, 0.50, 0.34))
    bc.build_hull(oak, dark, deck)
    bc.add_box("stern_dhow", (0.56, 0.60, 0.38), (-0.88, 0.0, 0.68), oak)
    _add_stern_details(-0.88, 0.56, 0.60, 0.87, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.42, dark, oak)
    bc.add_rod("stem", Vector((0.95, 0, 0.42)), Vector((1.55, 0, 0.92)), 0.032, 0.018, 8, dark)
    bc.add_rod("mast", Vector((0.12, 0, 0.42)), Vector((-0.02, 0, 2.18)), 0.044, 0.024, 8, dark)
    _add_rigging([Vector((-0.02, 0, 2.12))], Vector((1.52, 0, 0.90)), Vector((-1.14, 0, 0.88)), dark)
    bc.add_rod("yard", Vector((-0.92, 0, 0.96)), Vector((1.12, 0, 2.48)), 0.026, 0.018, 8, dark)
    rs.build_lateen_sail("DhowSail", Vector((1.10, 0, 2.46)), Vector((-0.88, 0, 0.98)), Vector((-0.10, 0, 0.68)), sail)
    bc.build_pennant("Flag", Vector((-0.02, 0, 2.16)), 0.44, 0.14, flag)
    _finish("ship_dhow_blender.glb", "ship_dhow")


def build_pinaza():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.48, 0.30, 0.18), flag_rgb=(0.16, 0.36, 0.68))
    bc.build_hull(oak, dark, deck)
    bc.add_box("stern_pin", (0.48, 0.56, 0.30), (-0.88, 0.0, 0.62), oak)
    _add_stern_details(-0.88, 0.48, 0.56, 0.77, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.06, dark, oak)
    bc.add_rod("m_fore", Vector((0.42, 0, 0.42)), Vector((0.42, 0, 1.98)), 0.040, 0.022, 8, dark)
    bc.add_rod("m_aft", Vector((-0.42, 0, 0.42)), Vector((-0.42, 0, 1.72)), 0.036, 0.020, 8, dark)
    _add_rigging([Vector((0.42, 0, 1.94)), Vector((-0.42, 0, 1.68))], Vector((1.05, 0, 0.68)), Vector((-1.10, 0, 0.78)), dark)
    bc.add_rod("y_fore", Vector((-0.18, 0, 1.02)), Vector((1.06, 0, 2.12)), 0.022, 0.016, 6, dark)
    bc.add_rod("y_aft", Vector((-1.02, 0, 0.92)), Vector((0.12, 0, 1.82)), 0.020, 0.014, 6, dark)
    rs.build_lateen_sail("PinFore", Vector((1.04, 0, 2.10)), Vector((-0.16, 0, 1.02)), Vector((0.36, 0, 0.72)), sail)
    rs.build_lateen_sail("PinAft", Vector((0.10, 0, 1.80)), Vector((-1.00, 0, 0.92)), Vector((-0.46, 0, 0.72)), sail)
    bc.build_pennant("Flag", Vector((0.42, 0, 1.96)), 0.38, 0.12, flag)
    _finish("ship_pinaza_blender.glb", "ship_pinaza")


def build_barque():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.42, 0.25, 0.14), flag_rgb=(0.74, 0.18, 0.14))
    bc.build_hull(oak, dark, deck)
    bc.add_box("stern", (0.62, 0.68, 0.48), (-0.86, 0.0, 0.72), oak)
    _add_stern_details(-0.86, 0.62, 0.68, 0.96, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.28, dark, oak)
    bc.add_rod("bs", Vector((0.95, 0, 0.46)), Vector((1.72, 0, 0.88)), 0.032, 0.018, 8, dark)
    for nm, mx, mh in [("fore", 0.56, 2.15), ("main", -0.02, 2.52), ("miz", -0.68, 1.88)]:
        bc.add_rod(f"m_{nm}", Vector((mx, 0, 0.42)), Vector((mx, 0, mh)), 0.044, 0.022, 8, dark)
    _add_crows_nest(-0.02, 1.56, dark)
    _add_rigging([Vector((0.56, 0, 2.10)), Vector((-0.02, 0, 2.48)), Vector((-0.68, 0, 1.84))], Vector((1.70, 0, 0.87)), Vector((-1.14, 0, 0.98)), dark)
    _add_square_sail("ForeL", 0.62, 0.74, 1.38, 0.56, 0.20, sail, dark)
    _add_square_sail("ForeU", 0.62, 1.48, 2.02, 0.46, 0.16, sail, dark)
    _add_square_sail("MainL", 0.06, 0.76, 1.54, 0.70, 0.24, sail, dark)
    _add_square_sail("MainU", 0.06, 1.64, 2.32, 0.54, 0.18, sail, dark)
    bc.add_rod("y_miz", Vector((-1.18, 0, 1.02)), Vector((-0.18, 0, 1.98)), 0.022, 0.016, 6, dark)
    rs.build_lateen_sail("MizLat", Vector((-0.18, 0, 1.96)), Vector((-1.16, 0, 1.02)), Vector((-0.68, 0, 0.82)), sail)
    bc.build_pennant("Flag", Vector((-0.02, 0, 2.50)), 0.48, 0.15, flag)
    _finish("ship_barque_blender.glb", "ship_barque")


def build_brig():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.36, 0.22, 0.13), flag_rgb=(0.14, 0.30, 0.58))
    bc.build_hull(oak, dark, deck)
    bc.add_box("stern", (0.56, 0.62, 0.38), (-0.88, 0.0, 0.66), oak)
    _add_stern_details(-0.88, 0.56, 0.62, 0.85, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.04, dark, oak)
    _add_gunports(-0.48, 0.48, 0.34, 4, None, win)
    bc.add_rod("bs", Vector((0.95, 0, 0.46)), Vector((1.68, 0, 0.82)), 0.032, 0.018, 8, dark)
    bc.add_rod("m_fore", Vector((0.40, 0, 0.42)), Vector((0.40, 0, 2.28)), 0.046, 0.022, 8, dark)
    bc.add_rod("m_main", Vector((-0.34, 0, 0.42)), Vector((-0.34, 0, 2.48)), 0.048, 0.022, 8, dark)
    _add_crows_nest(-0.34, 1.50, dark)
    _add_rigging([Vector((0.40, 0, 2.22)), Vector((-0.34, 0, 2.44))], Vector((1.66, 0, 0.81)), Vector((-1.14, 0, 0.86)), dark)
    _add_square_sail("BF1", 0.46, 0.72, 1.38, 0.60, 0.22, sail, dark)
    _add_square_sail("BF2", 0.46, 1.48, 2.12, 0.48, 0.17, sail, dark)
    _add_square_sail("BM1", -0.28, 0.74, 1.46, 0.66, 0.24, sail, dark)
    _add_square_sail("BM2", -0.28, 1.56, 2.28, 0.52, 0.18, sail, dark)
    bc.build_pennant("Flag", Vector((-0.34, 0, 2.46)), 0.46, 0.15, flag)
    _finish("ship_brig_blender.glb", "ship_brig")


def build_fluyte():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.54, 0.34, 0.18), flag_rgb=(0.86, 0.42, 0.12))
    bc.build_hull(oak, dark, deck)
    # Tall narrow Dutch merchant stern transom (no protruding boxy belly slab!)
    bc.add_box("stern_fl", (0.58, 0.54, 0.68), (-0.90, 0.0, 0.80), oak)
    _add_stern_details(-0.90, 0.58, 0.54, 1.14, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.28, dark, oak)
    bc.add_rod("bs", Vector((0.95, 0, 0.46)), Vector((1.62, 0, 0.84)), 0.032, 0.018, 8, dark)
    for nm, mx, mh in [("fore", 0.56, 2.12), ("main", -0.02, 2.58), ("miz", -0.72, 1.72)]:
        bc.add_rod(f"m_{nm}", Vector((mx, 0, 0.42)), Vector((mx, 0, mh)), 0.048, 0.024, 8, dark)
    _add_crows_nest(-0.02, 1.58, dark)
    _add_rigging([Vector((0.56, 0, 2.08)), Vector((-0.02, 0, 2.54)), Vector((-0.72, 0, 1.68))], Vector((1.60, 0, 0.83)), Vector((-1.16, 0, 1.15)), dark)
    _add_square_sail("FF1", 0.62, 0.74, 1.38, 0.54, 0.20, sail, dark)
    _add_square_sail("FF2", 0.62, 1.48, 1.98, 0.42, 0.16, sail, dark)
    _add_square_sail("FM1", 0.06, 0.76, 1.56, 0.68, 0.24, sail, dark)
    _add_square_sail("FM2", 0.06, 1.66, 2.38, 0.52, 0.18, sail, dark)
    _add_square_sail("FMiz", -0.66, 0.96, 1.58, 0.38, 0.14, sail, dark)
    bc.build_pennant("Flag", Vector((-0.02, 0, 2.56)), 0.52, 0.16, flag)
    _finish("ship_fluyte_blender.glb", "ship_fluyte")


def build_frigate():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.30, 0.19, 0.12), flag_rgb=(0.76, 0.14, 0.14))
    bc.build_hull(oak, dark, deck)
    bc.add_box("stern_fr", (0.64, 0.72, 0.56), (-0.88, 0.0, 0.76), oak)
    _add_stern_details(-0.88, 0.64, 0.72, 1.04, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.28, dark, oak)
    bc.add_box("gal_trim", (0.08, 0.68, 0.08), (-1.21, 0.0, 0.88), brass)
    bc.add_box("gal_win", (0.08, 0.56, 0.18), (-1.20, 0.0, 0.74), win)
    _add_gunports(-0.58, 0.56, 0.35, 6, None, win)
    bc.add_rod("bs", Vector((0.95, 0, 0.48)), Vector((1.85, 0, 0.94)), 0.036, 0.018, 8, dark)
    for nm, mx, mh in [("fore", 0.58, 2.35), ("main", -0.02, 2.75), ("miz", -0.68, 2.08)]:
        bc.add_rod(f"m_{nm}", Vector((mx, 0, 0.42)), Vector((mx, 0, mh)), 0.048, 0.022, 8, dark)
    _add_crows_nest(-0.02, 1.56, dark)
    _add_rigging([Vector((0.58, 0, 2.30)), Vector((-0.02, 0, 2.70)), Vector((-0.68, 0, 2.04))], Vector((1.82, 0, 0.93)), Vector((-1.18, 0, 1.05)), dark)
    for prefix, x, s1, s2, w1, w2 in [("FRF", 0.64, 0.76, 1.48, 0.62, 0.48), ("FRM", 0.06, 0.78, 1.62, 0.74, 0.56), ("FRZ", -0.62, 0.88, 1.46, 0.48, 0.36)]:
        _add_square_sail(f"{prefix}1", x, s1, s2 - 0.08, w1, 0.22, sail, dark)
        _add_square_sail(f"{prefix}2", x, s2, s2 + 0.66, w2, 0.17, sail, dark)
    bc.build_pennant("Flag", Vector((-0.02, 0, 2.73)), 0.54, 0.16, flag)
    _finish("ship_frigate_blender.glb", "ship_frigate")


def build_ship_of_line():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.28, 0.17, 0.10), flag_rgb=(0.82, 0.14, 0.12))
    bc.build_hull(oak, dark, deck)
    # Sleek tucked upper gun deck matching hull curvature + gilded stern gallery & lantern!
    bc.add_box("upper_hull", (1.62, 0.72, 0.28), (-0.06, 0.0, 0.56), oak)
    bc.add_box("stern_sol", (0.70, 0.78, 0.74), (-0.88, 0.0, 0.88), oak)
    _add_stern_details(-0.88, 0.70, 0.78, 1.25, oak, dark, brass, win, has_lantern=True)
    for gz in (0.72, 1.02):
        bc.add_box(f"gold_b_{gz:.2f}", (0.04, 0.74, 0.055), (-1.225, 0.0, gz), brass)
        bc.add_box(f"win_b_{gz:.2f}", (0.04, 0.62, 0.15), (-1.228, 0.0, gz + 0.11), win)
    _add_gunports(-0.62, 0.56, 0.34, 7, None, win)
    _add_gunports(-0.64, 0.58, 0.58, 6, 0.368, win)
    bc.add_rod("bs", Vector((0.95, 0, 0.56)), Vector((1.95, 0, 1.04)), 0.040, 0.020, 8, dark)
    for nm, mx, mh in [("fore", 0.60, 2.55), ("main", -0.02, 2.98), ("miz", -0.68, 2.28)]:
        bc.add_rod(f"m_{nm}", Vector((mx, 0, 0.52)), Vector((mx, 0, mh)), 0.056, 0.024, 10, dark)
    _add_crows_nest(-0.02, 1.56, dark)
    _add_rigging([Vector((0.60, 0, 2.50)), Vector((-0.02, 0, 2.92)), Vector((-0.68, 0, 2.22))], Vector((1.92, 0, 1.02)), Vector((-1.20, 0, 1.26)), dark)
    for prefix, x, z0, h_s, w1, w2 in [("SF", 0.66, 0.88, 0.54, 0.66, 0.50), ("SM", 0.06, 0.92, 0.62, 0.80, 0.60), ("SZ", -0.62, 1.02, 0.46, 0.52, 0.38)]:
        _add_square_sail(f"{prefix}1", x, z0, z0 + h_s, w1, 0.24, sail, dark)
        _add_square_sail(f"{prefix}2", x, z0 + h_s + 0.08, z0 + h_s * 2.0 + 0.04, w2, 0.19, sail, dark)
        _add_square_sail(f"{prefix}3", x, z0 + h_s * 2.0 + 0.12, z0 + h_s * 2.75 + 0.08, w2 * 0.72, 0.13, sail, dark)
    bc.build_pennant("Flag", Vector((-0.02, 0, 2.96)), 0.60, 0.18, flag)
    _finish("ship_ship_of_line_blender.glb", "ship_ship_of_line")


def build_clipper():
    bc.clear_scene()
    oak, deck, dark, sail, flag, iron, brass, win = _rich_mats(hull_rgb=(0.22, 0.15, 0.11), sail_rgb=(0.96, 0.94, 0.86), flag_rgb=(0.14, 0.46, 0.68))
    bc.build_hull(oak, dark, deck)
    bc.add_box("stern_cl", (0.48, 0.56, 0.30), (-0.90, 0.0, 0.62), oak)
    _add_stern_details(-0.90, 0.48, 0.56, 0.77, oak, dark, brass, win, has_lantern=True)
    _add_deck_hatch(0.44, dark, oak)
    bc.add_rod("bs", Vector((0.95, 0, 0.48)), Vector((2.05, 0, 1.06)), 0.030, 0.016, 8, dark)
    # 4 tall slender raked ocean-clipper masts!
    tops = []
    for idx, (mx, mh) in enumerate([(0.68, 2.28), (0.20, 2.68), (-0.28, 2.52), (-0.74, 2.02)]):
        bc.add_rod(f"m_{idx}", Vector((mx, 0, 0.42)), Vector((mx - 0.14, 0, mh)), 0.038, 0.018, 8, dark)
        tops.append(Vector((mx - 0.14, 0, mh - 0.04)))
        _add_square_sail(f"CL{idx}1", mx + 0.04, 0.74, 1.32, 0.50 if idx in (1, 2) else 0.40, 0.19, sail, dark)
        _add_square_sail(f"CL{idx}2", mx + 0.00, 1.40, 1.92, 0.40 if idx in (1, 2) else 0.32, 0.15, sail, dark)
    _add_rigging(tops, Vector((2.02, 0, 1.05)), Vector((-1.12, 0, 0.78)), dark)
    bc.build_pennant("Flag", Vector((0.06, 0, 2.66)), 0.52, 0.14, flag)
    _finish("ship_clipper_blender.glb", "ship_clipper")


if __name__ == "__main__":
    for fn in (build_balsa, build_hansa_cog, build_dhow, build_pinaza, build_barque, build_brig, build_fluyte, build_frigate, build_ship_of_line, build_clipper):
        print(f"=== Building Bespoke Ship: {fn.__name__} ===")
        fn()
    print("[DONE] All 10 extra bespoke UW2 ships built & rendered!")
