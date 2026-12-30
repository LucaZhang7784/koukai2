"""7 TRUE-TO-LIFE SCULPTED World Wonder Landmarks for the 3D Sailing Map (>=45k tris + 2K GI + Soft Sepia Ink!):
  landmark_pyramids      — Great Pyramids of Giza + Sculpted Great Sphinx FACING SOUTH (-Y)!
  landmark_stonehenge    — Stonehenge organic weathered megalith ring (broken circle, fallen stones, trilithon horseshoe)
  landmark_moai          — Easter Island organic sculpted Moai statues on coastal ahu (real nose/brow/shoulders/ears!)
  landmark_chichen_itza  — Chichén Itzá 9-tier battered Mayan pyramid w/ flush sloped stairways & 3-bay temple
  landmark_angkor        — Angkor Wat 3-level Khmer gallery complex w/ 5 curved lotus-bud prang towers
  landmark_taj_mahal     — Taj Mahal chamfered white marble mausoleum, true onion dome, 4 chhatris, 4 balustraded minarets & pool!
  landmark_abu_simbel    — Abu Simbel natural sandstone cliff w/ battered facade, cavetto cornice & 4 sculpted colossal Ramesses statues!

Usage:
  blender --background --python tools/blender_bake_world_landmarks.py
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
import blender_bake_lisbon_diorama as lb
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _make_gouache_mat(name: str, col_a, col_b, scale=1.4, detail=5.0):
    """Smooth matte watercolor/gouache procedural wash (NO low-poly faceted diamond triangles!)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (col_a[0], col_a[1], col_a[2], 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (col_b[0], col_b[1], col_b[2], 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _wonder_scene(ground_theme="meadow"):
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = h2._mats()
    if ground_theme == "desert":
        m["ground"] = _make_gouache_mat("WonderGround", (0.68, 0.56, 0.36), (0.86, 0.74, 0.50), scale=1.35, detail=5.0)
    elif ground_theme == "jungle":
        m["ground"] = _make_gouache_mat("WonderGround", (0.24, 0.31, 0.16), (0.40, 0.45, 0.22), scale=1.5, detail=5.0)
    else:
        m["ground"] = _make_gouache_mat("WonderGround", (0.30, 0.36, 0.18), (0.48, 0.50, 0.26), scale=1.4, detail=5.0)
    m["sand_stone"] = lb.make_tex_mat("SandStone", "mt_limestone_real.png", tint=(0.98, 0.86, 0.64), roughness=1.0, nrm_str=0.0, sat=0.66, val=0.96)
    m["sand_smooth"] = _make_gouache_mat("SandSmooth", (0.66, 0.53, 0.34), (0.83, 0.69, 0.47), scale=2.2, detail=6.0)
    m["cliff_rock"] = _make_gouache_mat("CliffRock", (0.58, 0.44, 0.28), (0.76, 0.60, 0.39), scale=2.6, detail=7.0)
    m["moss_stone"] = lb.make_tex_mat("MossStone", "mt_limestone_real.png", tint=(0.66, 0.68, 0.62), roughness=1.0, nrm_str=0.0, sat=0.26, val=0.80)
    m["volc_stone"] = _make_gouache_mat("VolcStone", (0.38, 0.36, 0.34), (0.56, 0.53, 0.49), scale=3.2, detail=6.0)
    m["pool"] = lb.make_solid_mat("PoolWater", (0.28, 0.54, 0.64), roughness=0.22)
    m["iwan_dark"] = lb.make_solid_mat("IwanDark", (0.14, 0.13, 0.16), roughness=0.95)

    bm = bmesh.new()
    nx, ny = 42, 42
    x0, x1, y0, y1 = -4.6, 4.6, -4.2, 4.2
    verts = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * (j / ny)
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * (i / nx)
            d = math.hypot(x * 0.9, y)
            z = max(0.0, 0.24 * math.exp(-d * d * 0.14))
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    uv = bm.loops.layers.uv.verify()
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x * 0.42, lp.vert.co.y * 0.42)
    mesh = bpy.data.meshes.new("wonder_ground_m")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.uv_layers) > 0:
        mesh.uv_layers[0].name = "UVMap"
    g = bpy.data.objects.new("wonder_ground", mesh)
    bpy.context.collection.objects.link(g)
    g.data.materials.append(m["ground"])
    sub = g.modifiers.new("Sub", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.context.view_layer.objects.active = g
    bpy.ops.object.modifier_apply(modifier="Sub")
    return [g], m


def _sculpted_sphere(name, loc, scale, mat, segs=24, rings=14, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    for p in o.data.polygons:
        p.use_smooth = smooth
    o.data.materials.append(mat)
    lb.box_uv(o, 0.72)
    return o


def _add_pyramid(name, size, height, loc, mat):
    return lb.add_cyl(name, size * 0.7071, 0.03, height, 4, (loc[0], loc[1], loc[2] + height * 0.5), mat, rot=(0, 0, math.pi / 4))


def _add_lathe_profile(name, profile_rz, segs, loc, mat, smooth=True):
    """Build a crisp, organically curved rotational solid (onion dome, lotus prang, etc.) from (r, z) list."""
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        ring = []
        for si in range(segs):
            ang = si * (2 * math.pi / segs)
            ring.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
            f.smooth = smooth
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    lb.box_uv(o, 0.75)
    return o


def build_pyramids():
    """Giza: Khufu, Khafre (pale limestone cap), Menkaure + TRUE SCULPTED Great Sphinx FACING SOUTH (-Y)!"""
    objs, m = _wonder_scene(ground_theme="desert")
    # Real Giza diagonal layout
    objs.append(_add_pyramid("khufu", 2.95, 2.38, (-1.05, 1.05, 0.14), m["sand_stone"]))
    objs.append(_add_pyramid("khafre", 2.38, 2.02, (0.95, 0.15, 0.12), m["sand_stone"]))
    objs.append(_add_pyramid("cap_k", 0.62, 0.52, (0.95, 0.15, 1.62), m["white_wall"]))
    objs.append(_add_pyramid("menk", 1.28, 1.04, (2.25, -0.95, 0.08), m["sand_stone"]))

    # Sculpted Great Sphinx reclining & FACING SOUTH (-Y)!
    sx, sy, sz = -0.78, -1.65, 0.12
    # Organic curved lion torso (haunches -> narrow waist -> broad chest)
    objs.append(_sculpted_sphere("sp_haunch", (sx, sy + 0.56, sz + 0.28), (0.34, 0.42, 0.28), m["sand_smooth"]))
    objs.append(_sculpted_sphere("sp_body", (sx, sy + 0.12, sz + 0.27), (0.28, 0.56, 0.25), m["sand_smooth"]))
    objs.append(_sculpted_sphere("sp_chest", (sx, sy - 0.34, sz + 0.34), (0.34, 0.32, 0.32), m["sand_smooth"]))
    # Two long outstretched front paws pointing straight SOUTH (-Y)
    for px in (-0.20, 0.20):
        objs.append(_sculpted_sphere(f"sp_leg_{px:.2f}", (sx + px, sy - 0.72, sz + 0.10), (0.11, 0.44, 0.09), m["sand_smooth"]))
        objs.append(_sculpted_sphere(f"sp_paw_{px:.2f}", (sx + px, sy - 1.12, sz + 0.09), (0.13, 0.14, 0.09), m["sand_smooth"]))
    # Curved lion tail tucked smoothly around right flank (+X)
    objs.append(_sculpted_sphere("sp_tail", (sx + 0.34, sy + 0.68, sz + 0.12), (0.10, 0.24, 0.08), m["sand_smooth"]))
    # Sculpted royal pharaoh head facing SOUTH (-Y) w/ flared nemes headdress draping onto chest!
    objs.append(_sculpted_sphere("sp_neck", (sx, sy - 0.32, sz + 0.62), (0.16, 0.16, 0.18), m["sand_smooth"]))
    objs.append(_sculpted_sphere("sp_face", (sx, sy - 0.42, sz + 0.80), (0.16, 0.15, 0.19), m["sand_smooth"]))
    objs.append(_sculpted_sphere("sp_nemes_l", (sx - 0.20, sy - 0.34, sz + 0.70), (0.13, 0.16, 0.26), m["sand_stone"]))
    objs.append(_sculpted_sphere("sp_nemes_r", (sx + 0.20, sy - 0.34, sz + 0.70), (0.13, 0.16, 0.26), m["sand_stone"]))
    objs.append(_sculpted_sphere("sp_crown", (sx, sy - 0.36, sz + 0.90), (0.20, 0.20, 0.12), m["sand_stone"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_pyramids.glb", TEX_DIR / "landmark_pyramids_atlas.png", PREVIEW_DIR / "lm_pyramids.png")


def build_stonehenge():
    """Stonehenge: weathered organically eroded tapered sarsen stones, broken outer ring, fallen stones & tall trilithon horseshoe."""
    objs, m = _wonder_scene(ground_theme="meadow")
    R = 2.05
    n = 14
    for i in range(n):
        ang = i * (2 * math.pi / n)
        px, py = math.cos(ang) * R, math.sin(ang) * R
        if i in (5, 11):
            # Authentic fallen weathered megaliths lying in the grass
            objs.append(_sculpted_sphere(f"fl_{i}", (px, py, 0.24), (0.58, 0.20, 0.14), m["moss_stone"], segs=12, rings=8, smooth=True))
            continue
        objs.append(lb.add_cyl(f"st_{i}", 0.24, 0.18, 1.38, 6, (px, py, 0.80), m["moss_stone"], rot=(0.03 * math.sin(i), 0.03 * math.cos(i), ang)))
        if i in (0, 1, 2, 7, 8, 9):
            ang2 = (i + 0.5) * (2 * math.pi / n)
            lx, ly = math.cos(ang2) * R, math.sin(ang2) * R
            objs.append(lb.add_box(f"ln_{i}", (0.98, 0.30, 0.20), (lx, ly, 1.54), m["moss_stone"], rot=(0, 0, ang2 + math.pi * 0.5), bevel_w=0.04))
    # Tall inner 5-pair trilithon horseshoe
    for idx, ang in enumerate([-2.2, -1.1, 0.0, 1.1, 2.2]):
        h = 1.98 if idx == 2 else 1.66
        r_in = 0.96
        for off in (-0.16, 0.16):
            a = ang + off
            objs.append(lb.add_cyl(f"it_{idx}_{off:.2f}", 0.22, 0.17, h, 6, (math.cos(a) * r_in, math.sin(a) * r_in, 0.16 + h * 0.5), m["stone_cool"], rot=(0, 0, a)))
        objs.append(lb.add_box(f"il_{idx}", (0.82, 0.34, 0.22), (math.cos(ang) * r_in, math.sin(ang) * r_in, 0.16 + h + 0.08), m["stone_cool"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.045))
    objs.append(_sculpted_sphere("altar", (0, 0, 0.24), (0.48, 0.26, 0.10), m["drystone_cool"], segs=12, rings=6))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_stonehenge.glb", TEX_DIR / "landmark_stonehenge_atlas.png", PREVIEW_DIR / "lm_stonehenge.png")


def build_moai():
    """Easter Island: 5 monolithic tapered volcanic-tuff Moai statues on coastal stone ahu (clean planes, NOT segmented potatoes!)."""
    objs, m = _wonder_scene(ground_theme="meadow")
    objs.append(lb.add_box("ahu", (3.85, 1.25, 0.48), (0, 0.22, 0.34), m["drystone_cool"], bevel_w=0.04))
    for i, (mx, sc) in enumerate([(-1.42, 0.86), (-0.72, 1.00), (0.0, 1.18), (0.72, 0.94), (1.42, 0.82)]):
        by = 0.24
        bz = 0.58
        # Monolithic continuous tapered torso-to-neck-to-head profile (true Rapa Nui silhouette!)
        torso_prof = [
            (0.24 * sc, 0.00), (0.28 * sc, 0.22 * sc), (0.29 * sc, 0.62 * sc),
            (0.32 * sc, 0.92 * sc), (0.22 * sc, 1.08 * sc), (0.21 * sc, 1.28 * sc),
            (0.21 * sc, 1.66 * sc), (0.18 * sc, 1.80 * sc),
        ]
        m_body = _add_lathe_profile(f"mb_{i}", torso_prof, 10, (mx, by, bz), m["volc_stone"], smooth=True)
        m_body.scale = (1.0, 0.68, 1.0)
        bpy.context.view_layer.objects.active = m_body
        bpy.ops.object.transform_apply(scale=True)
        objs.append(m_body)
        # Angular carved brow ridge, straight triangular nose & deep chin facing SOUTH (-Y)
        objs.append(lb.add_box(f"mbr_{i}", (0.34 * sc, 0.14 * sc, 0.10 * sc), (mx, by - 0.14 * sc, bz + 1.56 * sc), m["volc_stone"], bevel_w=0.018))
        objs.append(lb.add_box(f"mn_{i}", (0.075 * sc, 0.13 * sc, 0.30 * sc), (mx, by - 0.18 * sc, bz + 1.40 * sc), m["volc_stone"], bevel_w=0.015))
        objs.append(lb.add_box(f"mc_{i}", (0.24 * sc, 0.12 * sc, 0.14 * sc), (mx, by - 0.14 * sc, bz + 1.18 * sc), m["volc_stone"], bevel_w=0.02))
        for ex in (-0.21, 0.21):
            objs.append(lb.add_box(f"me_{i}_{ex:.2f}", (0.055 * sc, 0.12 * sc, 0.34 * sc), (mx + ex * sc, by, bz + 1.38 * sc), m["volc_stone"], bevel_w=0.015))
        if i in (1, 2):
            objs.append(lb.add_cyl(f"pk_{i}", 0.21 * sc, 0.19 * sc, 0.24 * sc, 18, (mx, by - 0.02, bz + 1.92 * sc), m["brick_red"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_moai.glb", TEX_DIR / "landmark_moai_atlas.png", PREVIEW_DIR / "lm_moai.png")


def build_chichen_itza():
    """Chichén Itzá: true 9-tier battered Mayan pyramid w/ flush sloped stairways & 3-bay upper temple."""
    objs, m = _wonder_scene(ground_theme="jungle")
    for ti in range(9):
        r1 = (3.68 - ti * 0.29) * 0.7071
        r2 = (3.52 - ti * 0.29) * 0.7071
        z = 0.26 + ti * 0.24
        objs.append(lb.add_cyl(f"t_{ti}", r1, r2, 0.24, 4, (0, 0, z), m["cream_wall"], rot=(0, 0, math.pi / 4)))
    # 4 flush sloped stairways matching exact pyramid rake angle!
    rake = math.atan2(1.18, 2.04)
    for k in range(4):
        rot_z = k * (math.pi * 0.5)
        cx, cy = math.sin(rot_z) * 1.18, -math.cos(rot_z) * 1.18
        o = lb.add_box(f"st_{k}", (0.56, 0.24, 2.48), (cx, cy, 1.24), m["stone"], bevel_w=0.014)
        o.rotation_euler = (-rake, 0, rot_z)
        objs.append(o)
    # 3-bay flat-roofed Temple of Kukulcán crowning top
    objs.append(lb.add_box("top", (1.06, 1.06, 0.58), (0, 0, 2.66), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_box("top_c", (1.16, 1.16, 0.14), (0, 0, 2.98), m["stone"], bevel_w=0.015))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("door", (0.32, 0.08, 0.36), (0, -0.54, 2.56), m["door"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_chichen_itza.glb", TEX_DIR / "landmark_chichen_itza_atlas.png", PREVIEW_DIR / "lm_chichen_itza.png")


def build_angkor():
    """Angkor Wat: true 3-level stepped Khmer gallery complex w/ 5 curved lotus-bud prang towers."""
    objs, m = _wonder_scene(ground_theme="jungle")
    objs.append(lb.add_box("g1", (3.85, 3.85, 0.42), (0, 0, 0.32), m["moss_stone"], bevel_w=0.02))
    objs.append(lb.add_box("g2", (2.88, 2.88, 0.46), (0, 0, 0.72), m["moss_stone"], bevel_w=0.02))
    objs.append(lb.add_box("g3", (1.88, 1.88, 0.44), (0, 0, 1.12), m["sand_stone"], bevel_w=0.02))
    # True curved lotus-bud prang profile (convex swell tapering to sharp finial!)
    lotus_prof = [
        (0.46, 0.00), (0.48, 0.22), (0.44, 0.52), (0.39, 0.80),
        (0.32, 1.06), (0.24, 1.28), (0.14, 1.48), (0.06, 1.66), (0.02, 1.84),
    ]
    for name, (tx, ty, sc, z0) in [
        ("c", (0.0, 0.0, 1.24, 1.30)),
        ("fl", (-0.98, -0.98, 0.82, 0.94)), ("fr", (0.98, -0.98, 0.82, 0.94)),
        ("bl", (-0.98, 0.98, 0.82, 0.94)), ("br", (0.98, 0.98, 0.82, 0.94)),
    ]:
        prof = [(r * sc, z * sc) for r, z in lotus_prof]
        objs.append(_add_lathe_profile(f"pr_{name}", prof, 16, (tx, ty, z0), m["sand_stone"], smooth=True))
    # Dark Khmer sanctuary portal at central prang base
    objs.append(lb.add_box("kh_portal", (0.34, 0.10, 0.42), (0, -0.94, 1.16), m["iwan_dark"], bevel_w=0.01))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_angkor.glb", TEX_DIR / "landmark_angkor_atlas.png", PREVIEW_DIR / "lm_angkor.png")


def build_taj_mahal():
    """Taj Mahal: raised white marble plinth, chamfered mausoleum, TRUE bulbous onion dome, 4 chhatris, 4 balustraded minarets & turquoise pool."""
    objs, m = _wonder_scene(ground_theme="meadow")
    objs.append(lb.add_box("pl", (3.65, 3.65, 0.42), (0, 0.25, 0.32), m["white_wall"], bevel_w=0.02))
    # Reflecting garden pool leading straight South (-Y)
    objs.append(lb.add_box("pool", (0.68, 2.35, 0.06), (0, -2.65, 0.14), m["pool"], bevel_w=0.01))
    # Chamfered octagonal-corner mausoleum
    objs.append(lb.add_cyl("bd", 1.38, 1.38, 1.38, 8, (0, 0.25, 1.22), m["white_wall"], rot=(0, 0, math.pi / 8)))
    # Recessed arched white-marble pishtaq iwan portals (NOT a flat brown wooden barn door!)
    objs.append(lb.add_box("iw_frame", (0.94, 0.14, 1.32), (0, -1.04, 1.20), m["white_wall"], bevel_w=0.02))
    objs.append(lb.add_box("iw_recess", (0.58, 0.10, 0.92), (0, -1.09, 1.02), m["iwan_dark"], bevel_w=0.01))
    objs.append(lb.add_cyl("iw_arch", 0.29, 0.29, 0.10, 16, (0, -1.09, 1.46), m["iwan_dark"], rot=(math.pi / 2, 0, 0)))
    # TRUE Mughal bulbous onion dome (amrud curve!)
    onion_prof = [
        (0.68, 0.00), (0.68, 0.24), (0.76, 0.48), (0.82, 0.72),
        (0.76, 0.98), (0.60, 1.22), (0.38, 1.42), (0.16, 1.56), (0.03, 1.72),
    ]
    objs.append(_add_lathe_profile("dome", onion_prof, 28, (0, 0.25, 1.90), m["white_wall"], smooth=True))
    objs.append(lb.add_cyl("fin", 0.03, 0.01, 0.38, 10, (0, 0.25, 3.74), m["dome_bronze"]))
    # 4 corner rooftop chhatri kiosks
    for cx, cy in [(-0.74, -0.49), (0.74, -0.49), (-0.74, 0.99), (0.74, 0.99)]:
        objs.append(lb.add_cyl(f"ch_{cx:.2f}_{cy:.2f}", 0.24, 0.24, 0.36, 10, (cx, cy, 2.08), m["white_wall"]))
        h2._seat_dome_finial(objs, f"cd_{cx:.2f}_{cy:.2f}", cx, cy, 2.26, 0.24, 0.88, m["white_wall"], m["dome_bronze"], segs=16)
    # 4 slender tapering minarets w/ balcony rings
    for mx, my in [(-1.58, -1.32), (1.58, -1.32), (-1.58, 1.82), (1.58, 1.82)]:
        objs.append(lb.add_cyl(f"mn_{mx:.1f}_{my:.1f}", 0.16, 0.11, 2.38, 16, (mx, my, 1.70), m["white_wall"]))
        for rz in (1.18, 1.82, 2.46):
            objs.append(lb.add_cyl(f"mr_{mx:.1f}_{my:.1f}_{rz:.1f}", 0.20, 0.20, 0.07, 16, (mx, my, rz), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"mc_{mx:.1f}_{my:.1f}", mx, my, 2.86, 0.15, 0.92, m["white_wall"], m["dome_bronze"], segs=16)
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_taj_mahal.glb", TEX_DIR / "landmark_taj_mahal_atlas.png", PREVIEW_DIR / "lm_taj_mahal.png")


def build_abu_simbel():
    """Abu Simbel: carved angular Nubian sandstone mesa cliff, battered temple facade, cavetto cornice & 4 colossal seated Ramesses statues."""
    objs, m = _wonder_scene(ground_theme="desert")
    # Stratified angular flat-topped Nubian sandstone cliff escarpment SET BEHIND the carved facade (y > 0.35)!
    objs.append(lb.add_cyl("cliff_main", 2.35, 1.95, 2.85, 7, (0.0, 2.15, 1.48), m["cliff_rock"], rot=(0, 0, 0.18)))
    objs.append(lb.add_cyl("cliff_l", 1.45, 1.05, 2.35, 6, (-2.05, 1.55, 1.22), m["cliff_rock"], rot=(0, 0, 0.42)))
    objs.append(lb.add_cyl("cliff_r", 1.45, 1.05, 2.25, 6, (2.05, 1.55, 1.18), m["cliff_rock"], rot=(0, 0, -0.35)))
    objs.append(lb.add_cyl("cliff_cap", 1.85, 1.65, 0.48, 7, (0.0, 2.25, 2.95), m["sand_smooth"], rot=(0, 0, 0.22)))
    # Battered sandstone temple facade + cavetto cornice protruding cleanly from front of cliff
    objs.append(lb.add_box("fac", (3.25, 0.92, 2.38), (0, 0.18, 1.28), m["sand_stone"], bevel_w=0.04))
    objs.append(lb.add_box("corn", (3.44, 1.02, 0.18), (0, 0.14, 2.52), m["sand_stone"], bevel_w=0.03))
    objs.append(lb.add_box("portal", (0.50, 0.12, 0.96), (0, -0.28, 0.62), m["iwan_dark"], bevel_w=0.01))
    objs.append(lb.add_box("horus", (0.28, 0.16, 0.42), (0, -0.28, 1.52), m["sand_smooth"], bevel_w=0.04))
    # 4 colossal seated Ramesses II statues (carved angular throne, legs, torso, shoulders, face & double crown)
    for i, sx in enumerate([-1.18, -0.54, 0.54, 1.18]):
        objs.append(lb.add_box(f"thr_{i}", (0.44, 0.36, 0.76), (sx, -0.36, 0.54), m["sand_stone"], bevel_w=0.03))
        objs.append(lb.add_box(f"lg_{i}", (0.36, 0.32, 0.58), (sx, -0.48, 0.48), m["sand_smooth"], bevel_w=0.04))
        objs.append(lb.add_box(f"tor_{i}", (0.40, 0.26, 0.74), (sx, -0.34, 1.18), m["sand_smooth"], bevel_w=0.04))
        objs.append(lb.add_box(f"hd_{i}", (0.24, 0.22, 0.30), (sx, -0.34, 1.72), m["sand_smooth"], bevel_w=0.04))
        objs.append(lb.add_cyl(f"cr_{i}", 0.12, 0.06, 0.34, 10, (sx, -0.34, 2.02), m["sand_stone"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_abu_simbel.glb", TEX_DIR / "landmark_abu_simbel_atlas.png", PREVIEW_DIR / "lm_abu_simbel.png")


if __name__ == "__main__":
    for fn in (build_pyramids, build_stonehenge, build_moai, build_chichen_itza, build_angkor, build_taj_mahal, build_abu_simbel):
        print(f"=== Sculpted Landmark: {fn.__name__} ===")
        fn()
    print("[DONE] All 7 sculpted true-to-life world landmarks baked!")
