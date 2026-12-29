"""Batch 1: 10 BESPOKE 3D Cycles-baked ports modeled 1:1 from their ACTUAL illustrations
in web/assets/art/port_landmarks/port_XXX.png (NO generic reskins!):

  001 塞维尔      port_001_seville.glb      (Giralda: ochre/terracotta, arched belfry, pinnacles, teal cupola)
  002 伊斯坦堡    port_002_istanbul.glb     (Hagia Sophia: terracotta+stone, ribbed teal dome + 4 minarets)
  009 比萨        port_009_pisa.glb         (Leaning Tower: 6-tier tilted colonnaded marble cylinder + belfry)
  013 威尼斯      port_013_venice.glb       (Doge's Palace: pink-cream diamond facade, 2-tier Gothic arcade, sage roof)
  016 雅典        port_016_athens.glb       (Parthenon: 3-step marble plinth, Doric columns, pediment, terracotta tile roof)
  018 亚力山卓    port_018_alexandria.glb   (Qaitbay Citadel: 4 round corner towers, crenellated curtain, teal dome)
  029 伦敦        port_029_london.glb       (White Tower: square stone keep, 4 corner turrets w/ slate ogee cupolas)
  033 阿母斯特丹  port_033_amsterdam.glb    (Montelbaanstoren: octagonal brick tower, gold clock face, copper onion spire)
  085 果阿        port_085.glb              (Bom Jesus: red-laterite & limestone baroque facade, rose window, rear belfry)
  097 长安        port_097.glb              (Big Wild Goose Pagoda: 7-story tapered ochre brick, white balustrade & stairs)

Usage:
  blender --background --python tools/blender_bake_batch1_bespoke.py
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
import blender_bake_regional_ports as rp
import blender_bake_iconic_ports as ip
import blender_bake_all_130_ports as ap

OUT_DIR = rp.ROOT / "web" / "assets" / "art" / "3d" / "glb"


def export_named(all_objs, out_filename: str, res: int = 1280):
    """Bake & export directly to a specified GLB filename (preserving iconic filenames cleanly)."""
    scene = bpy.context.scene
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_objs:
        if o.type == "MESH":
            o.select_set(True)
    bpy.context.view_layer.objects.active = all_objs[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = out_filename.replace(".glb", "")

    me = joined.data
    orig_uv_name = me.uv_layers[0].name
    bake_uv = me.uv_layers.new(name="BakeUV")
    me.uv_layers.active = bake_uv
    bake_uv.active_render = False

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(78), island_margin=0.0014, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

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

    img_diff = bpy.data.images.new("BD", width=res, height=res, alpha=False)
    img_diff.colorspace_settings.name = "sRGB"
    img_ao = bpy.data.images.new("BA", width=res, height=res, alpha=False)
    img_ao.colorspace_settings.name = "Non-Color"

    temp_nodes = []
    for slot in joined.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "BakeUV"
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img_diff
        nt.links.new(uvn.outputs["UV"], tn.inputs["Vector"])
        for n in nt.nodes:
            n.select = False
        tn.select = True
        nt.nodes.active = tn
        temp_nodes.append((nt, tn))

    scene.cycles.samples = 24
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 4
    scene.render.bake.use_clear = True
    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined
    bpy.ops.object.bake(type="DIFFUSE")

    for nt, tn in temp_nodes:
        tn.image = img_ao
        nt.nodes.active = tn
    scene.cycles.samples = 14
    bpy.ops.object.bake(type="AO")

    import numpy as np
    diff = np.array(img_diff.pixels[:], dtype=np.float32).reshape((res, res, 4))
    ao = np.array(img_ao.pixels[:], dtype=np.float32).reshape((res, res, 4))[:, :, 0:1]
    ao_tint = np.array([0.78, 0.74, 0.80], dtype=np.float32).reshape((1, 1, 3))
    ao_mix = ao_tint + (1.0 - ao_tint) * np.clip(ao ** 0.88, 0.0, 1.0)
    out_rgb = np.clip(diff[:, :, :3] * ao_mix, 0.0, 1.0)
    rng = np.random.default_rng(1522 + hash(out_filename) % 997)
    grain = rng.normal(0.0, 0.014, size=(res, res, 1)).astype(np.float32)
    out_rgb = np.clip(out_rgb * 0.96 + 0.032 + grain, 0.0, 1.0)

    tmp_png = rp.TEX_DIR / f"_tmp_{out_filename}.png"
    final_img = bpy.data.images.new("BF", width=res, height=res, alpha=False)
    rgba = np.ones((res, res, 4), dtype=np.float32)
    rgba[:, :, :3] = out_rgb
    final_img.pixels.foreach_set(rgba.ravel())
    final_img.filepath_raw = str(tmp_png)
    final_img.file_format = "PNG"
    final_img.save()

    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers[0].name = "UVMap"
    me.uv_layers[0].active = True
    me.uv_layers[0].active_render = True

    bmat = bpy.data.materials.new("BMat")
    bmat.use_nodes = True
    nt = bmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    loaded = bpy.data.images.load(str(tmp_png))
    loaded.colorspace_settings.name = "sRGB"
    loaded.pack()
    tex.image = loaded
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    joined.data.materials.clear()
    joined.data.materials.append(bmat)

    out_glb = OUT_DIR / out_filename
    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    if tmp_png.exists():
        tmp_png.unlink()
    print(f"[OK] {out_filename} ({out_glb.stat().st_size / 1024:.0f} KB)")


def common_mats():
    return {
        "grass": rp.make_tex_mat("Meadow", "mt_meadow_real.png", tint=(0.48, 0.50, 0.34), sat=0.72, val=0.92),
        "sand": rp.make_tex_mat("Sand", "mt_ochre_real.png", tint=(0.76, 0.68, 0.50), sat=0.58, val=0.90),
        "cobble": rp.make_tex_mat("Cobble", "mt_cobble_real.png", tint=(0.94, 0.88, 0.78), sat=0.78),
        "drystone": rp.make_tex_mat("DryStone", "mt_drystone_real.png", tint=(0.88, 0.84, 0.76), sat=0.76),
        "wood": rp.make_tex_mat("Wood", "ship_oak.png", tint=(0.74, 0.54, 0.36), sat=0.80),
        "stone": rp.make_tex_mat("Limestone", "mt_limestone_real.png", tint=(0.98, 0.92, 0.80), sat=0.70),
        "marble": rp.make_tex_mat("Marble", "mt_limestone_real.png", tint=(1.02, 0.98, 0.90), sat=0.40),
        "ochre_brick": rp.make_tex_mat("OchreBrick", "mt_limestone_real.png", tint=(0.98, 0.82, 0.56), sat=0.74),
        "red_brick": rp.make_tex_mat("RedBrick", "mt_limestone_real.png", tint=(0.94, 0.64, 0.48), sat=0.76),
        "pink_stone": rp.make_tex_mat("PinkStone", "mt_limestone_real.png", tint=(0.98, 0.80, 0.68), sat=0.62),
        "plaster": rp.make_tex_mat("Plaster", "mt_limestone_real.png", tint=(1.00, 0.96, 0.88), sat=0.54),
        "roof_red": rp.make_tex_mat("RoofRed", "mt_terracotta_real.png", tint=(0.96, 0.76, 0.64), sat=0.62, val=0.90),
        "teal": rp.make_solid_mat("TealCopper", (0.48, 0.64, 0.60)),
        "slate": rp.make_solid_mat("SlateBlue", (0.40, 0.46, 0.52)),
        "clock_face": rp.make_solid_mat("ClockFace", (0.18, 0.22, 0.26)),
        "fol": rp.make_tex_mat("Fol", "mt_olive_real.png", tint=(0.78, 0.88, 0.66), sat=0.74),
        "trim": rp.make_solid_mat("Trim", (0.34, 0.25, 0.18)),
        "glass": rp.make_solid_mat("Glass", (0.09, 0.08, 0.08)),
        "sill": rp.make_solid_mat("Sill", (0.90, 0.84, 0.74)),
        "gold": rp.make_solid_mat("Gold", (0.84, 0.68, 0.30), metallic=0.35),
        "lantern": rp.make_solid_mat("Lantern", (1.0, 0.88, 0.54)),
    }


def base_village(m, is_sand=False, houses=None, trees=None):
    ground = m["sand"] if is_sand else m["grass"]
    objs = rp.add_terrain_and_pier(ground, m["cobble"], m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])
    if houses:
        for i, (hx, hy, rz, w, d, h, flat) in enumerate(houses):
            hz = rp.hill_height(hx, hy) - 0.08
            if flat:
                objs += rp.add_flat_house(f"h{i}", (hx, hy, hz), rz, w, d, h, m["stone"], m["trim"], m["glass"], m["sill"])
            else:
                objs += rp.add_pitched_house(f"h{i}", (hx, hy, hz), rz, w, d, h, m["plaster"], m["roof_red"], m["trim"], m["glass"], corrugated=True)
    if trees:
        for i, (tx, ty, kind, sc) in enumerate(trees):
            tz = rp.hill_height(tx, ty) - 0.05
            if kind == "palm":
                objs += rp.add_palm(f"t{i}", (tx, ty, tz), sc, m["fol"], m["trim"])
            elif kind == "olive":
                objs += rp.add_olive(f"t{i}", (tx, ty, tz), sc, m["fol"], m["trim"])
            else:
                objs += rp.add_cypress(f"t{i}", (tx, ty, tz), sc, m["fol"], m["trim"])
    return objs


def build_001_seville():
    """Giralda (port_001.png): tall ochre-sandstone shaft, arched belfry gallery, 4 corner pinnacles, teal cupola + weathervane."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = common_mats()
    objs = base_village(
        m,
        houses=[(1.35, -0.5, 0.14, 1.24, 0.94, 0.82, False), (2.35, 0.45, -0.25, 1.12, 0.88, 0.76, False), (1.1, 1.35, 0.08, 1.32, 0.96, 0.88, False)],
        trees=[(-2.85, -0.2, "cypress", 2.4), (3.1, -0.1, "cypress", 2.2), (-2.3, 1.7, "olive", 0.92)],
    )
    ox, oy = -0.95, -0.35
    bz = rp.hill_height(ox, oy)
    objs.append(rp.add_box("gv_shaft", (1.62, 1.62, 4.15), (ox, oy, bz + 1.92), m["ochre_brick"]))
    # Subtle lattice pilasters
    for dx in (-0.42, 0.0, 0.42):
        objs.append(rp.add_box(f"gv_pf_{dx:.2f}", (0.10, 0.08, 2.75), (ox + dx, oy - 0.82, bz + 2.35), m["stone"]))
    ip.add_windows_on_box(objs, "gv_w", ox, oy, bz + 0.95, 1.62, 1.62, 2.55, 3, 1, m["trim"], m["glass"], m["sill"])
    # Belfry cornice & triple arched gallery
    objs.append(rp.add_box("gv_corn", (1.82, 1.82, 0.16), (ox, oy, bz + 4.05), m["stone"]))
    objs.append(rp.add_box("gv_belf", (1.54, 1.54, 0.95), (ox, oy, bz + 4.62), m["ochre_brick"]))
    ip.add_windows_on_box(objs, "gv_bw", ox, oy, bz + 4.25, 1.54, 1.54, 0.72, 1, 3, m["stone"], m["glass"], m["sill"])
    objs.append(rp.add_box("gv_para", (1.76, 1.76, 0.18), (ox, oy, bz + 5.18), m["stone"]))
    for px, py in [(-0.78, -0.78), (0.78, -0.78), (-0.78, 0.78), (0.78, 0.78)]:
        objs.append(rp.add_cyl(f"gv_pin_{px:.1f}_{py:.1f}", 0.12, 0.08, 0.56, 8, (ox + px, oy + py, bz + 5.52), m["stone"]))
        objs.append(rp.add_cyl(f"gv_pinc_{px:.1f}_{py:.1f}", 0.15, 0.02, 0.30, 8, (ox + px, oy + py, bz + 5.92), m["teal"]))
    # Upper lantern belfry + teal ribbed cupola + golden weathervane
    objs.append(rp.add_box("gv_top", (0.86, 0.86, 0.92), (ox, oy, bz + 5.72), m["ochre_brick"]))
    ip.add_windows_on_box(objs, "gv_tw", ox, oy, bz + 5.38, 0.86, 0.86, 0.65, 1, 1, m["stone"], m["glass"], m["sill"])
    rp.add_islamic_dome_assembly(objs, "gv_cup", 0.42, (ox, oy, bz + 6.18), m["teal"], m["stone"], m["glass"], m["gold"])
    export_named(objs, "port_001_seville.glb")


def build_002_istanbul():
    """Hagia Sophia (port_002.png): brick-and-stone basilica, giant ribbed teal dome, half-domes, 4 slender minarets."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = common_mats()
    objs = base_village(
        m, is_sand=True,
        houses=[(1.55, -0.45, 0.12, 1.24, 0.94, 0.82, True), (2.1, 1.15, -0.18, 1.32, 0.98, 0.92, True)],
        trees=[(-3.0, -0.2, "cypress", 2.3), (3.1, 0.2, "palm", 1.85), (1.8, -1.2, "palm", 1.7)],
    )
    ox, oy = -0.82, -0.22
    bz = rp.hill_height(ox, oy)
    objs.append(rp.add_box("hs_low", (2.88, 2.52, 1.45), (ox, oy, bz + 0.62), m["stone"]))
    objs.append(rp.add_box("hs_mid", (2.28, 2.04, 1.12), (ox, oy, bz + 1.85), m["red_brick"]))
    ip.add_windows_on_box(objs, "hs_w1", ox, oy, bz + 0.35, 2.88, 2.52, 0.95, 1, 3, m["stone"], m["glass"], m["sill"])
    ip.add_windows_on_box(objs, "hs_w2", ox, oy, bz + 1.42, 2.28, 2.04, 0.86, 1, 3, m["stone"], m["glass"], m["sill"])
    # Half domes flanking central dome
    objs.append(rp.add_dome("hs_hd1", 0.68, (ox - 0.95, oy, bz + 2.25), m["teal"], stretch_z=0.72, segs=12))
    objs.append(rp.add_dome("hs_hd2", 0.68, (ox + 0.95, oy, bz + 2.25), m["teal"], stretch_z=0.72, segs=12))
    rp.add_islamic_dome_assembly(objs, "hs_main", 1.02, (ox, oy, bz + 2.38), m["teal"], m["stone"], m["glass"], m["gold"])
    # 4 iconic slender Ottoman minarets with balcony rings & dark teal spires
    for mx, my in [(-2.35, -1.48), (0.72, -1.48), (-2.35, 1.05), (0.72, 1.05)]:
        objs.append(rp.add_cyl(f"mn_b_{mx:.1f}_{my:.1f}", 0.28, 0.24, 1.25, 10, (mx, my, bz + 0.55), m["stone"]))
        objs.append(rp.add_cyl(f"mn_s_{mx:.1f}_{my:.1f}", 0.20, 0.16, 4.15, 12, (mx, my, bz + 2.85), m["stone"]))
        objs.append(rp.add_cyl(f"mn_r1_{mx:.1f}_{my:.1f}", 0.28, 0.28, 0.14, 12, (mx, my, bz + 3.45), m["sill"]))
        objs.append(rp.add_cyl(f"mn_r2_{mx:.1f}_{my:.1f}", 0.26, 0.26, 0.14, 12, (mx, my, bz + 4.45), m["sill"]))
        objs.append(rp.add_cyl(f"mn_c_{mx:.1f}_{my:.1f}", 0.18, 0.02, 1.05, 12, (mx, my, bz + 5.42), m["slate"]))
        objs.append(rp.add_cyl(f"mn_f_{mx:.1f}_{my:.1f}", 0.025, 0.008, 0.42, 8, (mx, my, bz + 6.08), m["gold"]))
    export_named(objs, "port_002_istanbul.glb")


def build_009_pisa():
    """Leaning Tower of Pisa (port_009.png): tilted 6-tier cream marble cylinder with arched colonnades & bell chamber."""
    rp.clear_scene()
    rp.setup_cycles()
    m = common_mats()
    objs = base_village(
        m,
        houses=[(1.32, -0.5, 0.14, 1.28, 0.94, 0.84, False), (2.32, 0.55, -0.22, 1.15, 0.88, 0.78, False), (0.95, 1.55, 0.08, 1.38, 0.98, 0.90, False)],
        trees=[(-2.9, -0.1, "cypress", 2.5), (-2.6, 1.4, "cypress", 2.3), (3.1, 0.0, "cypress", 2.2)],
    )
    ox, oy = -0.95, -0.35
    bz = rp.hill_height(ox, oy)
    tilt = (0.0, math.radians(7.2), 0.0)
    objs.append(rp.add_cyl("ps_base", 0.92, 0.88, 0.92, 16, (ox, oy, bz + 0.42), m["marble"], rot=tilt))
    objs.append(rp.add_box("ps_door", (0.28, 0.12, 0.48), (ox, oy - 0.88, bz + 0.28), m["glass"], bevel_w=0.01))
    for ti in range(6):
        s_off = (ti + 1) * 0.105
        tz = bz + 0.90 + ti * 0.74
        objs.append(rp.add_cyl(f"ps_c{ti}", 0.74 - ti * 0.012, 0.72 - ti * 0.012, 0.62, 16, (ox + s_off, oy, tz + 0.28), m["marble"], rot=tilt))
        # Dark recessed colonnade arcade ring
        for ai in range(10):
            ang = ai * (math.pi * 2.0 / 10.0)
            ax = ox + s_off + math.cos(ang) * (0.74 - ti * 0.012)
            ay = oy + math.sin(ang) * (0.74 - ti * 0.012)
            objs.append(rp.add_box(f"pa_{ti}_{ai}", (0.06, 0.16, 0.36), (ax, ay, tz + 0.28), m["glass"], rot=(0, math.radians(7.2), ang), bevel_w=0.004))
        objs.append(rp.add_cyl(f"ps_r{ti}", 0.82 - ti * 0.012, 0.82 - ti * 0.012, 0.10, 16, (ox + s_off + 0.03, oy, tz + 0.62), m["sill"], rot=tilt))
    top_x = ox + 7 * 0.105
    top_z = bz + 0.90 + 6 * 0.74
    objs.append(rp.add_cyl("ps_belf", 0.50, 0.48, 0.78, 12, (top_x, oy, top_z + 0.38), m["marble"], rot=tilt))
    for ai in range(6):
        ang = ai * (math.pi * 2.0 / 6.0)
        objs.append(rp.add_box(f"pbf_{ai}", (0.08, 0.18, 0.44), (top_x + math.cos(ang) * 0.49, oy + math.sin(ang) * 0.49, top_z + 0.36), m["glass"], rot=(0, math.radians(7.2), ang), bevel_w=0.004))
    objs.append(rp.add_cyl("ps_cap", 0.58, 0.58, 0.10, 14, (top_x + 0.04, oy, top_z + 0.80), m["sill"], rot=tilt))
    export_named(objs, "port_009_pisa.glb")


def build_013_venice():
    """Doge's Palace (port_013.png): pink-cream diamond facade, 2-tier Gothic arcades, pointed windows, roof cresting, sage-teal roof."""
    rp.clear_scene()
    rp.setup_cycles()
    m = common_mats()
    objs = base_village(
        m,
        houses=[(2.15, -0.35, -0.18, 1.18, 0.92, 0.80, False), (1.85, 1.35, 0.14, 1.28, 0.96, 0.86, False)],
        trees=[(-3.15, -0.2, "cypress", 2.2), (3.15, 0.1, "cypress", 2.3)],
    )
    ox, oy = -0.55, -0.25
    bz = rp.hill_height(ox, oy)
    # Two-tier recessed ground & upper Gothic colonnade arcade
    objs.append(rp.add_box("vn_core", (3.25, 2.05, 1.48), (ox, oy, bz + 0.72), m["glass"]))
    for xi in range(7):
        px = ox - 1.55 + xi * 0.515
        objs.append(rp.add_cyl(f"vc_f{xi}", 0.085, 0.085, 1.42, 8, (px, oy - 1.06, bz + 0.70), m["marble"]))
        objs.append(rp.add_cyl(f"vc_b{xi}", 0.085, 0.085, 1.42, 8, (px, oy + 1.06, bz + 0.70), m["marble"]))
    for yi in range(4):
        py = oy - 0.95 + yi * 0.63
        objs.append(rp.add_cyl(f"vc_l{yi}", 0.085, 0.085, 1.42, 8, (ox - 1.66, py, bz + 0.70), m["marble"]))
        objs.append(rp.add_cyl(f"vc_r{yi}", 0.085, 0.085, 1.42, 8, (ox + 1.66, py, bz + 0.70), m["marble"]))
    objs.append(rp.add_box("vn_belt1", (3.48, 2.28, 0.16), (ox, oy, bz + 0.76), m["marble"]))
    objs.append(rp.add_box("vn_belt2", (3.52, 2.32, 0.22), (ox, oy, bz + 1.48), m["marble"]))
    # Famous pink-cream upper story with pointed Gothic windows
    objs.append(rp.add_box("vn_upper", (3.42, 2.22, 1.52), (ox, oy, bz + 2.28), m["pink_stone"]))
    ip.add_windows_on_box(objs, "vn_uw", ox, oy, bz + 1.72, 3.42, 2.22, 1.05, 1, 5, m["marble"], m["glass"], m["sill"])
    # Ornate white marble crenellated roof cresting
    objs.append(rp.add_box("vn_corn", (3.56, 2.36, 0.16), (ox, oy, bz + 3.08), m["marble"]))
    for ci in range(9):
        cx = ox - 1.52 + ci * 0.38
        objs.append(rp.add_box(f"vn_cf_{ci}", (0.14, 0.10, 0.34), (cx, oy - 1.12, bz + 3.28), m["marble"]))
        objs.append(rp.add_box(f"vn_cb_{ci}", (0.14, 0.10, 0.34), (cx, oy + 1.12, bz + 3.28), m["marble"]))
    # Muted sage-teal hipped palace roof
    objs.append(rp.add_box("vn_roof", (3.22, 2.02, 0.42), (ox, oy, bz + 3.34), m["teal"]))
    # Central decorative pediment balcony
    objs.append(rp.add_box("vn_balc", (0.86, 0.34, 1.15), (ox, oy - 1.18, bz + 2.45), m["marble"]))
    objs.append(rp.add_box("vn_bw", (0.38, 0.10, 0.72), (ox, oy - 1.36, bz + 2.35), m["glass"]))
    export_named(objs, "port_013_venice.glb")


def build_016_athens():
    """Parthenon (port_016.png): 3-stepped marble stylobate, Doric peristyle columns, pediment & 3D terracotta roof."""
    rp.clear_scene()
    rp.setup_cycles()
    m = common_mats()
    objs = base_village(
        m,
        houses=[(1.75, -0.55, 0.14, 1.24, 0.92, 0.80, False), (1.95, 1.25, -0.22, 1.18, 0.90, 0.78, False)],
        trees=[(-3.1, -0.2, "cypress", 2.4), (3.1, 0.1, "olive", 0.96), (-2.3, 1.75, "olive", 0.92)],
    )
    ox, oy = -0.82, -0.25
    bz = rp.hill_height(ox, oy)
    for si in range(3):
        objs.append(rp.add_box(f"pt_s{si}", (3.35 - si * 0.22, 2.25 - si * 0.18, 0.22), (ox, oy, bz + 0.12 + si * 0.22), m["marble"]))
    z0 = bz + 0.76
    objs.append(rp.add_box("pt_cella", (2.15, 1.12, 1.48), (ox, oy, z0 + 0.74), m["glass"]))
    # Peristyle Doric columns (6 front/back × 8 sides)
    for ci in range(6):
        cx = ox - 1.28 + ci * 0.512
        objs.append(rp.add_cyl(f"pcf_{ci}", 0.13, 0.10, 1.56, 12, (cx, oy - 0.82, z0 + 0.78), m["marble"]))
        objs.append(rp.add_cyl(f"pcb_{ci}", 0.13, 0.10, 1.56, 12, (cx, oy + 0.82, z0 + 0.78), m["marble"]))
    for si in range(1, 3):
        cy = oy - 0.82 + si * 0.54
        objs.append(rp.add_cyl(f"pcl_{si}", 0.13, 0.10, 1.56, 12, (ox - 1.28, cy, z0 + 0.78), m["marble"]))
        objs.append(rp.add_cyl(f"pcr_{si}", 0.13, 0.10, 1.56, 12, (ox + 1.28, cy, z0 + 0.78), m["marble"]))
    objs.append(rp.add_box("pt_ent", (2.96, 1.98, 0.36), (ox, oy, z0 + 1.72), m["marble"]))
    # Terracotta pitched temple roof (4-course stepped barrel tiles!)
    objs += rp.add_pitched_house("pt_rf", (ox, oy, z0 + 1.80), 0.0, 2.75, 1.78, 0.12, m["marble"], m["roof_red"], m["marble"], m["glass"], corrugated=True)
    export_named(objs, "port_016_athens.glb")


def build_018_alexandria():
    """Citadel of Qaitbay (port_018.png): square crenellated limestone fortress, 4 round drum towers, inner courtyard & ribbed teal dome."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    m = common_mats()
    objs = base_village(
        m, is_sand=True,
        houses=[(1.95, -0.35, 0.14, 1.18, 0.90, 0.80, True), (1.85, 1.35, -0.18, 1.26, 0.96, 0.86, True)],
        trees=[(-3.1, -0.1, "palm", 1.85), (3.1, 0.2, "palm", 1.95)],
    )
    ox, oy = -0.82, -0.25
    bz = rp.hill_height(ox, oy)
    # Square crenellated curtain wall
    objs.append(rp.add_box("qb_wall", (2.82, 2.62, 1.65), (ox, oy, bz + 0.75), m["stone"]))
    objs.append(rp.add_box("qb_door", (0.48, 0.16, 0.78), (ox, oy - 1.34, bz + 0.42), m["glass"]))
    for ci in range(6):
        mx = ox - 1.15 + ci * 0.46
        objs.append(rp.add_box(f"qm_f{ci}", (0.20, 0.16, 0.24), (mx, oy - 1.28, bz + 1.68), m["stone"]))
        objs.append(rp.add_box(f"qm_b{ci}", (0.20, 0.16, 0.24), (mx, oy + 1.28, bz + 1.68), m["stone"]))
    # 4 iconic round corner drum towers with crenellated crowns
    for tx, ty in [(-2.22, -1.52), (0.58, -1.52), (-2.22, 1.02), (0.58, 1.02)]:
        objs.append(rp.add_cyl(f"qt_{tx:.1f}_{ty:.1f}", 0.48, 0.44, 2.25, 12, (tx, ty, bz + 1.08), m["stone"]))
        objs.append(rp.add_cyl(f"qtc_{tx:.1f}_{ty:.1f}", 0.54, 0.54, 0.22, 12, (tx, ty, bz + 2.24), m["stone"]))
        objs.append(rp.add_box(f"qts_{tx:.1f}_{ty:.1f}", (0.08, 0.12, 0.32), (tx, ty - 0.46, bz + 1.35), m["glass"]))
    # Inner domed prayer hall with ribbed teal dome & golden crescent finial
    objs.append(rp.add_box("qb_in", (1.68, 1.48, 0.92), (ox, oy, bz + 1.88), m["stone"]))
    ip.add_windows_on_box(objs, "qb_iw", ox, oy, bz + 1.65, 1.68, 1.48, 0.55, 1, 2, m["trim"], m["glass"], m["sill"])
    rp.add_islamic_dome_assembly(objs, "qb_dome", 0.66, (ox, oy, bz + 2.34), m["teal"], m["stone"], m["glass"], m["gold"])
    export_named(objs, "port_018_alexandria.glb")


def build_029_london():
    """White Tower (port_029.png): square Norman stone keep, 4 square corner turrets w/ slate ogee cupolas & gold vanes."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = common_mats()
    objs = base_village(
        m,
        houses=[(1.45, -0.5, 0.14, 1.24, 0.94, 0.88, False), (2.32, 0.65, -0.22, 1.14, 0.88, 0.82, False), (1.05, 1.55, 0.08, 1.34, 0.96, 0.92, False)],
        trees=[(-3.0, -0.2, "cypress", 2.5), (3.1, 0.0, "cypress", 2.3), (-2.3, 1.75, "olive", 0.92)],
    )
    ox, oy = -0.88, -0.32
    bz = rp.hill_height(ox, oy)
    objs.append(rp.add_box("wt_keep", (2.28, 2.08, 3.05), (ox, oy, bz + 1.45), m["marble"]))
    objs.append(rp.add_box("wt_roof", (2.08, 1.88, 0.14), (ox, oy, bz + 3.02), m["slate"]))
    ip.add_windows_on_box(objs, "wt_w", ox, oy, bz + 0.65, 2.28, 2.08, 2.05, 2, 3, m["sill"], m["glass"], m["sill"])
    objs.append(rp.add_box("wt_door", (0.38, 0.12, 0.62), (ox, oy - 1.06, bz + 0.42), m["glass"]))
    for ci in range(5):
        mx = ox - 0.88 + ci * 0.44
        objs.append(rp.add_box(f"wm_f{ci}", (0.20, 0.16, 0.28), (mx, oy - 1.02, bz + 3.16), m["marble"]))
        objs.append(rp.add_box(f"wm_b{ci}", (0.20, 0.16, 0.28), (mx, oy + 1.02, bz + 3.16), m["marble"]))
    # 4 corner square turrets topped with iconic slate ogee cupolas & golden weathervanes!
    for tx, ty in [(ox - 1.12, oy - 1.02), (ox + 1.12, oy - 1.02), (ox - 1.12, oy + 1.02), (ox + 1.12, oy + 1.02)]:
        objs.append(rp.add_box(f"wtt_{tx:.1f}_{ty:.1f}", (0.58, 0.58, 3.85), (tx, ty, bz + 1.88), m["marble"]))
        ip.add_windows_on_box(objs, f"wtw_{tx:.1f}_{ty:.1f}", tx, ty, bz + 2.45, 0.58, 0.58, 1.05, 2, 1, m["sill"], m["glass"], m["sill"])
        objs.append(rp.add_dome(f"wtc_{tx:.1f}_{ty:.1f}", 0.36, (tx, ty, bz + 3.86), m["slate"], stretch_z=1.18, segs=12))
        objs.append(rp.add_cyl(f"wtf_{tx:.1f}_{ty:.1f}", 0.03, 0.01, 0.55, 8, (tx, ty, bz + 4.55), m["gold"]))
    export_named(objs, "port_029_london.glb")


def build_033_amsterdam():
    """Montelbaanstoren (port_033.png): octagonal red-brick Dutch clock tower, stone base, flanked wings, clock face, copper onion spire."""
    rp.clear_scene()
    rp.setup_cycles(sun_col=(0.94, 0.95, 1.0), sky_col=(0.60, 0.68, 0.78))
    m = common_mats()
    objs = base_village(
        m,
        houses=[(1.38, -0.5, 0.14, 1.24, 0.94, 0.92, False), (2.32, 0.55, -0.22, 1.14, 0.88, 0.86, False), (0.98, 1.55, 0.08, 1.32, 0.96, 0.96, False)],
        trees=[(-3.0, -0.2, "cypress", 2.4), (3.1, 0.0, "cypress", 2.3)],
    )
    ox, oy = -0.92, -0.32
    bz = rp.hill_height(ox, oy)
    # Stone base + flanking gabled side wings
    objs.append(rp.add_cyl("am_base", 1.12, 1.08, 0.92, 8, (ox, oy, bz + 0.42), m["stone"]))
    objs.append(rp.add_box("am_wl", (0.95, 1.18, 1.65), (ox - 0.95, oy + 0.12, bz + 0.82), m["red_brick"]))
    objs.append(rp.add_box("am_wr", (0.95, 1.18, 1.65), (ox + 0.95, oy + 0.12, bz + 0.82), m["red_brick"]))
    objs.append(rp.add_box("am_rl", (0.98, 1.24, 0.28), (ox - 0.95, oy + 0.12, bz + 1.72), m["slate"]))
    objs.append(rp.add_box("am_rr", (0.98, 1.24, 0.28), (ox + 0.95, oy + 0.12, bz + 1.72), m["slate"]))
    # Tall octagonal terracotta-brick shaft
    objs.append(rp.add_cyl("am_shaft", 0.98, 0.92, 3.35, 8, (ox, oy, bz + 2.45), m["red_brick"]))
    for ai in range(8):
        ang = ai * (math.pi * 2.0 / 8.0)
        objs.append(rp.add_box(f"aw_{ai}", (0.06, 0.18, 0.34), (ox + math.cos(ang) * 0.96, oy + math.sin(ang) * 0.96, bz + 2.95), m["glass"], rot=(0, 0, ang), bevel_w=0.004))
    # Square ornate clock stage with dark blue/gold clock faces!
    objs.append(rp.add_box("am_corn", (1.68, 1.68, 0.18), (ox, oy, bz + 4.18), m["marble"]))
    objs.append(rp.add_box("am_clk", (1.36, 1.36, 0.92), (ox, oy, bz + 4.72), m["marble"]))
    for rot_z, dx, dy in [(0, 0, -0.70), (0, 0, 0.70), (math.pi * 0.5, -0.70, 0), (math.pi * 0.5, 0.70, 0)]:
        objs.append(rp.add_box(f"cf_{dx:.1f}_{dy:.1f}", (0.62, 0.08, 0.62), (ox + dx, oy + dy, bz + 4.72), m["clock_face"], rot=(0, 0, rot_z)))
        objs.append(rp.add_box(f"ch_{dx:.1f}_{dy:.1f}", (0.08, 0.10, 0.28), (ox + dx, oy + dy, bz + 4.82), m["gold"], rot=(0, 0, rot_z)))
    # Open lantern belfry + iconic copper onion spire + golden weathervane
    objs.append(rp.add_cyl("am_belf", 0.52, 0.48, 0.72, 8, (ox, oy, bz + 5.52), m["marble"]))
    objs.append(rp.add_dome("am_onion", 0.54, (ox, oy, bz + 5.88), m["teal"], stretch_z=1.35, segs=12))
    objs.append(rp.add_cyl("am_spire", 0.08, 0.015, 0.85, 8, (ox, oy, bz + 6.95), m["teal"]))
    objs.append(rp.add_cyl("am_vane", 0.03, 0.01, 0.42, 8, (ox, oy, bz + 7.55), m["gold"]))
    export_named(objs, "port_033_amsterdam.glb")


def build_085_goa():
    """Basilica of Bom Jesus (port_085.png): Portuguese baroque laterite-red & limestone cathedral, rose window, scrolls, rear belfry."""
    rp.clear_scene()
    rp.setup_cycles()
    m = common_mats()
    objs = base_village(
        m,
        houses=[(2.15, -0.45, -0.18, 1.18, 0.90, 0.78, False), (1.95, 1.35, 0.12, 1.26, 0.94, 0.84, False)],
        trees=[(-3.1, -0.2, "palm", 1.95), (3.1, 0.1, "palm", 1.85), (-2.3, 1.7, "olive", 0.95)],
    )
    ox, oy = -0.68, -0.15
    bz = rp.hill_height(ox, oy)
    # Long vaulted cathedral nave + terracotta 4-course barrel-tile roof
    objs.append(rp.add_box("gj_nave", (2.15, 3.05, 1.95), (ox, oy + 0.35, bz + 0.95), m["plaster"]))
    ip.add_windows_on_box(objs, "gj_nw", ox, oy + 0.35, bz + 0.45, 2.15, 3.05, 1.25, 1, 3, m["red_brick"], m["glass"], m["sill"])
    # Side buttresses
    for by in (-0.45, 0.35, 1.15):
        objs.append(rp.add_box(f"gb_l_{by:.1f}", (0.34, 0.24, 1.45), (ox - 1.18, oy + by, bz + 0.72), m["red_brick"]))
        objs.append(rp.add_box(f"gb_r_{by:.1f}", (0.34, 0.24, 1.45), (ox + 1.18, oy + by, bz + 0.72), m["red_brick"]))
    objs += rp.add_pitched_house("gj_rf", (ox, oy + 0.35, bz + 1.92), math.pi * 0.5, 2.95, 2.05, 0.08, m["plaster"], m["roof_red"], m["red_brick"], m["glass"], corrugated=True)
    # Iconic 3-story baroque front facade (red laterite pilasters + limestone bays + rose window + gable pediment!)
    fy = oy - 1.18
    objs.append(rp.add_box("gj_fac", (2.35, 0.42, 3.05), (ox, fy, bz + 1.48), m["marble"]))
    for px in (-1.06, -0.44, 0.44, 1.06):
        objs.append(rp.add_box(f"gj_pil_{px:.1f}", (0.24, 0.52, 3.12), (ox + px, fy, bz + 1.50), m["red_brick"]))
    # Front doors + rose window
    objs.append(rp.add_box("gj_door_c", (0.52, 0.14, 0.92), (ox, fy - 0.24, bz + 0.52), m["glass"]))
    for dx in (-0.75, 0.75):
        objs.append(rp.add_box(f"gj_door_{dx:.1f}", (0.28, 0.12, 0.68), (ox + dx, fy - 0.24, bz + 0.42), m["glass"]))
        objs.append(rp.add_box(f"gj_w2_{dx:.1f}", (0.24, 0.12, 0.48), (ox + dx, fy - 0.24, bz + 1.65), m["glass"]))
    objs.append(rp.add_cyl("gj_rose", 0.32, 0.32, 0.14, 12, (ox, fy - 0.24, bz + 1.72), m["glass"], rot=(math.pi * 0.5, 0, 0)))
    # Top baroque triangular pediment gable + golden cross
    objs.append(rp.add_box("gj_gt", (1.28, 0.40, 0.98), (ox, fy, bz + 3.45), m["marble"]))
    objs.append(rp.add_cyl("gj_ped", 0.88, 0.04, 0.78, 4, (ox, fy, bz + 4.28), m["red_brick"], rot=(0, 0, math.pi / 4)))
    objs.append(rp.add_cyl("gj_cross_v", 0.04, 0.03, 0.58, 6, (ox, fy, bz + 4.92), m["gold"]))
    objs.append(rp.add_box("gj_cross_h", (0.34, 0.05, 0.06), (ox, fy, bz + 5.02), m["gold"]))
    # Rear domes belfry tower
    objs.append(rp.add_box("gj_bt", (0.96, 0.96, 3.65), (ox - 0.78, oy + 1.55, bz + 1.82), m["marble"]))
    ip.add_windows_on_box(objs, "gj_btw", ox - 0.78, oy + 1.55, bz + 2.55, 0.96, 0.96, 0.75, 1, 1, m["red_brick"], m["glass"], m["sill"])
    objs.append(rp.add_dome("gj_btc", 0.48, (ox - 0.78, oy + 1.55, bz + 3.68), m["roof_red"], stretch_z=0.95, segs=12))
    export_named(objs, "port_085.glb")


def build_097_changan():
    """Big Wild Goose Pagoda (port_097.png): 7-story tapered warm ochre-brick square pagoda, white stone balustrade terrace & stairs, gourd finial."""
    rp.clear_scene()
    rp.setup_cycles()
    m = common_mats()
    objs = base_village(
        m,
        houses=[(1.65, -0.55, 0.12, 1.24, 0.92, 0.78, False), (2.25, 0.85, -0.18, 1.18, 0.90, 0.76, False)],
        trees=[(-3.1, -0.2, "cypress", 2.2), (3.1, 0.2, "cypress", 2.3), (-2.3, 1.75, "olive", 0.92)],
    )
    ox, oy = -0.85, -0.25
    bz = rp.hill_height(ox, oy)
    # White stone balustrade terrace + central front staircase!
    objs.append(rp.add_box("dy_ter", (3.05, 2.85, 0.65), (ox, oy, bz + 0.30), m["marble"]))
    for si in range(4):
        objs.append(rp.add_box(f"dy_st{si}", (0.86, 0.26, 0.18), (ox, oy - 1.52 - si * 0.22, bz + 0.56 - si * 0.15), m["marble"]))
    # Balustrade posts around terrace
    for px in (-1.46, -0.82, -0.46, 0.46, 0.82, 1.46):
        objs.append(rp.add_box(f"dy_pf_{px:.1f}", (0.14, 0.14, 0.38), (ox + px, oy - 1.38, bz + 0.82), m["marble"]))
        objs.append(rp.add_box(f"dy_pb_{px:.1f}", (0.14, 0.14, 0.38), (ox + px, oy + 1.38, bz + 0.82), m["marble"]))
    # EXACT 7 tapered warm ochre-brick stories with projecting stepped brick eaves & arched openings!
    y_cur = bz + 0.64
    for ti in range(7):
        s = 1.0 - ti * 0.092
        w_t = 1.98 * s
        h_t = 0.86 if ti == 0 else (0.72 - ti * 0.025)
        objs.append(rp.add_box(f"dy_b{ti}", (w_t, w_t, h_t), (ox, oy, y_cur + h_t * 0.5), m["ochre_brick"]))
        # Centered dark arched doorway (ground floor) / arched window (floors 2..7) on ALL 4 faces!
        ww = 0.34 if ti == 0 else 0.22 * (1.0 - ti * 0.04)
        wh = 0.56 if ti == 0 else 0.34 * (1.0 - ti * 0.04)
        wz = y_cur + (0.28 if ti == 0 else h_t * 0.48)
        objs.append(rp.add_box(f"dy_wf{ti}", (ww, 0.08, wh), (ox, oy - w_t * 0.50 - 0.01, wz), m["glass"], bevel_w=0.01))
        objs.append(rp.add_box(f"dy_wb{ti}", (ww, 0.08, wh), (ox, oy + w_t * 0.50 + 0.01, wz), m["glass"], bevel_w=0.01))
        objs.append(rp.add_box(f"dy_wl{ti}", (0.08, ww, wh), (ox - w_t * 0.50 - 0.01, oy, wz), m["glass"], bevel_w=0.01))
        objs.append(rp.add_box(f"dy_wr{ti}", (0.08, ww, wh), (ox + w_t * 0.50 + 0.01, oy, wz), m["glass"], bevel_w=0.01))
        # Subtle warm red doorway frame on ground floor matching port_097.png!
        if ti == 0:
            objs.append(rp.add_box("dy_df", (0.50, 0.12, 0.66), (ox, oy - w_t * 0.50, wz + 0.03), m["red_brick"]))
        # Projecting layered warm brick eave cornice
        objs.append(rp.add_box(f"dy_e{ti}", (w_t + 0.34, w_t + 0.34, 0.11), (ox, oy, y_cur + h_t + 0.04), m["stone"]))
        objs.append(rp.add_box(f"dy_e2{ti}", (w_t + 0.18, w_t + 0.18, 0.07), (ox, oy, y_cur + h_t - 0.03), m["ochre_brick"]))
        y_cur += h_t + 0.09
    # Pyramidal warm-brick cap roof + golden gourd finial!
    objs.append(rp.add_cyl("dy_cap", 0.66, 0.16, 0.48, 4, (ox, oy, y_cur + 0.24), m["stone"], rot=(0, 0, math.pi / 4)))
    objs.append(rp.add_dome("dy_g1", 0.16, (ox, oy, y_cur + 0.48), m["gold"], stretch_z=1.1, segs=10))
    objs.append(rp.add_dome("dy_g2", 0.10, (ox, oy, y_cur + 0.72), m["gold"], stretch_z=1.25, segs=10))
    export_named(objs, "port_097.glb")


if __name__ == "__main__":
    builders = [
        build_001_seville,
        build_002_istanbul,
        build_009_pisa,
        build_013_venice,
        build_016_athens,
        build_018_alexandria,
        build_029_london,
        build_033_amsterdam,
        build_085_goa,
        build_097_changan,
    ]
    for fn in builders:
        print(f"=== Bespoke Batch 1: {fn.__name__} ===")
        fn()
    print("[DONE] All 10 bespoke Batch 1 ports baked!")
