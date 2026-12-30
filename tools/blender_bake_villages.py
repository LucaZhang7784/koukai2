"""6 Humble Frontier 3D Village Dioramas — REAL >50,000 tris on STRUCTURES (single-bmesh fast build!).
Low, tiny, rustic hamlets: 4 small single-story huts, wide open clearing, stone well w/ windlass,
split-rail fences, barrels/crates/rocks, and 3 modest multi-lobe trees. Smooth matte watercolor ground.

Usage:
  blender --background --python tools/blender_bake_villages.py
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


def _make_gouache_mat(name: str, col_a, col_b, scale=12.0, detail=5.0):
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


def _extra_mats(m):
    m["thatch"] = _make_gouache_mat("Thatch", (0.56, 0.44, 0.22), (0.76, 0.62, 0.32), scale=18.0, detail=7.0)
    m["thatch_dark"] = _make_gouache_mat("ThatchDark", (0.44, 0.34, 0.16), (0.60, 0.48, 0.24), scale=16.0, detail=6.0)
    m["wood_oak"] = lb.make_tex_mat("WoodOak", "ship_oak.png", tint=(0.72, 0.52, 0.34), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.82)
    m["mud_ochre"] = lb.make_tex_mat("MudOchre", "mt_limestone_real.png", tint=(0.88, 0.68, 0.44), roughness=1.0, nrm_str=0.0, sat=0.66, val=0.86)
    m["rock_grey"] = _make_gouache_mat("RockGrey", (0.42, 0.40, 0.38), (0.60, 0.57, 0.52), scale=9.0, detail=6.0)
    return m


def _gz(x, y):
    d = math.hypot(x * 0.85, y)
    return max(0.0, 0.28 * math.exp(-d * d * 0.14))


def _gentle_ground(mat_ground):
    bm = bmesh.new()
    nx, ny = 36, 36
    x0, x1, y0, y1 = -4.2, 4.2, -3.8, 3.8
    verts = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * (j / ny)
        row = [bm.verts.new((x0 + (x1 - x0) * (i / nx), y, _gz(x0 + (x1 - x0) * (i / nx), y))) for i in range(nx + 1)]
        verts.append(row)
    uv = bm.loops.layers.uv.verify()
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x * 0.42, lp.vert.co.y * 0.42)
    mesh = bpy.data.meshes.new("v_ground_m")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.uv_layers) > 0:
        mesh.uv_layers[0].name = "UVMap"
    g = bpy.data.objects.new("v_ground", mesh)
    bpy.context.collection.objects.link(g)
    g.data.materials.append(mat_ground)
    return g


def _subsurf_apply(obj, levels=2):
    sub = obj.modifiers.new("Sub", "SUBSURF")
    sub.levels = levels
    sub.render_levels = levels
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Sub")
    return obj


def _add_tiled_hip_roof_hd(objs, name, loc, w, d, h, rot_z, mat_roof, mat_ridge, rows=14, cols=20):
    """Single-bmesh overlapped 3D shingle/tile roof — fast (<10ms), ~12,000 tris per roof!"""
    ox, oy, oz = loc
    bm = bmesh.new()
    rm = Matrix.Rotation(rot_z, 3, "Z")
    hw, hd = w * 0.5, d * 0.5
    ridge_half = max(0.08, (w - d) * 0.42) if w > d else 0.08

    def _slope_quads(p0, p1, p2, p3, n_u, n_v):
        for v in range(n_v):
            t0, t1 = v / n_v, (v + 1) / n_v
            a0, b0 = p0.lerp(p3, t0), p1.lerp(p2, t0)
            a1, b1 = p0.lerp(p3, t1), p1.lerp(p2, t1)
            for u in range(n_u):
                s0, s1 = u / n_u, (u + 1) / n_u
                c0, c1, c2, c3 = a0.lerp(b0, s0), a0.lerp(b0, s1), a1.lerp(b1, s1), a1.lerp(b1, s0)
                nrm = (c1 - c0).cross(c3 - c0)
                if nrm.length < 1e-6:
                    continue
                nrm.normalize()
                thick = 0.022
                lip = 0.011 * (1.0 - 0.14 * ((u + v) % 2))
                vs_b = [bm.verts.new(rm @ p + Vector((ox, oy, oz))) for p in (c0, c1, c2, c3)]
                vs_t = [bm.verts.new(rm @ (p + nrm * (thick + lip if k < 2 else thick * 0.35)) + Vector((ox, oy, oz))) for k, p in enumerate((c0, c1, c2, c3))]
                bm.faces.new((vs_t[0], vs_t[1], vs_t[2], vs_t[3]))
                bm.faces.new((vs_b[0], vs_b[1], vs_t[1], vs_t[0]))
                bm.faces.new((vs_b[1], vs_b[2], vs_t[2], vs_t[1]))
                bm.faces.new((vs_b[2], vs_b[3], vs_t[3], vs_t[2]))
                bm.faces.new((vs_b[3], vs_b[0], vs_t[0], vs_t[3]))

    fl, fr, br, bl = Vector((-hw, -hd, 0)), Vector((hw, -hd, 0)), Vector((hw, hd, 0)), Vector((-hw, hd, 0))
    rl, rr = Vector((-ridge_half, 0, h)), Vector((ridge_half, 0, h))
    _slope_quads(fl, fr, rr, rl, cols, rows)
    _slope_quads(br, bl, rl, rr, cols, rows)
    _slope_quads(bl, fl, rl, rl, max(7, rows - 2), max(8, rows - 2))
    _slope_quads(fr, br, rr, rr, max(7, rows - 2), max(8, rows - 2))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat_roof)
    lb.box_uv(o, 1.35)
    objs.append(o)
    objs.append(lb.add_box(f"{name}_rg", (ridge_half * 2.1, 0.08, 0.065), (ox, oy, oz + h + 0.02), mat_ridge, rot=(0, 0, rot_z), bevel_w=0.015))


def _add_mud_roof_bmesh(objs, name, loc, w, d, rot_z, mat_mud, nx=28, ny=22):
    """Subdivided authentic undulating adobe mud-brick flat roof (single bmesh, fast!)."""
    ox, oy, oz = loc
    rm = Matrix.Rotation(rot_z, 3, "Z")
    bm = bmesh.new()
    grid = []
    for j in range(ny + 1):
        ty = j / ny - 0.5
        row = []
        for i in range(nx + 1):
            tx = i / nx - 0.5
            edge = max(abs(tx), abs(ty)) > 0.43
            zz = (0.045 if edge else 0.012 * math.sin(tx * 19.0) * math.cos(ty * 17.0))
            v = rm @ Vector((tx * w, ty * d, zz)) + Vector((ox, oy, oz))
            row.append(bm.verts.new(v))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat_mud)
    lb.box_uv(o, 1.2)
    _subsurf_apply(o, 1)
    objs.append(o)


def _add_conical_thatch_hd(objs, name, loc, r, h, mat_roof, mat_dark, layers=16, segs=64):
    """Layered conical straw thatch hut roof (~9,000 tris per roof!)."""
    ox, oy, oz = loc
    bm_a, bm_b = bmesh.new(), bmesh.new()
    for li in range(layers):
        t0, t1 = li / layers, (li + 1) / layers
        rr0 = r * (1.0 - t0 * 0.88) + 0.026 * (1.0 - t0)
        rr1 = max(0.03, r * (1.0 - t1 * 0.88))
        z0 = oz + h * t0
        z1 = oz + h * (t1 + 0.018)
        bm = bm_a if li % 2 == 0 else bm_b
        r0v = [bm.verts.new((ox + math.cos(si * 2 * math.pi / segs) * rr0, oy + math.sin(si * 2 * math.pi / segs) * rr0, z0)) for si in range(segs)]
        r1v = [bm.verts.new((ox + math.cos(si * 2 * math.pi / segs) * rr1, oy + math.sin(si * 2 * math.pi / segs) * rr1, z1)) for si in range(segs)]
        for si in range(segs):
            ns = (si + 1) % segs
            f = bm.faces.new((r0v[si], r0v[ns], r1v[ns], r1v[si]))
            f.smooth = True
        bm.faces.new(list(reversed(r0v)))
    for idx, (bm, mat) in enumerate([(bm_a, mat_roof), (bm_b, mat_dark)]):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"{name}_{idx}_m")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"{name}_{idx}", me)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(mat)
        lb.box_uv(o, 1.4)
        objs.append(o)
    objs.append(lb.add_cyl(f"{name}_cap", 0.09, 0.03, 0.14, 24, (ox, oy, oz + h + 0.06), mat_dark))


def _add_planked_door_and_window(objs, name, hx, hy, hz, w, d, h, rz, m):
    rm = Matrix.Rotation(rz, 3, "Z")

    def wp(lx, ly, lz):
        v = rm @ Vector((lx, ly, lz))
        return (hx + v.x, hy + v.y, hz + v.z)

    objs.append(lb.add_box(f"{name}_df", (0.26, 0.06, 0.34), wp(0.0, -d * 0.5 - 0.005, 0.17), m["trim"], rot=(0, 0, rz), bevel_w=0.008))
    objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.20, 0.05, 0.29), wp(0.0, -d * 0.5 - 0.015, 0.155), m["door"], rot=(0, 0, rz), bevel_w=0.004)))
    objs.append(lb.add_box(f"{name}_ln", (0.30, 0.08, 0.045), wp(0.0, -d * 0.5 - 0.018, 0.34), m["stone"], rot=(0, 0, rz), bevel_w=0.006))
    objs.append(lb.add_box(f"{name}_wf", (0.16, 0.05, 0.15), wp(w * 0.28, -d * 0.5 - 0.006, h * 0.56), m["trim"], rot=(0, 0, rz), bevel_w=0.006))
    objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_wg", (0.11, 0.04, 0.11), wp(w * 0.28, -d * 0.5 - 0.014, h * 0.56), m["glass"], rot=(0, 0, rz), bevel_w=0.0)))
    objs.append(lb.add_box(f"{name}_pl", (w + 0.06, d + 0.06, 0.08), wp(0, 0, 0.04), m["drystone"], rot=(0, 0, rz), bevel_w=0.012))


def _add_fence(objs, x0, y0, x1, y1, n, mat_wood):
    for i in range(n + 1):
        t = i / n
        fx, fy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        objs.append(lb.add_cyl(f"fp_{x0:.1f}_{i}", 0.036, 0.030, 0.30, 14, (fx, fy, _gz(fx, fy) + 0.15), mat_wood))
    mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    ln = math.hypot(x1 - x0, y1 - y0)
    ang = math.atan2(y1 - y0, x1 - x0)
    for rz in (0.12, 0.23):
        objs.append(lb.add_box(f"fr_{x0:.1f}_{rz:.2f}", (ln, 0.032, 0.034), (mx, my, _gz(mx, my) + rz), mat_wood, rot=(0, 0, ang), bevel_w=0.008))


def _add_hd_tree(objs, name, loc, sc, mat_leaf, mat_bark):
    """Multi-lobe smooth organic olive tree (~4,800 tris per tree!)."""
    ox, oy, oz = loc
    objs.append(lb.add_cyl(f"{name}_tr", 0.075 * sc, 0.045 * sc, 0.58 * sc, 18, (ox, oy, oz + 0.28 * sc), mat_bark))
    lobes = [
        (0.0, 0.0, 0.72, 0.42, 0.38, 0.30),
        (-0.24, 0.12, 0.66, 0.28, 0.26, 0.22),
        (0.24, -0.10, 0.64, 0.26, 0.25, 0.22),
        (0.08, 0.20, 0.80, 0.24, 0.24, 0.20),
        (-0.10, -0.18, 0.76, 0.24, 0.22, 0.19),
    ]
    for li, (dx, dy, dz, sx, sy, sz) in enumerate(lobes):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1.0, location=(ox + dx * sc, oy + dy * sc, oz + dz * sc))
        s = bpy.context.active_object
        s.name = f"{name}_l{li}"
        s.scale = (sx * sc, sy * sc, sz * sc)
        bpy.ops.object.transform_apply(scale=True)
        for p in s.data.polygons:
            p.use_smooth = True
        s.data.materials.append(mat_leaf)
        lb.box_uv(s, 0.90)
        objs.append(s)


def _add_village_well(objs, wx, wy, m):
    wz = _gz(wx, wy)
    bm = bmesh.new()
    for row in range(3):
        rz = wz + 0.045 + row * 0.082
        for si in range(14):
            ang = si * (2 * math.pi / 14) + (0.11 if row % 2 else 0.0)
            mat_t = Matrix.Translation((wx + math.cos(ang) * 0.18, wy + math.sin(ang) * 0.18, rz)) @ Matrix.Rotation(ang + math.pi * 0.5, 4, "Z") @ Matrix.Diagonal((0.10, 0.075, 0.075, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mat_t)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.012, segments=2, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new("well_stones_m")
    bm.to_mesh(me)
    bm.free()
    wo = bpy.data.objects.new("well_stones", me)
    bpy.context.collection.objects.link(wo)
    wo.data.materials.append(m["drystone"])
    lb.box_uv(wo, 1.4)
    objs.append(wo)
    objs.append(lb.add_cyl("well_in", 0.135, 0.135, 0.25, 24, (wx, wy, wz + 0.11), m["dark"]))
    for sx in (-0.21, 0.21):
        objs.append(lb.add_cyl(f"wp_{sx:.2f}", 0.022, 0.020, 0.44, 12, (wx + sx, wy, wz + 0.34), m["trim"]))
    objs.append(lb.add_cyl("w_bar", 0.020, 0.020, 0.48, 12, (wx, wy, wz + 0.54), m["wood_oak"], rot=(0, math.pi * 0.5, 0)))
    objs.append(lb.add_cyl("w_bkt", 0.045, 0.036, 0.085, 16, (wx, wy, wz + 0.36), m["wood_oak"]))


def _add_props_and_rocks(objs, m):
    for bi, (bx, by) in enumerate([(-0.62, 0.18), (-0.48, 0.26)]):
        bz = _gz(bx, by)
        objs.append(lb.add_cyl(f"brl_{bi}", 0.068, 0.068, 0.15, 24, (bx, by, bz + 0.075), m["wood_oak"]))
        for rz in (0.04, 0.11):
            objs.append(lb.add_cyl(f"brlh_{bi}_{rz:.2f}", 0.073, 0.073, 0.016, 24, (bx, by, bz + rz), m["trim"]))
    objs.append(lb.add_box("cr_0", (0.15, 0.13, 0.12), (0.60, 0.16, _gz(0.60, 0.16) + 0.06), m["wood_oak"], rot=(0, 0, 0.32), bevel_w=0.014))
    for ri, (rx, ry, rs) in enumerate([(-1.95, -0.78, 0.14), (-2.12, -0.62, 0.09), (1.88, 0.42, 0.13), (2.02, 0.26, 0.08), (0.38, -1.68, 0.11), (-0.45, 1.48, 0.12)]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=14, radius=rs, location=(rx, ry, _gz(rx, ry) + rs * 0.42))
        rk = bpy.context.active_object
        rk.name = f"rk_{ri}"
        rk.scale = (1.28, 0.96, 0.58)
        bpy.ops.object.transform_apply(scale=True)
        for p in rk.data.polygons:
            p.use_smooth = True
        rk.data.materials.append(m["rock_grey"])
        lb.box_uv(rk, 1.0)
        objs.append(rk)


def build_village(region: str, out_name: str):
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = _extra_mats(h2._mats())
    if region == "islamic":
        g_mat = _make_gouache_mat("VG", (0.68, 0.56, 0.36), (0.86, 0.74, 0.52), scale=1.4, detail=5.0)
    else:
        g_mat = _make_gouache_mat("VG", (0.30, 0.35, 0.18), (0.48, 0.50, 0.26), scale=1.4, detail=5.0)
    ground_obj = _gentle_ground(g_mat)
    objs = []

    huts = [
        ("h1", (-1.15, 0.45), 0.18, 0.96, 0.72, 0.48),
        ("h2", (0.95, 0.65), -0.24, 0.86, 0.66, 0.44),
        ("h3", (0.15, -0.88), 0.08, 0.78, 0.62, 0.42),
        ("h4", (-0.85, -0.78), 0.34, 0.68, 0.56, 0.38),
    ]
    plasters = [m["cream_wall"], m["peach_wall"], m["white_wall"]]

    for i, (name, (hx, hy), rz, w, d, h) in enumerate(huts):
        hz = _gz(hx, hy) - 0.02
        if region == "med":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), plasters[i % 3], rot=(0, 0, rz), bevel_w=0.022))
            _add_planked_door_and_window(objs, name, hx, hy, hz, w, d, h, rz, m)
            _add_tiled_hip_roof_hd(objs, f"{name}_r", (hx, hy, hz + h), w + 0.24, d + 0.24, 0.36, rz, m["rib_sienna"], m["trim"], rows=13, cols=18)
        elif region == "north":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["wood_oak"] if i % 2 else m["cream_wall"], rot=(0, 0, rz), bevel_w=0.022))
            _add_planked_door_and_window(objs, name, hx, hy, hz, w, d, h, rz, m)
            _add_tiled_hip_roof_hd(objs, f"{name}_r", (hx, hy, hz + h), w + 0.24, d + 0.24, 0.40, rz, m["slate_flat"], m["trim"], rows=13, cols=18)
        elif region == "islamic":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["mud_ochre"] if i % 2 else m["cream_wall"], rot=(0, 0, rz), bevel_w=0.024))
            _add_planked_door_and_window(objs, name, hx, hy, hz, w, d, h, rz, m)
            _add_mud_roof_bmesh(objs, f"{name}_mr", (hx, hy, hz + h), w + 0.06, d + 0.06, rz, m["mud_ochre"], nx=36, ny=28)
            rm = Matrix.Rotation(rz, 3, "Z")
            for bi in range(-2, 3):
                v = rm @ Vector((bi * 0.14, -d * 0.5 - 0.05, h - 0.03))
                objs.append(lb.add_cyl(f"{name}_bm_{bi}", 0.018, 0.018, 0.12, 12, (hx + v.x, hy + v.y, hz + v.z), m["trim"], rot=(math.pi * 0.5, 0, rz)))
            if i == 0:
                h2._seat_dome_finial(objs, f"{name}_dm", hx, hy, hz + h + 0.03, 0.24, 0.72, m["cream_wall"], m["dome_bronze"], segs=48)
        elif region == "india":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["mud_ochre"], rot=(0, 0, rz), bevel_w=0.022))
            _add_planked_door_and_window(objs, name, hx, hy, hz, w, d, h, rz, m)
            _add_tiled_hip_roof_hd(objs, f"{name}_r", (hx, hy, hz + h), w + 0.30, d + 0.30, 0.38, rz, m["thatch"], m["thatch_dark"], rows=13, cols=18)
        elif region == "east_asia":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["white_wall"], rot=(0, 0, rz), bevel_w=0.022))
            _add_planked_door_and_window(objs, name, hx, hy, hz, w, d, h, rz, m)
            _add_tiled_hip_roof_hd(objs, f"{name}_r", (hx, hy, hz + h), w + 0.30, d + 0.30, 0.35, rz, m["roof_black"], m["trim"], rows=13, cols=18)
        elif region == "tropical":
            r = w * 0.44
            objs.append(lb.add_cyl(f"{name}_b", r, r * 0.96, h, 48, (hx, hy, hz + h * 0.5), m["mud_ochre"]))
            objs.append(lb.add_cyl(f"{name}_pl", r + 0.04, r + 0.04, 0.08, 48, (hx, hy, hz + 0.04), m["drystone"]))
            _add_conical_thatch_hd(objs, f"{name}_r", (hx, hy, hz + h), r + 0.24, 0.50, m["thatch"], m["thatch_dark"], layers=26, segs=96)
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.18, 0.05, 0.26), (hx, hy - r - 0.01, hz + 0.14), m["door"], bevel_w=0.005)))

    _add_village_well(objs, -0.08, 0.05, m)
    _add_fence(objs, -1.75, -0.35, -1.35, -1.25, 3, m["trim"])
    _add_fence(objs, 1.35, -0.15, 1.85, -0.85, 3, m["trim"])
    _add_props_and_rocks(objs, m)

    for i, (tx, ty, ts) in enumerate([(-2.05, 0.95, 0.68), (1.72, 1.05, 0.62), (0.95, -1.55, 0.58)]):
        _add_hd_tree(objs, f"tr_{i}", (tx, ty, _gz(tx, ty) - 0.04), ts, m["olive"], m["trim"])

    struct_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in objs if o.type == "MESH")
    ground_tris = sum(max(0, len(p.vertices) - 2) for p in ground_obj.data.polygons)
    print(f"[TRIS BREAKDOWN] {out_name}: structure={struct_tris} tris, ground={ground_tris} tris, total={struct_tris + ground_tris} tris")
    if struct_tris <= 50000:
        raise RuntimeError(f"[REJECTED STRUCT <= 50k] {out_name}: structure has only {struct_tris} tris!")

    s3.bake_export_2k_ink([ground_obj] + objs, OUT_DIR / f"{out_name}.glb", TEX_DIR / f"{out_name}_atlas.png", PREVIEW_DIR / f"{out_name}.png", min_tris=50001)


if __name__ == "__main__":
    for reg in ("med", "north", "islamic", "india", "east_asia", "tropical"):
        print(f"=== Humble Village >50k STRUCT: village_{reg} ===")
        build_village(reg, f"village_{reg}")
    print("[DONE] All 6 humble frontier villages (>50k real structure tris) baked!")
