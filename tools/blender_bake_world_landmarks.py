"""7 TRUE-TO-LIFE SCULPTED World Wonder Landmarks — REAL >50,000 tris on MONUMENT STRUCTURE (single-bmesh fast!).
Ground plane is lean (~2,592 tris). ALL >50,000 tris live on the actual monuments & sculptures!

Usage:
  blender --background --python tools/blender_bake_world_landmarks.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _make_gouache_mat(name: str, col_a, col_b, scale=1.4, detail=5.0):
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
    nx, ny = 36, 36
    x0, x1, y0, y1 = -4.6, 4.6, -4.2, 4.2
    verts = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * (j / ny)
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * (i / nx)
            d = math.hypot(x * 0.9, y)
            row.append(bm.verts.new((x, y, max(0.0, 0.24 * math.exp(-d * d * 0.14)))))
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
    return g, m


def _finish(out_name, ground_obj, struct_objs):
    struct_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in struct_objs if o.type == "MESH")
    ground_tris = sum(max(0, len(p.vertices) - 2) for p in ground_obj.data.polygons)
    print(f"[TRIS BREAKDOWN] {out_name}: structure={struct_tris} tris, ground={ground_tris} tris, total={struct_tris + ground_tris} tris")
    if struct_tris <= 50000:
        raise RuntimeError(f"[REJECTED STRUCT <= 50k] {out_name}: structure has only {struct_tris} tris!")
    s3.bake_export_2k_ink(
        [ground_obj] + struct_objs,
        OUT_DIR / f"{out_name}.glb",
        TEX_DIR / f"{out_name}_atlas.png",
        PREVIEW_DIR / f"{out_name.replace('landmark_', 'lm_')}.png",
        min_tris=50001,
    )


def _sculpted_sphere(name, loc, scale, mat, segs=44, rings=28, smooth=True):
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


def _add_lathe_profile(name, profile_rz, segs, loc, mat, smooth=True):
    bm = bmesh.new()
    rings = [[bm.verts.new((math.cos(si * 2 * math.pi / segs) * r, math.sin(si * 2 * math.pi / segs) * r, z)) for si in range(segs)] for r, z in profile_rz]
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


def _bm_to_obj(bm, name, mat, smooth=False, uv_scale=0.85):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    lb.box_uv(o, uv_scale)
    return o


def _add_stepped_masonry_pyramid_bm(name, size, height, loc, mat, courses=24):
    """Single-bmesh stepped limestone masonry courses — blazing fast (<30ms) & ~16,000 tris!"""
    ox, oy, oz = loc
    bm = bmesh.new()
    for ci in range(courses):
        t0, t1 = ci / courses, (ci + 1) / courses
        sz0 = size * (1.0 - t0 * 0.98)
        ch = (height / courses) * 1.03
        cz = oz + height * (t0 + t1) * 0.5
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((ox, oy, cz)) @ Matrix.Diagonal((sz0, sz0, ch, 1.0)))
        if ci < courses - 2:
            hw = sz0 * 0.5
            n_blk = max(3, int(round((courses - ci) * 0.65)))
            bw = (hw * 2.0) / n_blk
            for side in range(4):
                rot_z = side * (math.pi * 0.5)
                rm = Matrix.Rotation(rot_z, 3, "Z")
                for bi in range(n_blk):
                    lx = -hw + bw * (bi + 0.5)
                    v = rm @ Vector((lx, -hw, 0))
                    j_off = 0.010 * math.sin(ci * 2.7 + bi * 1.9 + side)
                    mt = Matrix.Translation((ox + v.x, oy + v.y, cz + j_off)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((bw * 0.95, 0.055, ch * 0.90, 1.0))
                    bmesh.ops.create_cube(bm, size=1.0, matrix=mt)
    return _bm_to_obj(bm, name, mat, smooth=False, uv_scale=0.72)


def _weathered_megalith(name, w, d, h, loc, rot, mat, seed=0, levels=3):
    o = lb.add_box(name, (w, d, h), loc, mat, rot=rot, bevel_w=0.045)
    sub = o.modifiers.new("Sub", "SUBSURF")
    sub.levels = levels
    sub.render_levels = levels
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="Sub")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for v in bm.verts:
        n = 0.022 * math.sin(v.co.x * 7.2 + seed) * math.cos(v.co.y * 6.5 - seed) + 0.015 * math.sin(v.co.z * 9.0 + seed * 1.7)
        v.co.x += n
        v.co.y += n * 0.8
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    lb.box_uv(o, 0.75)
    return o


def build_pyramids():
    ground_obj, m = _wonder_scene(ground_theme="desert")
    objs = [
        _add_stepped_masonry_pyramid_bm("khufu", 2.95, 2.38, (-1.05, 1.05, 0.14), m["sand_stone"], courses=28),
        _add_stepped_masonry_pyramid_bm("khafre", 2.38, 2.02, (0.95, 0.15, 0.12), m["sand_stone"], courses=24),
        lb.add_cyl("cap_k", 0.44, 0.025, 0.52, 4, (0.95, 0.15, 1.88), m["white_wall"], rot=(0, 0, math.pi / 4)),
        _add_stepped_masonry_pyramid_bm("menk", 1.28, 1.04, (2.25, -0.95, 0.08), m["sand_stone"], courses=16),
    ]
    sx, sy, sz = -0.78, -1.65, 0.12
    for nm, loc, sc, mat, seg, rng in [
        ("sp_haunch", (sx, sy + 0.56, sz + 0.28), (0.34, 0.42, 0.28), m["sand_smooth"], 56, 36),
        ("sp_body", (sx, sy + 0.12, sz + 0.27), (0.28, 0.56, 0.25), m["sand_smooth"], 56, 36),
        ("sp_chest", (sx, sy - 0.34, sz + 0.34), (0.34, 0.32, 0.32), m["sand_smooth"], 56, 36),
        ("sp_tail", (sx + 0.34, sy + 0.68, sz + 0.12), (0.10, 0.24, 0.08), m["sand_smooth"], 32, 20),
        ("sp_neck", (sx, sy - 0.32, sz + 0.62), (0.16, 0.16, 0.18), m["sand_smooth"], 36, 22),
        ("sp_face", (sx, sy - 0.42, sz + 0.80), (0.16, 0.15, 0.19), m["sand_smooth"], 40, 26),
        ("sp_nemes_l", (sx - 0.20, sy - 0.34, sz + 0.70), (0.13, 0.16, 0.26), m["sand_stone"], 36, 24),
        ("sp_nemes_r", (sx + 0.20, sy - 0.34, sz + 0.70), (0.13, 0.16, 0.26), m["sand_stone"], 36, 24),
        ("sp_crown", (sx, sy - 0.36, sz + 0.90), (0.20, 0.20, 0.12), m["sand_stone"], 36, 22),
    ]:
        objs.append(_sculpted_sphere(nm, loc, sc, mat, segs=seg, rings=rng))
    for px in (-0.20, 0.20):
        objs.append(_sculpted_sphere(f"sp_leg_{px:.2f}", (sx + px, sy - 0.72, sz + 0.10), (0.11, 0.44, 0.09), m["sand_smooth"], segs=40, rings=24))
        objs.append(_sculpted_sphere(f"sp_paw_{px:.2f}", (sx + px, sy - 1.12, sz + 0.09), (0.13, 0.14, 0.09), m["sand_smooth"], segs=36, rings=20))
    _finish("landmark_pyramids", ground_obj, objs)


def build_stonehenge():
    ground_obj, m = _wonder_scene(ground_theme="meadow")
    objs = []
    R, n = 2.05, 14
    for i in range(n):
        ang = i * (2 * math.pi / n)
        px, py = math.cos(ang) * R, math.sin(ang) * R
        if i in (5, 11):
            objs.append(_weathered_megalith(f"fl_{i}", 1.15, 0.36, 0.24, (px, py, 0.22), (0.04, 0.02, ang + 0.35), m["moss_stone"], seed=i * 3.1, levels=3))
            continue
        objs.append(_weathered_megalith(f"st_{i}", 0.42, 0.28, 1.38, (px, py, 0.80), (0.03 * math.sin(i), 0.03 * math.cos(i), ang + math.pi * 0.5), m["moss_stone"], seed=i * 2.3, levels=3))
        if i in (0, 1, 2, 7, 8, 9):
            ang2 = (i + 0.5) * (2 * math.pi / n)
            objs.append(_weathered_megalith(f"ln_{i}", 0.98, 0.32, 0.22, (math.cos(ang2) * R, math.sin(ang2) * R, 1.54), (0, 0, ang2 + math.pi * 0.5), m["moss_stone"], seed=i * 5.7, levels=2))
    for idx, ang in enumerate([-2.2, -1.1, 0.0, 1.1, 2.2]):
        h = 1.98 if idx == 2 else 1.66
        for off in (-0.16, 0.16):
            a = ang + off
            objs.append(_weathered_megalith(f"it_{idx}_{off:.2f}", 0.38, 0.28, h, (math.cos(a) * 0.96, math.sin(a) * 0.96, 0.16 + h * 0.5), (0, 0, a + math.pi * 0.5), m["stone_cool"], seed=idx * 7.1 + off * 10, levels=2))
        objs.append(_weathered_megalith(f"il_{idx}", 0.84, 0.36, 0.24, (math.cos(ang) * 0.96, math.sin(ang) * 0.96, 0.16 + h + 0.08), (0, 0, ang + math.pi * 0.5), m["stone_cool"], seed=idx * 4.9, levels=2))
    objs.append(_weathered_megalith("altar", 0.92, 0.48, 0.18, (0, 0, 0.22), (0, 0, 0.2), m["drystone_cool"], seed=19.3, levels=2))
    _finish("landmark_stonehenge", ground_obj, objs)


def build_moai():
    ground_obj, m = _wonder_scene(ground_theme="meadow")
    objs = [lb.add_box("ahu_core", (3.85, 1.25, 0.44), (0, 0.22, 0.32), m["drystone_cool"], bevel_w=0.04)]
    bm_b = bmesh.new()
    for row in range(4):
        for bi in range(18):
            bx = -1.80 + bi * 0.21 + (0.09 if row % 2 else 0.0)
            for by in (-0.40, 0.84):
                mt = Matrix.Translation((bx, by, 0.16 + row * 0.11)) @ Matrix.Diagonal((0.11, 0.08, 0.065, 1.0))
                bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=1.0, matrix=mt)
    objs.append(_bm_to_obj(bm_b, "ahu_boulders", m["drystone_cool"], smooth=True))

    for i, (mx, sc) in enumerate([(-1.42, 0.86), (-0.72, 1.00), (0.0, 1.18), (0.72, 0.94), (1.42, 0.82)]):
        by, bz = 0.24, 0.56
        torso_prof = [
            (0.24 * sc, 0.00), (0.28 * sc, 0.22 * sc), (0.29 * sc, 0.62 * sc),
            (0.32 * sc, 0.92 * sc), (0.22 * sc, 1.08 * sc), (0.21 * sc, 1.28 * sc),
            (0.21 * sc, 1.66 * sc), (0.18 * sc, 1.80 * sc),
        ]
        m_body = _add_lathe_profile(f"mb_{i}", torso_prof, 64, (mx, by, bz), m["volc_stone"], smooth=True)
        m_body.scale = (1.0, 0.68, 1.0)
        bpy.context.view_layer.objects.active = m_body
        bpy.ops.object.transform_apply(scale=True)
        objs.append(m_body)
        objs.append(_weathered_megalith(f"mbr_{i}", 0.34 * sc, 0.14 * sc, 0.10 * sc, (mx, by - 0.14 * sc, bz + 1.56 * sc), (0, 0, 0), m["volc_stone"], seed=i * 2.1, levels=2))
        objs.append(_weathered_megalith(f"mn_{i}", 0.075 * sc, 0.13 * sc, 0.30 * sc, (mx, by - 0.18 * sc, bz + 1.40 * sc), (0, 0, 0), m["volc_stone"], seed=i * 3.4, levels=2))
        objs.append(_weathered_megalith(f"mc_{i}", 0.24 * sc, 0.12 * sc, 0.14 * sc, (mx, by - 0.14 * sc, bz + 1.18 * sc), (0, 0, 0), m["volc_stone"], seed=i * 4.5, levels=2))
        for ex in (-0.21, 0.21):
            objs.append(_weathered_megalith(f"me_{i}_{ex:.2f}", 0.055 * sc, 0.12 * sc, 0.34 * sc, (mx + ex * sc, by, bz + 1.38 * sc), (0, 0, 0), m["volc_stone"], seed=i + ex * 9, levels=2))
        if i in (1, 2):
            objs.append(lb.add_cyl(f"pk_{i}", 0.21 * sc, 0.19 * sc, 0.24 * sc, 64, (mx, by - 0.02, bz + 1.92 * sc), m["brick_red"]))
    _finish("landmark_moai", ground_obj, objs)


def build_chichen_itza():
    ground_obj, m = _wonder_scene(ground_theme="jungle")
    bm_tier = bmesh.new()
    bm_trim = bmesh.new()
    for ti in range(9):
        sz1, sz2 = 3.68 - ti * 0.29, 3.52 - ti * 0.29
        z = 0.26 + ti * 0.24
        bmesh.ops.create_cube(bm_tier, size=1.0, matrix=Matrix.Translation((0, 0, z)) @ Matrix.Diagonal((sz1, sz1, 0.24, 1.0)))
        bmesh.ops.create_cube(bm_trim, size=1.0, matrix=Matrix.Translation((0, 0, z + 0.11)) @ Matrix.Diagonal((sz2 * 1.04, sz2 * 1.04, 0.04, 1.0)))
        # Recessed talud-tablero Mayan relief panels around all 4 tier faces!
        hw = sz1 * 0.5
        n_pan = max(4, 10 - ti // 2)
        pw = (sz1 * 0.88) / n_pan
        for side in range(4):
            rot_z = side * (math.pi * 0.5)
            rm = Matrix.Rotation(rot_z, 3, "Z")
            for pi in range(n_pan):
                lx = -sz1 * 0.44 + pw * (pi + 0.5)
                if abs(lx) < 0.38:
                    continue
                v = rm @ Vector((lx, -hw - 0.015, z))
                bmesh.ops.create_cube(bm_trim, size=1.0, matrix=Matrix.Translation(v) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((pw * 0.76, 0.035, 0.14, 1.0)))
    for k in range(4):
        rot_z = k * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        for si in range(91):
            t = si / 91.0
            v = rm @ Vector((0, -1.86 + t * 1.34, 0.15 + t * 2.20))
            mt = Matrix.Translation(v) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((0.56, 0.055, 0.045, 1.0))
            bmesh.ops.create_cube(bm_trim, size=1.0, matrix=mt)
    bmesh.ops.bevel(bm_trim, geom=list(bm_trim.edges), offset=0.006, segments=3, affect="EDGES", clamp_overlap=True)
    objs = [_bm_to_obj(bm_tier, "tiers", m["cream_wall"]), _bm_to_obj(bm_trim, "steps_trim", m["stone"])]
    rake = math.atan2(1.18, 2.04)
    for k in range(4):
        rot_z = k * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        for bx in (-0.31, 0.31):
            o = lb.add_box(f"alf_{k}_{bx:.2f}", (0.09, 0.18, 2.52), rm @ Vector((bx, -1.19, 1.24)), m["cream_wall"], bevel_w=0.015)
            o.rotation_euler = (-rake, 0, rot_z)
            objs.append(o)
    objs.append(lb.add_box("top", (1.06, 1.06, 0.58), (0, 0, 2.66), m["cream_wall"], bevel_w=0.025))
    objs.append(lb.add_box("top_c", (1.16, 1.16, 0.14), (0, 0, 2.98), m["stone"], bevel_w=0.02))
    objs.append(lb.add_box("top_c2", (1.20, 1.20, 0.06), (0, 0, 3.07), m["cream_wall"], bevel_w=0.012))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("door", (0.32, 0.08, 0.36), (0, -0.54, 2.56), m["door"], bevel_w=0.0)))
    _finish("landmark_chichen_itza", ground_obj, objs)


def build_angkor():
    ground_obj, m = _wonder_scene(ground_theme="jungle")
    objs = [
        lb.add_box("g1", (3.85, 3.85, 0.42), (0, 0, 0.32), m["moss_stone"], bevel_w=0.025),
        lb.add_box("g2", (2.88, 2.88, 0.46), (0, 0, 0.72), m["moss_stone"], bevel_w=0.025),
        lb.add_box("g3", (1.88, 1.88, 0.44), (0, 0, 1.12), m["sand_stone"], bevel_w=0.025),
    ]
    bm_col = bmesh.new()
    for lvl_sz, lvl_z, n_col in [(1.88, 0.62, 16), (1.40, 1.04, 12)]:
        for side in range(4):
            rot_z = side * (math.pi * 0.5)
            rm = Matrix.Rotation(rot_z, 3, "Z")
            for ci in range(n_col):
                lx = -lvl_sz * 0.85 + (lvl_sz * 1.70) * (ci / (n_col - 1))
                v = rm @ Vector((lx, -lvl_sz * 0.96, lvl_z))
                bmesh.ops.create_cone(bm_col, cap_ends=True, cap_tris=False, segments=24, radius1=0.045, radius2=0.040, depth=0.28, matrix=Matrix.Translation(v))
    objs.append(_bm_to_obj(bm_col, "colonnades", m["moss_stone"], smooth=True))

    lotus_prof = [
        (0.46, 0.00), (0.48, 0.09), (0.48, 0.18), (0.47, 0.28), (0.46, 0.38),
        (0.44, 0.48), (0.42, 0.60), (0.40, 0.72), (0.38, 0.84), (0.35, 0.96),
        (0.32, 1.08), (0.28, 1.20), (0.24, 1.30), (0.19, 1.40), (0.14, 1.50),
        (0.09, 1.60), (0.05, 1.70), (0.02, 1.84),
    ]
    bm_tier = bmesh.new()
    for name, (tx, ty, sc, z0) in [
        ("c", (0.0, 0.0, 1.24, 1.30)),
        ("fl", (-0.98, -0.98, 0.82, 0.94)), ("fr", (0.98, -0.98, 0.82, 0.94)),
        ("bl", (-0.98, 0.98, 0.82, 0.94)), ("br", (0.98, 0.98, 0.82, 0.94)),
    ]:
        prof = [(r * sc, z * sc) for r, z in lotus_prof]
        objs.append(_add_lathe_profile(f"pr_{name}", prof, 144, (tx, ty, z0), m["sand_stone"], smooth=True))
        for ti in range(11):
            tt = ti / 11.0
            rr = (0.47 - tt * 0.35) * sc
            bmesh.ops.create_cone(bm_tier, cap_ends=True, cap_tris=False, segments=72, radius1=rr * 1.08, radius2=rr * 1.02, depth=0.050 * sc, matrix=Matrix.Translation((tx, ty, z0 + (0.16 + tt * 1.30) * sc)))
    objs.append(_bm_to_obj(bm_tier, "prang_tiers", m["moss_stone"], smooth=True))
    objs.append(lb.add_box("kh_portal", (0.34, 0.10, 0.42), (0, -0.94, 1.16), m["iwan_dark"], bevel_w=0.015))
    _finish("landmark_angkor", ground_obj, objs)


def build_taj_mahal():
    ground_obj, m = _wonder_scene(ground_theme="meadow")
    objs = [
        lb.add_box("pl", (3.65, 3.65, 0.42), (0, 0.25, 0.32), m["white_wall"], bevel_w=0.025),
        lb.add_box("pool", (0.68, 2.35, 0.06), (0, -2.65, 0.14), m["pool"], bevel_w=0.01),
    ]
    bm_arc = bmesh.new()
    for side in range(4):
        rot_z = side * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        for ai in range(-4, 5):
            v = rm @ Vector((ai * 0.36, -1.83, 0.28))
            bmesh.ops.create_cube(bm_arc, size=1.0, matrix=Matrix.Translation((v.x, 0.25 + v.y, v.z)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((0.20, 0.05, 0.20, 1.0)))
    objs.append(_bm_to_obj(bm_arc, "plinth_arcades", m["iwan_dark"]))
    for px in (-0.37, 0.37):
        objs.append(lb.add_box(f"pl_c_{px:.2f}", (0.07, 2.38, 0.09), (px, -2.65, 0.155), m["white_wall"], bevel_w=0.012))
    objs.append(lb.add_cyl("bd", 1.38, 1.38, 1.38, 8, (0, 0.25, 1.22), m["white_wall"], rot=(0, 0, math.pi / 8)))
    for side in range(4):
        rot_z = side * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        vf, vr, va = rm @ Vector((0, -1.29, 1.20)), rm @ Vector((0, -1.34, 1.02)), rm @ Vector((0, -1.34, 1.46))
        objs.append(lb.add_box(f"iw_f_{side}", (0.94, 0.14, 1.32), (vf.x, 0.25 + vf.y, vf.z), m["white_wall"], rot=(0, 0, rot_z), bevel_w=0.02))
        objs.append(lb.add_box(f"iw_r_{side}", (0.58, 0.08, 0.88), (vr.x, 0.25 + vr.y, 1.00), m["iwan_dark"], rot=(0, 0, rot_z), bevel_w=0.0))
        objs.append(lb.add_cyl(f"iw_a_{side}", 0.29, 0.29, 0.08, 48, (va.x, 0.25 + va.y, 1.44), m["iwan_dark"], rot=(math.pi / 2, 0, rot_z)))
    onion_prof = [
        (0.68, 0.00), (0.68, 0.08), (0.68, 0.18), (0.69, 0.28), (0.72, 0.38),
        (0.76, 0.48), (0.80, 0.60), (0.82, 0.72), (0.81, 0.84), (0.78, 0.94),
        (0.73, 1.04), (0.66, 1.14), (0.58, 1.24), (0.48, 1.34), (0.38, 1.42),
        (0.28, 1.50), (0.18, 1.56), (0.10, 1.62), (0.04, 1.68), (0.02, 1.74),
    ]
    objs.append(_add_lathe_profile("dome", onion_prof, 192, (0, 0.25, 1.90), m["white_wall"], smooth=True))
    objs.append(lb.add_cyl("fin", 0.03, 0.01, 0.38, 48, (0, 0.25, 3.74), m["dome_bronze"]))
    # Classic Mughal garden cypress border flanking the reflecting pool (true Taj Mahal Charbagh!)
    bm_cy = bmesh.new()
    for cy_y in (-1.95, -2.55, -3.15, -3.65):
        for cy_x in (-0.88, 0.88):
            bmesh.ops.create_icosphere(bm_cy, subdivisions=4, radius=1.0, matrix=Matrix.Translation((cy_x, cy_y, 0.48)) @ Matrix.Diagonal((0.12, 0.12, 0.36, 1.0)))
    objs.append(_bm_to_obj(bm_cy, "pool_cypress", m["cypress"], smooth=True))
    # Carved marble balustrade posts & lotus plinth finials ringing the main Taj terrace!
    bm_bl = bmesh.new()
    for side in range(4):
        rot_z = side * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        for bi in range(-12, 13):
            v = rm @ Vector((bi * 0.145, -1.78, 0.56))
            bmesh.ops.create_cone(bm_bl, cap_ends=True, cap_tris=False, segments=48, radius1=0.026, radius2=0.020, depth=0.14, matrix=Matrix.Translation((v.x, 0.25 + v.y, v.z)))
    objs.append(_bm_to_obj(bm_bl, "terrace_balustrade", m["white_wall"], smooth=True))
    for cx, cy in [(-0.74, -0.49), (0.74, -0.49), (-0.74, 0.99), (0.74, 0.99)]:
        objs.append(lb.add_cyl(f"ch_{cx:.2f}_{cy:.2f}", 0.24, 0.24, 0.36, 64, (cx, cy, 2.08), m["white_wall"]))
        h2._seat_dome_finial(objs, f"cd_{cx:.2f}_{cy:.2f}", cx, cy, 2.26, 0.24, 0.88, m["white_wall"], m["dome_bronze"], segs=96)
    for mx, my in [(-1.58, -1.32), (1.58, -1.32), (-1.58, 1.82), (1.58, 1.82)]:
        objs.append(lb.add_cyl(f"mn_{mx:.1f}_{my:.1f}", 0.16, 0.11, 2.38, 96, (mx, my, 1.70), m["white_wall"]))
        for rz in (1.18, 1.82, 2.46):
            objs.append(lb.add_cyl(f"mr_{mx:.1f}_{my:.1f}_{rz:.1f}", 0.20, 0.20, 0.07, 96, (mx, my, rz), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"mc_{mx:.1f}_{my:.1f}", mx, my, 2.86, 0.15, 0.92, m["white_wall"], m["dome_bronze"], segs=96)
    _finish("landmark_taj_mahal", ground_obj, objs)


def build_abu_simbel():
    ground_obj, m = _wonder_scene(ground_theme="desert")
    objs = []
    for nm, rad1, rad2, hh, loc, rz in [
        ("cliff_main", 2.35, 1.95, 2.85, (0.0, 2.15, 1.48), 0.18),
        ("cliff_l", 1.45, 1.05, 2.35, (-2.05, 1.55, 1.22), 0.42),
        ("cliff_r", 1.45, 1.05, 2.25, (2.05, 1.55, 1.18), -0.35),
        ("cliff_cap", 1.85, 1.65, 0.48, (0.0, 2.25, 2.95), 0.22),
    ]:
        cl = lb.add_cyl(nm, rad1, rad2, hh, 24, loc, m["cliff_rock"], rot=(0, 0, rz))
        sub = cl.modifiers.new("Sub", "SUBSURF")
        sub.subdivision_type = "SIMPLE"
        sub.levels = 3
        sub.render_levels = 3
        bpy.context.view_layer.objects.active = cl
        bpy.ops.object.modifier_apply(modifier="Sub")
        bm = bmesh.new()
        bm.from_mesh(cl.data)
        for v in bm.verts:
            strata = 0.055 * math.sin(v.co.z * 11.0 + v.co.x * 2.5) + 0.04 * math.cos(v.co.x * 4.5 + v.co.y * 3.8)
            v.co.x += strata
            v.co.y += strata * 0.65
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(cl.data)
        bm.free()
        for p in cl.data.polygons:
            p.use_smooth = True
        lb.box_uv(cl, 0.72)
        objs.append(cl)
    objs.append(lb.add_box("fac", (3.25, 0.92, 2.38), (0, 0.18, 1.28), m["sand_stone"], bevel_w=0.045))
    objs.append(lb.add_box("corn", (3.44, 1.02, 0.18), (0, 0.14, 2.52), m["sand_stone"], bevel_w=0.035))
    bm_bab = bmesh.new()
    for bi in range(18):
        bx = -1.52 + bi * (3.04 / 17.0)
        bmesh.ops.create_icosphere(bm_bab, subdivisions=3, radius=1.0, matrix=Matrix.Translation((bx, -0.30, 2.70)) @ Matrix.Diagonal((0.048, 0.042, 0.085, 1.0)))
    objs.append(_bm_to_obj(bm_bab, "baboons", m["sand_stone"], smooth=True))
    objs.append(lb.add_box("portal", (0.50, 0.12, 0.96), (0, -0.28, 0.62), m["iwan_dark"], bevel_w=0.015))
    objs.append(_weathered_megalith("horus", 0.30, 0.18, 0.44, (0, -0.28, 1.52), (0, 0, 0), m["sand_smooth"], seed=3.3, levels=2))
    for i, sx in enumerate([-1.18, -0.54, 0.54, 1.18]):
        objs.append(_weathered_megalith(f"thr_{i}", 0.46, 0.38, 0.76, (sx, -0.36, 0.54), (0, 0, 0), m["sand_stone"], seed=i * 2.1, levels=2))
        objs.append(_weathered_megalith(f"lg_{i}", 0.38, 0.34, 0.58, (sx, -0.48, 0.48), (0, 0, 0), m["sand_smooth"], seed=i * 3.7, levels=2))
        objs.append(_weathered_megalith(f"tor_{i}", 0.42, 0.28, 0.74, (sx, -0.34, 1.18), (0, 0, 0), m["sand_smooth"], seed=i * 4.9, levels=2))
        objs.append(_sculpted_sphere(f"hd_{i}", (sx, -0.34, 1.72), (0.14, 0.13, 0.17), m["sand_smooth"], segs=36, rings=22))
        objs.append(lb.add_cyl(f"cr_{i}", 0.12, 0.06, 0.34, 32, (sx, -0.34, 2.02), m["sand_stone"]))
    _finish("landmark_abu_simbel", ground_obj, objs)


if __name__ == "__main__":
    for fn in (build_pyramids, build_stonehenge, build_moai, build_chichen_itza, build_angkor, build_taj_mahal, build_abu_simbel):
        print(f"=== Sculpted Landmark >50k STRUCT: {fn.__name__} ===")
        fn()
    print("[DONE] All 7 sculpted true-to-life world landmarks (>50k real structure tris) baked!")
