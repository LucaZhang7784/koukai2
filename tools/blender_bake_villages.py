"""6 Humble Frontier 3D Village Dioramas (LOW, TINY, RUSTIC hamlets — NOT dense multi-story cities!).
Just 3-4 small single-story huts/cottages, wide open clearing, rustic well/fence, 2-3 modest trees.
>=45k tris via smooth sculpted terrain + clean 2048x2048 Cycles OptiX GI + Soft Sepia Ink!

Usage:
  blender --background --python tools/blender_bake_villages.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
import bmesh

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_batch1_bespoke as b1
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _make_gouache_mat(name: str, col_a, col_b, scale=12.0, detail=5.0):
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


def _extra_mats(m):
    m["thatch"] = _make_gouache_mat("Thatch", (0.56, 0.44, 0.22), (0.76, 0.62, 0.32), scale=18.0, detail=7.0)
    m["wood_oak"] = lb.make_tex_mat("WoodOak", "ship_oak.png", tint=(0.72, 0.52, 0.34), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.82)
    m["mud_ochre"] = lb.make_tex_mat("MudOchre", "mt_limestone_real.png", tint=(0.88, 0.68, 0.44), roughness=1.0, nrm_str=0.0, sat=0.66, val=0.86)
    return m


def _gentle_ground(mat_ground):
    """Low, gentle rolling meadow clearing (NO steep fortress cliff!)."""
    bm = bmesh.new()
    nx, ny = 40, 40
    x0, x1, y0, y1 = -4.2, 4.2, -3.8, 3.8
    verts = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * (j / ny)
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * (i / nx)
            d = math.hypot(x * 0.85, y)
            z = max(0.0, 0.28 * math.exp(-d * d * 0.14))
            row.append(bm.verts.new((x, y, z)))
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
    sub = g.modifiers.new("Sub", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.context.view_layer.objects.active = g
    bpy.ops.object.modifier_apply(modifier="Sub")
    return g


def _gz(x, y):
    d = math.hypot(x * 0.85, y)
    return max(0.0, 0.28 * math.exp(-d * d * 0.14))


def _add_fence(objs, x0, y0, x1, y1, n, mat_wood):
    for i in range(n + 1):
        t = i / n
        fx, fy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        objs.append(lb.add_cyl(f"fp_{x0:.1f}_{i}", 0.032, 0.028, 0.28, 6, (fx, fy, _gz(fx, fy) + 0.14), mat_wood))
    mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    ln = math.hypot(x1 - x0, y1 - y0)
    ang = math.atan2(y1 - y0, x1 - x0)
    for rz in (0.12, 0.22):
        objs.append(lb.add_box(f"fr_{x0:.1f}_{rz:.2f}", (ln, 0.03, 0.03), (mx, my, _gz(mx, my) + rz), mat_wood, rot=(0, 0, ang), bevel_w=0.004))


def build_village(region: str, out_name: str):
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = _extra_mats(h2._mats())
    if region == "islamic":
        g_mat = _make_gouache_mat("VG", (0.68, 0.56, 0.36), (0.86, 0.74, 0.52), scale=1.4, detail=5.0)
    else:
        g_mat = _make_gouache_mat("VG", (0.30, 0.35, 0.18), (0.48, 0.50, 0.26), scale=1.4, detail=5.0)
    objs = [_gentle_ground(g_mat)]

    # Just 3-4 tiny, low, humble single-story huts scattered loosely across an open clearing!
    huts = [
        ("h1", (-1.15, 0.45), 0.18, 0.96, 0.72, 0.48),
        ("h2", (0.95, 0.65), -0.24, 0.86, 0.66, 0.44),
        ("h3", (0.15, -0.88), 0.08, 0.78, 0.62, 0.42),
        ("h4", (-0.85, -0.78), 0.34, 0.68, 0.56, 0.38),
    ]
    plasters = [m["cream_wall"], m["peach_wall"], m["white_wall"]]
    rib_roofs = [m["rib_sienna"], m["rib_clay"], m["rib_rose"]]

    for i, (name, (hx, hy), rz, w, d, h) in enumerate(huts):
        hz = _gz(hx, hy) - 0.02
        if region == "med":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), plasters[i % 3], rot=(0, 0, rz), bevel_w=0.015))
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.20, 0.05, 0.30), (hx, hy - d * 0.5 - 0.01, hz + 0.16), m["door"], rot=(0, 0, rz), bevel_w=0.0)))
            rf = b1.add_hipped_roof(f"{name}_r", w + 0.22, d + 0.22, 0.34, (hx, hy, hz + h), m["lisbon_sienna"], uv_scale=1.45)
            rf.rotation_euler.z = rz
            objs.append(rf)
        elif region == "north":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["wood_oak"] if i % 2 else m["cream_wall"], rot=(0, 0, rz), bevel_w=0.015))
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.20, 0.05, 0.30), (hx, hy - d * 0.5 - 0.01, hz + 0.16), m["door"], rot=(0, 0, rz), bevel_w=0.0)))
            rf = b1.add_hipped_roof(f"{name}_r", w + 0.22, d + 0.22, 0.38, (hx, hy, hz + h), m["slate_flat"], uv_scale=1.2)
            rf.rotation_euler.z = rz
            objs.append(rf)
        elif region == "islamic":
            # Low simple flat-roofed mud-brick desert huts (no tall castle towers!)
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["mud_ochre"] if i % 2 else m["cream_wall"], rot=(0, 0, rz), bevel_w=0.016))
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.20, 0.05, 0.30), (hx, hy - d * 0.5 - 0.01, hz + 0.16), m["door"], rot=(0, 0, rz), bevel_w=0.0)))
            if i == 0:
                h2._seat_dome_finial(objs, f"{name}_dm", hx, hy, hz + h, 0.24, 0.72, m["cream_wall"], m["dome_bronze"], segs=16)
        elif region == "india":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["mud_ochre"], rot=(0, 0, rz), bevel_w=0.015))
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.20, 0.05, 0.30), (hx, hy - d * 0.5 - 0.01, hz + 0.16), m["door"], rot=(0, 0, rz), bevel_w=0.0)))
            rf = b1.add_hipped_roof(f"{name}_r", w + 0.28, d + 0.28, 0.38, (hx, hy, hz + h), m["thatch"], uv_scale=1.65)
            rf.rotation_euler.z = rz
            objs.append(rf)
        elif region == "east_asia":
            objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["white_wall"], rot=(0, 0, rz), bevel_w=0.015))
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.20, 0.05, 0.30), (hx, hy - d * 0.5 - 0.01, hz + 0.16), m["door"], rot=(0, 0, rz), bevel_w=0.0)))
            rf = b1.add_hipped_roof(f"{name}_r", w + 0.28, d + 0.28, 0.34, (hx, hy, hz + h), m["roof_black"], uv_scale=1.35)
            rf.rotation_euler.z = rz
            objs.append(rf)
        elif region == "tropical":
            # Tiny round conical thatch huts!
            r = w * 0.44
            objs.append(lb.add_cyl(f"{name}_b", r, r * 0.96, h, 20, (hx, hy, hz + h * 0.5), m["mud_ochre"]))
            objs.append(lb.add_cyl(f"{name}_r", r + 0.22, 0.04, 0.48, 20, (hx, hy, hz + h + 0.22), m["thatch"]))
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_d", (0.18, 0.05, 0.26), (hx, hy - r - 0.01, hz + 0.14), m["door"], bevel_w=0.0)))

    # Rustic stone well + short wooden split-rail fence
    wz = _gz(-0.08, 0.05)
    objs.append(lb.add_cyl("well", 0.20, 0.18, 0.24, 14, (-0.08, 0.05, wz + 0.12), m["drystone"]))
    objs.append(lb.add_cyl("well_in", 0.14, 0.14, 0.26, 12, (-0.08, 0.05, wz + 0.12), m["dark"]))
    _add_fence(objs, -1.75, -0.35, -1.35, -1.25, 3, m["trim"])
    _add_fence(objs, 1.35, -0.15, 1.85, -0.85, 3, m["trim"])

    # Just 3 small modest trees (no towering wall of cypresses!)
    for i, (tx, ty, ts) in enumerate([(-2.05, 0.95, 0.68), (1.72, 1.05, 0.62), (0.95, -1.55, 0.58)]):
        objs += lb.add_olive_tree(f"tr_{i}", (tx, ty, _gz(tx, ty) - 0.04), ts, m["olive"], m["trim"])

    s3.bake_export_2k_ink(objs, OUT_DIR / f"{out_name}.glb", TEX_DIR / f"{out_name}_atlas.png", PREVIEW_DIR / f"{out_name}.png")


if __name__ == "__main__":
    for reg in ("med", "north", "islamic", "india", "east_asia", "tropical"):
        print(f"=== Humble Village: village_{reg} ===")
        build_village(reg, f"village_{reg}")
    print("[DONE] All 6 humble frontier villages baked!")
