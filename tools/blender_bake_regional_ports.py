"""Batch Route A Cycles OptiX GI+AO baker for ALL regional port dioramas.

Builds 5 distinct architectural styles matching the approved Lisbon golden template (c0661fe):
  - euro      (Mediterranean / Southern Europe: stone belltower + 3D terracotta barrel-tile village)
  - north     (Northern Europe / Baltic: stepped-gable guildhall + slate-blue roofs + dark pines)
  - islamic   (Ottoman / Middle East: sandstone dome + tall minaret + flat arched terraces + palms)
  - india     (India / Spice Coast: warm-ochre bulbous domes + chhatri pavilions + lush foliage)
  - east_asia (East Asia: 3-tier upturned-eave pagoda + jade-slate tiled roofs + vermilion columns)
  - adobe     (Africa / New World / Tropical: sun-baked ochre adobe fort + flat beamed houses + palms)

Every GLB is exported as ONE single baked primitive (1 draw call), with:
  - Roughness=1.0, Specular=0.0 (matte Morandi gouache on cotton paper, zero plastic glare!)
  - Subtle watercolor cotton-paper tooth + cool sepia-lavender AO
  - Curved seawall + wooden harbor pier + organic sloping hillside ready for radial alpha feathering

Usage:
  blender --background --python tools/blender_bake_regional_ports.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TEX_DIR = ROOT / "web" / "assets" / "art" / "3d"
OUT_DIR = TEX_DIR / "glb"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_tex_mat(
    name: str,
    filename: str,
    tint=(1.0, 1.0, 1.0),
    nrm_filename: str | None = None,
    nrm_str=0.0,
    sat=0.78,
    val=0.95,
) -> bpy.types.Material:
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

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(TEX_DIR / filename))
    img.pack()
    tex.image = img
    src = tex.outputs["Color"]
    if sat != 1.0 or val != 1.0:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        hsv.inputs["Value"].default_value = val
        nt.links.new(src, hsv.inputs["Color"])
        src = hsv.outputs["Color"]
    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(src, mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(src, bsdf.inputs["Base Color"])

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


def make_solid_mat(name: str, rgb, metallic=0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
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
    slope = max(0.0, (y + 1.8) * 0.22) + max(0.0, (x + 0.3) * 0.07)
    ridge = 0.62 * math.exp(-((x - 1.0) ** 2 / 7.5 + (y - 2.0) ** 2 / 6.0))
    t_dist = math.hypot((x + 1.05) * 0.72, (y + 0.65) * 0.85)
    terrace_w = max(0.0, min(1.0, 1.0 - t_dist / 1.9))
    base_h = 0.22 + slope + ridge
    h = base_h * (1.0 - terrace_w * 0.78) + 0.34 * (terrace_w * 0.78)
    h += 0.07 * math.sin(x * 0.9 + 0.4) * math.cos(y * 0.8 - 0.3)
    ang = math.atan2(y - 0.65, x)
    wobble = 1.0 + 0.08 * math.sin(ang * 5.0 + 0.6) + 0.05 * math.cos(ang * 3.0 - 0.4)
    rx = x / (3.95 * wobble)
    ry = (y - 0.72) / (3.40 * wobble)
    r = math.hypot(rx, ry)
    if r > 0.58:
        t = min(1.0, (r - 0.58) / 0.28)
        s = t * t * (3.0 - 2.0 * t)
        h = h * (1.0 - s) + (-1.05) * s
    if y < -1.25:
        ft = min(1.0, (-1.25 - y) / 1.15)
        fs = ft * ft * (3.0 - 2.0 * ft)
        h = h * (1.0 - fs) + (-0.95) * fs
    return h


def add_box(name, size, loc, mat, rot=(0, 0, 0), uv_scale=0.55, bevel_w=0.018):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel_w > 0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = min(bevel_w, min(size) * 0.16)
        b.segments = 1
        bpy.ops.object.modifier_apply(modifier="Bevel")
    o.data.materials.append(mat)
    box_uv(o, uv_scale)
    return o


def add_cyl(name, r1, r2, h, segs, loc, mat, rot=(0, 0, 0), uv_scale=0.65):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = segs >= 10
    box_uv(o, uv_scale)
    return o


def add_dome(name, r, loc, mat, stretch_z=1.0, segs=16, rings=10):
    """Authentic pointed ogee/Mughal-Ottoman dome profile (NEVER a plain smooth sphere!)."""
    ox, oy, oz = loc
    bm = bmesh.new()
    # Lathe profile from base (t=0) up to pointed ogive apex (t=1)
    profile = [
        (0.00, 0.90),  # seated collar on drum
        (0.18, 1.02),  # gentle Mughal bulge
        (0.42, 0.98),
        (0.64, 0.80),
        (0.82, 0.50),
        (0.94, 0.20),
        (1.00, 0.00),  # crisp pointed apex
    ]
    rings_v = []
    for t, rad in profile[:-1]:
        ring = []
        z = t * r * 1.28 * stretch_z
        for i in range(segs):
            ang = (i / segs) * math.pi * 2.0
            # Subtle vertical architectural stone rib (gadrooning) every segment
            rib = 1.0 + 0.045 * (1.0 if i % 2 == 0 else -0.6) * (1.0 - t * 0.65)
            rr = r * rad * rib
            ring.append(bm.verts.new((math.cos(ang) * rr, math.sin(ang) * rr, z)))
        rings_v.append(ring)
    apex = bm.verts.new((0.0, 0.0, r * 1.34 * stretch_z))
    for k in range(len(rings_v) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings_v[k][i], rings_v[k][ni], rings_v[k + 1][ni], rings_v[k + 1][i]))
            f.smooth = False  # faceted ribbed gouache look matching port_002.png!
    top_r = rings_v[-1]
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((top_r[i], top_r[ni], apex))
        f.smooth = False
    mesh = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = (ox, oy, oz)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    box_uv(o, 0.72)
    return o


def add_islamic_dome_assembly(objs, name, r, loc, mat_dome, mat_stone, mat_glass, mat_gold):
    """Complete authentic Islamic/Mughal dome assembly: windowed cylindrical drum + ribbed pointed dome + lotus finial."""
    ox, oy, oz = loc
    drum_h = r * 0.42
    drum_r = r * 0.90
    objs.append(add_cyl(f"{name}_drum", drum_r, drum_r, drum_h, 12, (ox, oy, oz + drum_h * 0.5), mat_stone))
    objs.append(add_cyl(f"{name}_corn", drum_r * 1.07, drum_r * 1.07, 0.08, 12, (ox, oy, oz + drum_h + 0.02), mat_stone))
    # Ring of recessed dark clerestory arched windows around the drum!
    for i in range(8):
        ang = i * (math.pi * 2.0 / 8.0)
        wx = ox + math.cos(ang) * (drum_r + 0.01)
        wy = oy + math.sin(ang) * (drum_r + 0.01)
        objs.append(add_box(f"{name}_dw_{i}", (0.06, 0.14, drum_h * 0.56), (wx, wy, oz + drum_h * 0.46), mat_glass, rot=(0, 0, ang), bevel_w=0.004))
    dome_z = oz + drum_h + 0.04
    objs.append(add_dome(f"{name}_d", r, (ox, oy, dome_z), mat_dome, stretch_z=1.0, segs=16))
    apex_z = dome_z + r * 1.32
    # Stepped brass finial (alam)
    objs.append(add_cyl(f"{name}_fb", 0.12, 0.06, 0.14, 8, (ox, oy, apex_z + 0.05), mat_gold))
    objs.append(add_cyl(f"{name}_fs", 0.032, 0.012, 0.42, 8, (ox, oy, apex_z + 0.30), mat_gold))
    return objs


def add_terrain_and_pier(mat_meadow, mat_cobble, mat_stone, mat_drystone, mat_wood, mat_trim, mat_lantern):
    objs = []
    bm = bmesh.new()
    nx, ny = 38, 34
    x0, x1, y0, y1 = -5.0, 5.0, -3.2, 4.7
    verts = []
    for j in range(ny + 1):
        row = []
        y = y0 + (y1 - y0) * (j / ny)
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * (i / nx)
            row.append(bm.verts.new((x, y, hill_height(x, y))))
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
    hill = bpy.data.objects.new("hillside_terrain", mesh)
    bpy.context.collection.objects.link(hill)
    hill.data.materials.append(mat_meadow)
    objs.append(hill)

    # Winding cobblestone path
    pts = [(-0.85, -1.75), (-0.42, -1.10), (0.20, -0.50), (0.58, 0.30), (0.70, 1.15), (0.25, 1.90)]
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        ang = math.atan2(seg.y, seg.x)
        objs.append(add_box(f"path_{i}", (seg.length + 0.3, 0.70, 0.14), (mid.x, mid.y, hill_height(mid.x, mid.y) + 0.04), mat_cobble, rot=(0, 0, ang), uv_scale=0.65, bevel_w=0.01))

    # Curved dry-stone harbor seawall
    wpts = [(-2.85, -1.55), (-2.05, -1.78), (-1.15, -1.90), (-0.25, -1.84), (0.70, -1.70), (1.70, -1.48), (2.55, -1.18)]
    for i in range(len(wpts) - 1):
        p0, p1 = Vector(wpts[i]), Vector(wpts[i + 1])
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        ang = math.atan2(seg.y, seg.x)
        z = hill_height(mid.x, mid.y) - 0.12
        objs.append(add_box(f"quay_{i}", (seg.length + 0.18, 0.36, 0.90), (mid.x, mid.y, z), mat_drystone, rot=(0, 0, ang), uv_scale=0.58))
        objs.append(add_box(f"qcap_{i}", (seg.length + 0.22, 0.44, 0.10), (mid.x, mid.y, z + 0.47), mat_stone, rot=(0, 0, ang), uv_scale=0.62))

    # Wooden harbor pier
    objs.append(add_box("pier_deck", (1.28, 1.85, 0.14), (-0.82, -2.62, 0.18), mat_wood, uv_scale=0.65))
    for px in (-1.34, -0.30):
        for py in (-2.05, -2.62, -3.28):
            objs.append(add_cyl(f"pp_{px:.1f}_{py:.1f}", 0.085, 0.078, 1.15, 8, (px, py, -0.22), mat_trim))
            objs.append(add_cyl(f"pb_{px:.1f}_{py:.1f}", 0.095, 0.082, 0.22, 8, (px, py, 0.36), mat_trim))
    objs.append(add_cyl("lamp_post", 0.04, 0.032, 1.05, 8, (-1.32, -3.38, 0.78), mat_trim))
    objs.append(add_box("lamp_glow", (0.16, 0.16, 0.22), (-1.32, -3.38, 1.32), mat_lantern))
    objs.append(add_box("crate", (0.28, 0.26, 0.24), (-0.42, -2.95, 0.37), mat_wood, rot=(0, 0, 0.25)))
    objs.append(add_cyl("barrel", 0.11, 0.10, 0.28, 8, (-0.45, -2.62, 0.39), mat_trim))
    return objs


def add_pitched_house(name, loc, rot_z, w, d, h, mat_wall, mat_roof, mat_trim, mat_dark, corrugated=True, upturned=False):
    objs = []
    ox, oy, oz = loc
    rm_z = Matrix.Rotation(rot_z, 4, "Z")

    def place(o, lx, ly, lz, lrot=(0, 0, 0)):
        o.location = Vector((ox, oy, oz)) + (rm_z @ Vector((lx, ly, lz)))
        o.rotation_euler = (lrot[0], lrot[1], lrot[2] + rot_z)
        objs.append(o)
        return o

    place(add_box(f"{name}_base", (w * 1.04, d * 1.04, 1.15), (0, 0, 0), mat_wall, uv_scale=0.52), 0, 0, -0.44)
    place(add_box(f"{name}_body", (w, d, h), (0, 0, 0), mat_wall, uv_scale=0.46), 0, 0, h * 0.5 + 0.08)
    place(add_box(f"{name}_belt", (w + 0.06, d + 0.06, 0.06), (0, 0, 0), mat_trim), 0, 0, h * 0.54)
    for px in (-w * 0.49, w * 0.49):
        for py in (-d * 0.49, d * 0.49):
            place(add_box(f"{name}_p_{px:.1f}_{py:.1f}", (0.07, 0.07, h + 0.04), (0, 0, 0), mat_trim, bevel_w=0.008), px, py, h * 0.5 + 0.08)

    bm = bmesh.new()
    rh = max(0.46, d * (0.64 if upturned else 0.54))
    oh = 0.28 if upturned else 0.16
    hw, hd = w * 0.5 + oh, d * 0.5 + oh
    eave_lift = 0.14 if upturned else 0.0
    v0 = bm.verts.new((-hw, -hd, eave_lift))
    v1 = bm.verts.new((hw, -hd, eave_lift))
    v2 = bm.verts.new((hw, hd, eave_lift))
    v3 = bm.verts.new((-hw, hd, eave_lift))
    v4 = bm.verts.new((-hw, 0, rh))
    v5 = bm.verts.new((hw, 0, rh))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v0, v4, v3))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v3, v2, v1, v0))

    if corrugated:
        # Exact approved Lisbon golden recipe: 4 stepped overlapping courses,
        # lifted bottom lip (0.042) with capped drop faces for crisp AO shadows + organic variation!
        sl = math.hypot(hd, rh - eave_lift)
        n_cols = max(8, int((hw * 2.0) / 0.16))
        n_rows = 4
        rw = (hw * 2.0) / n_cols
        rib_r = rw * 0.34
        for side in (-1.0, 1.0):
            ny = side * (rh - eave_lift) / sl
            nz = hd / sl
            for ci in range(n_cols):
                cx = -hw + (ci + 0.5) * rw
                for row in range(n_rows):
                    t0, t1 = row / n_rows, (row + 1) / n_rows
                    yt, zt = side * hd * t0, rh + (eave_lift - rh) * t0
                    yb, zb = side * hd * t1, rh + (eave_lift - rh) * t1
                    xl, xr = cx - rw * 0.44, cx + rw * 0.44
                    h_var = 1.0 + 0.12 * math.sin(ci * 2.3 + row * 1.7 + ox * 3.1)
                    lip_top = 0.012
                    lip_bot = 0.042
                    rtl = bm.verts.new((xl, yt + ny * 0.008, zt + nz * 0.008))
                    rtm = bm.verts.new((cx, yt + ny * (rib_r * 0.65 * h_var + lip_top), zt + nz * (rib_r * 0.65 * h_var + lip_top)))
                    rtr = bm.verts.new((xr, yt + ny * 0.008, zt + nz * 0.008))
                    rbl = bm.verts.new((xl, yb + ny * 0.016, zb + nz * 0.016))
                    rbm = bm.verts.new((cx, yb + ny * (rib_r * 0.85 * h_var + lip_bot), zb + nz * (rib_r * 0.85 * h_var + lip_bot)))
                    rbr = bm.verts.new((xr, yb + ny * 0.016, zb + nz * 0.016))
                    rdl = bm.verts.new((xl, yb, zb))
                    rdm = bm.verts.new((cx, yb, zb))
                    rdr = bm.verts.new((xr, yb, zb))
                    if side < 0:
                        for f in (
                            bm.faces.new((rtl, rbl, rbm, rtm)),
                            bm.faces.new((rtm, rbm, rbr, rtr)),
                        ):
                            f.smooth = True
                        bm.faces.new((rbl, rdl, rdm, rbm))
                        bm.faces.new((rbm, rdm, rdr, rbr))
                    else:
                        for f in (
                            bm.faces.new((rtm, rbm, rbl, rtl)),
                            bm.faces.new((rtr, rbr, rbm, rtm)),
                        ):
                            f.smooth = True
                        bm.faces.new((rbm, rdm, rdl, rbl))
                        bm.faces.new((rbr, rdr, rdm, rbm))

    rm = bpy.data.meshes.new(f"{name}_rm")
    bm.to_mesh(rm)
    bm.free()
    ro = bpy.data.objects.new(f"{name}_roof", rm)
    bpy.context.collection.objects.link(ro)
    ro.data.materials.append(mat_roof)
    box_uv(ro, 0.56)
    place(ro, 0, 0, h + 0.06)

    # Individual rounded ridge-cap tiles matching Lisbon golden template
    n_ridge = max(6, int((hw * 2.0) / 0.22))
    r_step = (hw * 2.02) / n_ridge
    for ri in range(n_ridge):
        rx = -hw * 1.01 + (ri + 0.5) * r_step
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.066, depth=r_step * 1.08, location=(0, 0, 0), rotation=(0, math.pi * 0.5, 0))
        rc = bpy.context.active_object
        rc.name = f"{name}_rcap_{ri}"
        rc.scale = (1.0, 1.0, 0.85)
        bpy.ops.object.transform_apply(scale=True)
        for p in rc.data.polygons:
            p.use_smooth = True
        rc.data.materials.append(mat_roof)
        box_uv(rc, 0.85)
        # Cylinder is already rotated horizontally along X; pass (0, 0, 0) local rot!
        place(rc, rx, 0, h + 0.08 + rh + 0.015, (0, 0, 0))
    for wx in (-w * 0.24, w * 0.24):
        place(add_box(f"{name}_wf_{wx:.1f}", (0.16, 0.06, 0.24), (0, 0, 0), mat_dark, bevel_w=0.004), wx, -d * 0.50, h * 0.64)
        place(add_box(f"{name}_wb_{wx:.1f}", (0.16, 0.06, 0.24), (0, 0, 0), mat_dark, bevel_w=0.004), wx, d * 0.50, h * 0.64)
    return objs


def add_flat_house(name, loc, rot_z, w, d, h, mat_wall, mat_trim, mat_dark, mat_accent):
    objs = []
    ox, oy, oz = loc
    rm_z = Matrix.Rotation(rot_z, 4, "Z")

    def place(o, lx, ly, lz):
        o.location = Vector((ox, oy, oz)) + (rm_z @ Vector((lx, ly, lz)))
        o.rotation_euler = (0, 0, rot_z)
        objs.append(o)
        return o

    place(add_box(f"{name}_base", (w * 1.04, d * 1.04, 1.15), (0, 0, 0), mat_wall, uv_scale=0.52), 0, 0, -0.44)
    place(add_box(f"{name}_body", (w, d, h), (0, 0, 0), mat_wall, uv_scale=0.46), 0, 0, h * 0.5 + 0.08)
    place(add_box(f"{name}_parapet", (w + 0.08, d + 0.08, 0.14), (0, 0, 0), mat_accent, uv_scale=0.6), 0, 0, h + 0.12)
    for wx in (-w * 0.24, w * 0.24):
        place(add_box(f"{name}_wf_{wx:.1f}", (0.16, 0.06, 0.26), (0, 0, 0), mat_dark, bevel_w=0.004), wx, -d * 0.50, h * 0.62)
        place(add_box(f"{name}_wb_{wx:.1f}", (0.16, 0.06, 0.26), (0, 0, 0), mat_dark, bevel_w=0.004), wx, d * 0.50, h * 0.62)
    return objs


def add_cypress(name, loc, height, mat_foliage, mat_bark):
    objs = []
    ox, oy, oz = loc
    objs.append(add_cyl(f"{name}_tr", 0.07, 0.05, 0.55, 8, (ox, oy, oz + 0.15), mat_bark))
    for i, (dz, rx, ry, rz) in enumerate([(0.32, 0.28, 0.28, 0.42), (0.58, 0.22, 0.22, 0.44), (0.84, 0.14, 0.14, 0.34)]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(ox, oy, oz + 0.26 + height * dz))
        s = bpy.context.active_object
        s.name = f"{name}_l{i}"
        s.scale = (rx, ry, height * rz)
        bpy.ops.object.transform_apply(scale=True)
        for p in s.data.polygons:
            p.use_smooth = True
        s.data.materials.append(mat_foliage)
        box_uv(s, 0.9)
        objs.append(s)
    return objs


def add_olive(name, loc, scale, mat_foliage, mat_bark):
    objs = []
    ox, oy, oz = loc
    objs.append(add_cyl(f"{name}_tr", 0.09 * scale, 0.055 * scale, 0.68 * scale, 8, (ox, oy, oz + 0.26 * scale), mat_bark))
    for i, (cx, cy, cz, r) in enumerate([(0, 0, 0.76, 0.42), (-0.28, -0.10, 0.64, 0.30), (0.26, 0.12, 0.68, 0.31), (0.06, -0.24, 0.62, 0.27)]):
        c = Vector((ox + cx * scale, oy + cy * scale, oz + cz * scale))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r * scale, location=c)
        b = bpy.context.active_object
        b.name = f"{name}_c{i}"
        b.scale = (1.16, 1.08, 0.74)
        bpy.ops.object.transform_apply(scale=True)
        for p in b.data.polygons:
            p.use_smooth = True
        b.data.materials.append(mat_foliage)
        box_uv(b, 0.9)
        objs.append(b)
    return objs


def add_palm(name, loc, height, mat_foliage, mat_bark):
    objs = []
    ox, oy, oz = loc
    objs.append(add_cyl(f"{name}_tr", 0.10, 0.06, height, 8, (ox, oy, oz + height * 0.48), mat_bark, rot=(0.06, 0.05, 0)))
    top = Vector((ox + 0.08, oy - 0.06, oz + height * 0.94))
    for i in range(6):
        ang = i * (math.pi * 2.0 / 6.0)
        fr = add_box(f"{name}_fr_{i}", (0.78, 0.26, 0.06), (top.x + math.cos(ang) * 0.38, top.y + math.sin(ang) * 0.38, top.z - 0.06), mat_foliage, rot=(0.0, 0.38, ang), bevel_w=0.015)
        objs.append(fr)
    return objs


def setup_cycles(sun_col=(1.0, 0.91, 0.76), sky_col=(0.58, 0.68, 0.80)):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.refresh_devices()
    for dev_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev_type
            for d in prefs.devices:
                d.use = (d.type == dev_type)
            if any(d.use for d in prefs.devices):
                scene.cycles.device = "GPU"
                break
        except Exception:
            pass
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.08

    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (sky_col[0], sky_col[1], sky_col[2], 1.0)
    bg.inputs["Strength"].default_value = 0.88

    sd = bpy.data.lights.new("SunKey", type="SUN")
    sd.energy = 3.10
    sd.color = sun_col
    sd.angle = math.radians(5.5)
    sun = bpy.data.objects.new("SunKey", sd)
    sun.rotation_euler = (math.radians(50), math.radians(-10), math.radians(-38))
    bpy.context.collection.objects.link(sun)


def bake_and_export(all_objs, out_name: str):
    scene = bpy.context.scene
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_objs:
        if o.type == "MESH":
            o.select_set(True)
    bpy.context.view_layer.objects.active = all_objs[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = f"PortBaked_{out_name}"

    me = joined.data
    orig_uv_name = me.uv_layers[0].name
    bake_uv = me.uv_layers.new(name="BakeUV")
    me.uv_layers.active = bake_uv
    bake_uv.active_render = False

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(78), island_margin=0.0012, scale_to_bounds=True)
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

    res = 1536
    img_diff = bpy.data.images.new(f"Diff_{out_name}", width=res, height=res, alpha=False)
    img_diff.colorspace_settings.name = "sRGB"
    img_ao = bpy.data.images.new(f"AO_{out_name}", width=res, height=res, alpha=False)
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

    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 5
    scene.render.bake.use_clear = True
    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined

    bpy.ops.object.bake(type="DIFFUSE")
    for nt, tn in temp_nodes:
        tn.image = img_ao
        nt.nodes.active = tn
    scene.cycles.samples = 16
    bpy.ops.object.bake(type="AO")

    diff = np.array(img_diff.pixels[:], dtype=np.float32).reshape((res, res, 4))
    ao = np.array(img_ao.pixels[:], dtype=np.float32).reshape((res, res, 4))[:, :, 0:1]
    ao_tint = np.array([0.78, 0.74, 0.80], dtype=np.float32).reshape((1, 1, 3))
    ao_mix = ao_tint + (1.0 - ao_tint) * np.clip(ao ** 0.88, 0.0, 1.0)
    out_rgb = np.clip(diff[:, :, :3] * ao_mix, 0.0, 1.0)
    rng = np.random.default_rng(1522 + hash(out_name) % 997)
    grain = rng.normal(0.0, 0.015, size=(res, res, 1)).astype(np.float32)
    out_rgb = np.clip(out_rgb * 0.96 + 0.032 + grain, 0.0, 1.0)

    out_atlas = TEX_DIR / f"{out_name}_baked_atlas.png"
    final_img = bpy.data.images.new(f"Final_{out_name}", width=res, height=res, alpha=False)
    rgba = np.ones((res, res, 4), dtype=np.float32)
    rgba[:, :, :3] = out_rgb
    final_img.pixels.foreach_set(rgba.ravel())
    final_img.filepath_raw = str(out_atlas)
    final_img.file_format = "PNG"
    final_img.save()

    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers[0].name = "UVMap"
    me.uv_layers[0].active = True
    me.uv_layers[0].active_render = True

    bmat = bpy.data.materials.new(f"BakedMat_{out_name}")
    bmat.use_nodes = True
    nt = bmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    loaded = bpy.data.images.load(str(out_atlas))
    loaded.colorspace_settings.name = "sRGB"
    loaded.pack()
    tex.image = loaded
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    joined.data.materials.clear()
    joined.data.materials.append(bmat)

    out_glb = OUT_DIR / f"{out_name}.glb"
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
    print(f"[OK] {out_glb.name} ({out_glb.stat().st_size / 1024:.1f} KB)")


def build_style(style: str):
    clear_scene()
    if style == "north":
        setup_cycles(sun_col=(0.94, 0.94, 0.98), sky_col=(0.60, 0.68, 0.78))
    elif style in ("islamic", "adobe"):
        setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    else:
        setup_cycles()

    mat_meadow = make_tex_mat("Meadow", "mt_meadow_real.png", tint=(0.48, 0.50, 0.34), sat=0.72, val=0.92)
    if style in ("islamic", "adobe"):
        mat_meadow = make_tex_mat("Meadow", "mt_ochre_real.png", tint=(0.76, 0.68, 0.50), sat=0.58, val=0.88)
    mat_cobble = make_tex_mat("Cobble", "mt_cobble_real.png", tint=(0.94, 0.88, 0.78), sat=0.80)
    mat_drystone = make_tex_mat("DryStone", "mt_drystone_real.png", tint=(0.88, 0.84, 0.76), sat=0.78)
    mat_wood = make_tex_mat("Wood", "ship_oak.png", tint=(0.74, 0.54, 0.36), sat=0.80)
    mat_trim = make_solid_mat("DarkBeam", (0.34, 0.25, 0.18))
    mat_dark = make_solid_mat("WindowDark", (0.20, 0.17, 0.16))
    mat_gold = make_solid_mat("Brass", (0.78, 0.62, 0.28), metallic=0.35)
    mat_lantern = make_solid_mat("LanternGlow", (0.95, 0.84, 0.54))

    objs = []
    if style == "euro":
        stone = make_tex_mat("Limestone", "mt_limestone_real.png", tint=(0.98, 0.93, 0.84), sat=0.76)
        plaster = make_tex_mat("Plaster", "mt_limestone_real.png", tint=(1.02, 0.98, 0.90), sat=0.62)
        roof = make_tex_mat("Roof", "mt_terracotta_real.png", tint=(0.96, 0.78, 0.68), sat=0.60, val=0.90)
        fol = make_tex_mat("Fol", "mt_olive_real.png", tint=(0.84, 0.92, 0.72), sat=0.78)
        objs += add_terrain_and_pier(mat_meadow, mat_cobble, stone, mat_drystone, mat_wood, mat_trim, mat_lantern)
        bz = hill_height(-1.05, -0.65)
        # Tall Mediterranean belltower / campanile
        objs.append(add_box("bt_base", (2.0, 1.9, 1.4), (-1.05, -0.65, bz + 0.3), stone))
        objs.append(add_box("bt_shaft", (1.28, 1.28, 4.1), (-1.05, -0.35, bz + 2.5), stone))
        objs.append(add_box("bt_corn", (1.52, 1.52, 0.22), (-1.05, -0.35, bz + 4.55), stone))
        objs.append(add_cyl("bt_spire", 0.96, 0.04, 1.45, 4, (-1.05, -0.35, bz + 5.36), roof, rot=(0, 0, math.pi / 4)))
        objs.append(add_cyl("bt_fin", 0.03, 0.01, 0.55, 8, (-1.05, -0.35, bz + 6.26), mat_gold))
        houses = [(1.15, -0.55, 0.16, 1.30, 0.98, 0.86), (2.28, 0.15, -0.25, 1.12, 0.90, 0.78), (1.18, 0.92, 0.06, 1.46, 1.04, 0.94), (-2.38, 0.58, 0.34, 1.18, 0.92, 0.82), (-2.12, 1.85, -0.16, 1.34, 0.96, 0.90), (0.30, 2.22, 0.12, 1.42, 1.02, 0.92), (2.25, 1.62, 0.22, 1.20, 0.94, 0.82)]
        for i, (hx, hy, rz, w, d, h) in enumerate(houses):
            objs += add_pitched_house(f"h{i}", (hx, hy, hill_height(hx, hy) - 0.08), rz, w, d, h, plaster, roof, mat_trim, mat_dark, corrugated=True)
        for i, (cx, cy, ch) in enumerate([(-3.1, -0.3, 2.4), (-2.85, 1.5, 2.6), (3.05, -0.2, 2.3), (3.2, 1.3, 2.5), (-0.4, 3.2, 2.3)]):
            objs += add_cypress(f"c{i}", (cx, cy, hill_height(cx, cy) - 0.05), ch, fol, mat_trim)
        for i, (ox, oy, os) in enumerate([(1.85, -1.05, 0.95), (-1.6, 1.5, 0.90), (1.05, 1.85, 0.92)]):
            objs += add_olive(f"o{i}", (ox, oy, hill_height(ox, oy) - 0.05), os, fol, mat_trim)

    elif style == "north":
        stone = make_tex_mat("Stone", "mt_limestone_real.png", tint=(0.86, 0.87, 0.88), sat=0.45)
        plaster = make_tex_mat("Plaster", "mt_limestone_real.png", tint=(0.94, 0.92, 0.88), sat=0.40)
        slate = make_solid_mat("SlateRoof", (0.28, 0.34, 0.40))
        fol = make_tex_mat("Pine", "mt_olive_real.png", tint=(0.56, 0.68, 0.56), sat=0.62)
        objs += add_terrain_and_pier(mat_meadow, mat_cobble, stone, mat_drystone, mat_wood, mat_trim, mat_lantern)
        bz = hill_height(-1.05, -0.65)
        # Stepped-gable Northern guildhall + clock turret
        objs.append(add_box("gh_body", (2.15, 1.55, 2.65), (-1.05, -0.35, bz + 1.15), stone))
        for si in range(4):
            w_step = 2.05 - si * 0.44
            objs.append(add_box(f"gh_step_{si}", (w_step, 1.62, 0.38), (-1.05, -0.35, bz + 2.62 + si * 0.36), stone))
        objs.append(add_box("gh_roof", (1.92, 1.38, 1.35), (-1.05, -0.35, bz + 2.95), slate, rot=(0, 0, 0)))
        objs.append(add_cyl("gh_tower", 0.46, 0.44, 4.95, 8, (-1.85, -0.65, bz + 2.35), stone))
        objs.append(add_cyl("gh_spire", 0.56, 0.03, 1.65, 8, (-1.85, -0.65, bz + 5.62), slate))
        houses = [(1.20, -0.52, 0.14, 1.24, 0.96, 0.98), (2.30, 0.18, -0.22, 1.10, 0.88, 0.90), (1.16, 0.95, 0.06, 1.38, 1.02, 1.05), (-2.38, 0.62, 0.30, 1.15, 0.92, 0.92), (-2.10, 1.88, -0.14, 1.30, 0.96, 1.02), (0.35, 2.24, 0.10, 1.36, 1.00, 1.00), (2.28, 1.65, 0.24, 1.18, 0.92, 0.92)]
        for i, (hx, hy, rz, w, d, h) in enumerate(houses):
            objs += add_pitched_house(f"h{i}", (hx, hy, hill_height(hx, hy) - 0.08), rz, w, d, h, plaster, slate, mat_trim, mat_dark, corrugated=True)
        for i, (cx, cy, ch) in enumerate([(-3.1, -0.3, 2.6), (-2.85, 1.5, 2.8), (3.05, -0.2, 2.5), (3.2, 1.3, 2.7), (-0.4, 3.2, 2.6), (1.85, -1.05, 2.1)]):
            objs += add_cypress(f"p{i}", (cx, cy, hill_height(cx, cy) - 0.05), ch, fol, mat_trim)

    elif style == "islamic":
        sand = make_tex_mat("Sandstone", "mt_limestone_real.png", tint=(1.02, 0.92, 0.76), sat=0.66)
        dome_mat = make_solid_mat("TealDome", (0.48, 0.60, 0.58))
        accent = make_solid_mat("SandTrim", (0.76, 0.64, 0.48))
        fol = make_tex_mat("Palm", "mt_olive_real.png", tint=(0.76, 0.86, 0.60), sat=0.72)
        objs += add_terrain_and_pier(mat_meadow, mat_cobble, sand, mat_drystone, mat_wood, mat_trim, mat_lantern)
        bz = hill_height(-1.05, -0.65)
        # Grand mosque prayer hall + central dome + tall minaret
        objs.append(add_box("ms_base", (2.35, 2.15, 2.15), (-0.95, -0.25, bz + 0.88), sand))
        objs.append(add_dome("ms_dome", 0.98, (-0.95, -0.25, bz + 2.02), dome_mat, stretch_z=0.92))
        objs.append(add_cyl("ms_fin", 0.035, 0.012, 0.65, 8, (-0.95, -0.25, bz + 3.12), mat_gold))
        objs.append(add_cyl("mn_shaft", 0.30, 0.24, 5.25, 12, (-2.05, -0.78, bz + 2.55), sand))
        objs.append(add_cyl("mn_balc", 0.40, 0.40, 0.16, 12, (-2.05, -0.78, bz + 4.45), accent))
        objs.append(add_cyl("mn_cap", 0.28, 0.02, 1.05, 12, (-2.05, -0.78, bz + 5.65), dome_mat))
        objs.append(add_cyl("mn_fin", 0.025, 0.01, 0.42, 8, (-2.05, -0.78, bz + 6.32), mat_gold))
        houses = [(1.25, -0.52, 0.12, 1.32, 1.02, 0.92), (2.32, 0.20, -0.22, 1.16, 0.92, 0.82), (1.18, 0.98, 0.06, 1.48, 1.08, 1.06), (-2.38, 0.62, 0.28, 1.18, 0.96, 0.88), (-2.12, 1.88, -0.14, 1.36, 1.02, 0.98), (0.35, 2.24, 0.10, 1.42, 1.06, 0.96), (2.26, 1.65, 0.22, 1.22, 0.96, 0.86)]
        for i, (hx, hy, rz, w, d, h) in enumerate(houses):
            objs += add_flat_house(f"h{i}", (hx, hy, hill_height(hx, hy) - 0.08), rz, w, d, h, sand, mat_trim, mat_dark, accent)
        for i, (px, py, ph) in enumerate([(1.88, -1.05, 1.65), (-2.95, 0.25, 1.85), (3.05, 0.85, 1.95), (-0.45, 3.05, 1.75), (2.65, 2.65, 1.65)]):
            objs += add_palm(f"pm{i}", (px, py, hill_height(px, py) - 0.05), ph, fol, mat_trim)

    elif style == "india":
        ochre = make_tex_mat("OchreStone", "mt_limestone_real.png", tint=(1.04, 0.86, 0.68), sat=0.72)
        dome_w = make_solid_mat("IvoryDome", (0.90, 0.84, 0.74))
        clay = make_solid_mat("WarmClay", (0.72, 0.48, 0.36))
        fol = make_tex_mat("TropFol", "mt_olive_real.png", tint=(0.68, 0.84, 0.56), sat=0.78)
        objs += add_terrain_and_pier(mat_meadow, mat_cobble, ochre, mat_drystone, mat_wood, mat_trim, mat_lantern)
        bz = hill_height(-1.05, -0.65)
        # Grand Indian palace keep with bulbous ivory dome + 4 chhatri kiosks
        objs.append(add_box("in_base", (2.45, 2.15, 2.45), (-0.95, -0.28, bz + 1.05), ochre))
        objs.append(add_box("in_corn", (2.62, 2.32, 0.18), (-0.95, -0.28, bz + 2.32), clay))
        objs.append(add_dome("in_main_dome", 0.96, (-0.95, -0.28, bz + 2.65), dome_w, stretch_z=1.18))
        objs.append(add_cyl("in_fin", 0.038, 0.012, 0.72, 8, (-0.95, -0.28, bz + 3.92), mat_gold))
        for cx, cy in [(-1.88, -1.08), (-0.02, -1.08), (-1.88, 0.52), (-0.02, 0.52)]:
            objs.append(add_cyl(f"ch_{cx:.1f}_{cy:.1f}", 0.24, 0.24, 0.68, 8, (cx, cy, bz + 2.72), ochre))
            objs.append(add_dome(f"chd_{cx:.1f}_{cy:.1f}", 0.30, (cx, cy, bz + 3.12), dome_w, stretch_z=1.12))
        houses = [(1.28, -0.52, 0.14, 1.32, 1.00, 0.88), (2.32, 0.20, -0.20, 1.16, 0.92, 0.82), (1.18, 0.98, 0.06, 1.44, 1.06, 0.98), (-2.38, 0.62, 0.28, 1.18, 0.94, 0.84), (-2.12, 1.88, -0.14, 1.34, 1.00, 0.94), (0.35, 2.24, 0.10, 1.40, 1.04, 0.92), (2.26, 1.65, 0.22, 1.22, 0.94, 0.84)]
        for i, (hx, hy, rz, w, d, h) in enumerate(houses):
            objs += add_flat_house(f"h{i}", (hx, hy, hill_height(hx, hy) - 0.08), rz, w, d, h, ochre, mat_trim, mat_dark, clay)
        for i, (px, py, ph) in enumerate([(1.88, -1.05, 1.75), (-2.95, 0.25, 1.95), (3.05, 0.85, 1.85), (-0.45, 3.05, 1.75)]):
            objs += add_palm(f"pm{i}", (px, py, hill_height(px, py) - 0.05), ph, fol, mat_trim)
        for i, (ox, oy, os) in enumerate([(-1.6, 1.55, 1.02), (1.05, 1.88, 1.05)]):
            objs += add_olive(f"o{i}", (ox, oy, hill_height(ox, oy) - 0.05), os, fol, mat_trim)

    elif style == "east_asia":
        stone = make_tex_mat("Stone", "mt_limestone_real.png", tint=(0.88, 0.88, 0.84), sat=0.45)
        plaster = make_tex_mat("Plaster", "mt_limestone_real.png", tint=(0.98, 0.95, 0.88), sat=0.45)
        jade_roof = make_solid_mat("JadeSlate", (0.28, 0.42, 0.40))
        vermilion = make_solid_mat("Vermilion", (0.64, 0.28, 0.22))
        fol = make_tex_mat("Fol", "mt_olive_real.png", tint=(0.66, 0.80, 0.58), sat=0.72)
        objs += add_terrain_and_pier(mat_meadow, mat_cobble, stone, mat_drystone, mat_wood, mat_trim, mat_lantern)
        bz = hill_height(-1.05, -0.65)
        # 3-tier upturned-eave East Asian pagoda / keep on stone bastion
        objs.append(add_box("pg_base", (2.35, 2.25, 1.35), (-0.98, -0.35, bz + 0.42), stone))
        y_cur = bz + 1.12
        for ti in range(3):
            s = 1.0 - ti * 0.22
            objs.append(add_box(f"pg_w{ti}", (1.58 * s, 1.52 * s, 1.18), (-0.98, -0.35, y_cur + 0.58), vermilion))
            objs.append(add_cyl(f"pg_r{ti}", 1.65 * s, 0.65 * s, 0.56, 4, (-0.98, -0.35, y_cur + 1.28), jade_roof, rot=(0, 0, math.pi / 4)))
            y_cur += 1.44
        objs.append(add_cyl("pg_spire", 0.06, 0.012, 1.05, 8, (-0.98, -0.35, y_cur + 0.48), mat_gold))
        houses = [(1.25, -0.52, 0.12, 1.30, 0.96, 0.84), (2.30, 0.18, -0.22, 1.14, 0.88, 0.78), (1.18, 0.96, 0.06, 1.44, 1.02, 0.92), (-2.38, 0.62, 0.28, 1.16, 0.90, 0.80), (-2.12, 1.88, -0.14, 1.34, 0.96, 0.88), (0.35, 2.22, 0.10, 1.40, 1.00, 0.88)]
        for i, (hx, hy, rz, w, d, h) in enumerate(houses):
            objs += add_pitched_house(f"h{i}", (hx, hy, hill_height(hx, hy) - 0.08), rz, w, d, h, plaster, jade_roof, vermilion, mat_dark, corrugated=True, upturned=True)
        for i, (ox, oy, os) in enumerate([(-2.85, 0.4, 0.96), (1.92, -1.02, 0.92), (3.02, 0.92, 1.05), (-1.55, 1.65, 0.92), (1.25, 2.15, 0.96)]):
            objs += add_olive(f"o{i}", (ox, oy, hill_height(ox, oy) - 0.05), os, fol, mat_trim)

    elif style == "adobe":
        # Use limestone plaster texture tinted sun-baked ochre/clay (NOT roof tile texture!)
        adobe = make_tex_mat("Adobe", "mt_limestone_real.png", tint=(0.94, 0.72, 0.54), sat=0.58, val=0.90)
        clay_trim = make_solid_mat("AdobeTrim", (0.62, 0.46, 0.34))
        thatch = make_solid_mat("Thatch", (0.68, 0.58, 0.40))
        fol = make_tex_mat("Palm", "mt_olive_real.png", tint=(0.64, 0.82, 0.52), sat=0.78)
        objs += add_terrain_and_pier(mat_meadow, mat_cobble, adobe, mat_drystone, mat_wood, mat_trim, mat_lantern)
        bz = hill_height(-1.05, -0.65)
        # Sun-baked adobe fortress keep + watchtower
        objs.append(add_box("ad_base", (2.35, 2.05, 1.95), (-0.95, -0.35, bz + 0.80), adobe))
        objs.append(add_box("ad_keep", (1.42, 1.38, 3.65), (-1.15, -0.15, bz + 2.05), adobe))
        for i in range(4):
            objs.append(add_box(f"ad_m{i}", (0.24, 0.24, 0.32), (-1.62 + i * 0.32, -0.78, bz + 3.96), adobe))
        houses = [(1.25, -0.52, 0.14, 1.28, 0.98, 0.84), (2.32, 0.20, -0.22, 1.12, 0.90, 0.76), (1.18, 0.96, 0.06, 1.42, 1.04, 0.92), (-2.38, 0.62, 0.28, 1.16, 0.92, 0.80), (-2.12, 1.88, -0.14, 1.32, 0.96, 0.88), (0.35, 2.22, 0.10, 1.38, 1.02, 0.86)]
        for i, (hx, hy, rz, w, d, h) in enumerate(houses):
            if i % 2 == 0:
                objs += add_flat_house(f"h{i}", (hx, hy, hill_height(hx, hy) - 0.08), rz, w, d, h, adobe, mat_trim, mat_dark, clay_trim)
            else:
                objs += add_pitched_house(f"h{i}", (hx, hy, hill_height(hx, hy) - 0.08), rz, w, d, h, adobe, thatch, mat_trim, mat_dark, corrugated=False)
        for i, (px, py, ph) in enumerate([(1.88, -1.05, 1.85), (-2.95, 0.25, 2.05), (3.05, 0.85, 1.95), (-0.45, 3.05, 1.85), (2.65, 2.65, 1.75), (-2.25, -1.15, 1.65)]):
            objs += add_palm(f"pm{i}", (px, py, hill_height(px, py) - 0.05), ph, fol, mat_trim)

    bake_and_export(objs, f"port_region_{style}")


if __name__ == "__main__":
    targets = ["euro", "north", "islamic", "india", "east_asia", "adobe"]
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            targets = extra
    for st in targets:
        print(f"=== Baking regional port: {st} ===")
        build_style(st)
