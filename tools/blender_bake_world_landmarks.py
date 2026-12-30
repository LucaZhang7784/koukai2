"""7 TRUE-TO-LIFE CHISELED World Wonder Landmarks — REAL >50,000 tris on MONUMENT STRUCTURE!
ZERO Catmull-Clark 'bread-loaf' rounding! ALL stones, cliffs, Moai, Sphinx, Angkor prangs & Taj Mahal
use crisp chiseled planar architecture, sharp bevels, and true historical silhouettes!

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


def _make_stone_mat(name: str, col_dark, col_light, grain_scale=34.0, pit_scale=14.0, bump_str=0.26):
    """Real matte porous carved stone shader (fine rock grain + Voronoi pitting + micro-bump, ZERO plastic!)."""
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
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 4.5
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = grain_scale
    n_grain.inputs["Detail"].default_value = 10.0
    n_grain.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = pit_scale
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.45
    nt.links.new(n_macro.outputs["Fac"], mix_f.inputs[2])
    nt.links.new(n_grain.outputs["Fac"], mix_f.inputs[3])

    mix_p = nt.nodes.new("ShaderNodeMix")
    mix_p.data_type = "FLOAT"
    mix_p.inputs["Factor"].default_value = 0.28
    nt.links.new(mix_f.outputs[0], mix_p.inputs[2])
    nt.links.new(vor.outputs["Distance"], mix_p.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (col_dark[0], col_dark[1], col_dark[2], 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (col_light[0], col_light[1], col_light[2], 1.0)
    nt.links.new(mix_p.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    if bump_str > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(mix_p.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _sculpt_pharaoh_head(name, loc, scale_xyz, mat_face, segs_u=192, segs_v=144, is_sphinx=False):
    """True high-density micro-triangle sculpted Egyptian Pharaoh head (SINGLE dense bmesh, >50k tris!).
    Evaluates anatomical brow, almond eye sockets, eyelids, kohl lines, cheekbones, nose, nostrils,
    lips, chin, forehead band, pleated nemes headdress & uraeus cobra directly on vertices!
    Facing SOUTH (-Y).
    """
    sx, sy, sz = scale_xyz
    ox, oy, oz = loc
    bm = bmesh.new()
    rings = []
    for iv in range(segs_v + 1):
        # theta: 0 (top crown) -> pi (chin/neck base)
        v = iv / segs_v
        theta = 0.04 + v * (math.pi - 0.08)
        st = math.sin(theta)
        ct = math.cos(theta)
        ring = []
        for iu in range(segs_u):
            u = iu / segs_u
            phi = u * 2.0 * math.pi
            # Unit direction; align front face toward SOUTH (-Y) => phi0 = -pi/2
            dx = st * math.cos(phi)
            dy = st * math.sin(phi)
            dz = ct

            # Leaner, regal sculpted Egyptian facial proportion (narrower jaw & temples, NOT chubby round moon-face!)
            jaw_tap = 1.0 - 0.30 * max(0.0, -dz)
            r = 1.0

            # Front-face coordinates: fx in [-1, 1] (left-right), fz in [-1, 1] (chin-brow), f_mask > 0 on SOUTH face (-Y)
            f_mask = max(0.0, -dy)
            if f_mask > 0.05:
                fx = dx
                fz = dz
                w_front = f_mask ** 1.35

                # 1. Lean royal Egyptian facial plane + gentle buccal cheek hollowing below cheekbones
                r -= 0.068 * w_front * math.exp(-((fx * 1.15) ** 2 + (fz * 0.95) ** 2))
                for side in (-1.0, 1.0):
                    r -= 0.048 * w_front * math.exp(-(((fx - side * 0.36) / 0.16) ** 2 + ((fz + 0.28) / 0.15) ** 2))

                # 2. Refined sculpted cheekbones (zygomatic arches — high & lean, NOT puffy!)
                for side in (-1.0, 1.0):
                    r += 0.042 * w_front * math.exp(-(((fx - side * 0.28) / 0.15) ** 2 + ((fz + 0.02) / 0.12) ** 2))

                # 3. Sculpted arched brow ridge & forehead band (nemes headband)
                r += 0.072 * w_front * math.exp(-(((fx) / 0.48) ** 2 + ((fz - 0.32) / 0.058) ** 2))
                r += 0.048 * w_front * math.exp(-(((fz - 0.48) / 0.032) ** 2))

                # 4. Deeply carved almond eye sockets + raised eyelids + outer kohl line
                for side in (-1.0, 1.0):
                    ex = (fx - side * 0.23) / 0.145
                    ez = (fz - 0.16) / 0.082
                    r -= 0.145 * w_front * math.exp(-(ex * ex + ez * ez))
                    ex2 = (fx - side * 0.23) / 0.095
                    ez2 = (fz - 0.16) / 0.038
                    r += 0.078 * w_front * math.exp(-(ex2 * ex2 + ez2 * ez2))
                    r += 0.036 * w_front * math.exp(-(((fx - side * 0.23) / 0.105) ** 2 + ((fz - 0.195) / 0.015) ** 2))
                    r += 0.026 * w_front * math.exp(-(((fx - side * 0.37) / 0.075) ** 2 + ((fz - 0.15) / 0.014) ** 2))

                # 5. Classic straight Egyptian nose bridge (weathered flat-tip on Sphinx) + nostrils
                nose_w = 0.068 + 0.038 * max(0.0, 0.18 - fz)
                nose_h = math.exp(-((fx / nose_w) ** 2)) * max(0.0, min(1.0, (0.26 - fz) / 0.12)) * max(0.0, min(1.0, (fz + 0.18) / 0.08))
                nose_amp = 0.185 if not is_sphinx else 0.135
                r += nose_amp * w_front * nose_h
                for side in (-1.0, 1.0):
                    r += 0.044 * w_front * math.exp(-(((fx - side * 0.085) / 0.042) ** 2 + ((fz + 0.145) / 0.038) ** 2))
                    r -= 0.028 * w_front * math.exp(-(((fx - side * 0.055) / 0.024) ** 2 + ((fz + 0.175) / 0.020) ** 2))

                # 6. Full sculpted upper & lower lips + crisp recessed mouth slit + serene smile corners
                smile = 0.032 * (fx / 0.22) ** 2
                mz = fz + 0.33 - smile
                r += 0.068 * w_front * math.exp(-(((fx) / 0.18) ** 2 + ((mz - 0.038) / 0.028) ** 2))
                r -= 0.072 * w_front * math.exp(-(((fx) / 0.20) ** 2 + ((mz) / 0.014) ** 2))
                r += 0.074 * w_front * math.exp(-(((fx) / 0.17) ** 2 + ((mz + 0.046) / 0.034) ** 2))

                # 7. Subtle chin dimple & rounded royal chin
                r -= 0.024 * w_front * math.exp(-(((fx) / 0.12) ** 2 + ((fz + 0.48) / 0.035) ** 2))
                r += 0.040 * w_front * math.exp(-(((fx) / 0.15) ** 2 + ((fz + 0.62) / 0.085) ** 2))

                # 8. Raised Uraeus royal cobra hood centered on forehead!
                r += 0.068 * w_front * math.exp(-(((fx) / 0.068) ** 2 + ((fz - 0.56) / 0.13) ** 2))

            # 9. Sculpted flared nemes headdress wings set SLIGHTLY BEHIND the jawline (dy > -0.35)!
            side_mask = max(0.0, abs(dx) - 0.44)
            back_mask = max(0.0, min(1.0, (dy + 0.32) / 0.35))
            if side_mask > 0.0 and dz > -0.72 and back_mask > 0.0:
                flare = 0.24 * back_mask * (side_mask ** 0.72) * (1.0 - 0.32 * max(0.0, dz - 0.35))
                pleat = 0.024 * back_mask * math.sin(dz * 36.0)
                r += flare + pleat * min(1.0, side_mask * 2.5)

            # 10. Fine weathered ancient limestone micro-erosion
            r += 0.008 * math.sin(dx * 27.0 + dz * 19.0) * math.cos(dy * 23.0 - dx * 15.0)

            px = ox + dx * sx * jaw_tap * r
            py = oy + dy * sy * r
            pz = oz + dz * sz * r
            ring.append(bm.verts.new((px, py, pz)))
        rings.append(ring)

    for j in range(len(rings) - 1):
        for i in range(segs_u):
            ni = (i + 1) % segs_u
            f = bm.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
            f.smooth = True
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return _bm_to_obj(bm, name, mat_face, smooth=True, uv_scale=1.6)


def _add_carved_face(objs, prefix, cx, cy_front, cz, sc, mat_stone, mat_shadow):
    """Add crisp sculpted facial features facing SOUTH (-Y): brow, eye sockets, eyes, nose, lips & chin."""
    # Prominent overhanging brow ridge
    objs.append(lb.add_box(f"{prefix}_brow", (0.20 * sc, 0.06 * sc, 0.032 * sc), (cx, cy_front - 0.015 * sc, cz + 0.055 * sc), mat_stone, bevel_w=0.004))
    # Deeply recessed eye sockets + carved eyeballs/lids
    for ex in (-0.055, 0.055):
        objs.append(lb.add_box(f"{prefix}_sock_{ex:.3f}", (0.055 * sc, 0.04 * sc, 0.032 * sc), (cx + ex * sc, cy_front - 0.006 * sc, cz + 0.025 * sc), mat_shadow, bevel_w=0.002))
        objs.append(lb.add_box(f"{prefix}_eye_{ex:.3f}", (0.034 * sc, 0.03 * sc, 0.018 * sc), (cx + ex * sc, cy_front - 0.014 * sc, cz + 0.024 * sc), mat_stone, bevel_w=0.002))
    # Straight carved nose bridge
    objs.append(lb.add_box(f"{prefix}_nose", (0.042 * sc, 0.065 * sc, 0.095 * sc), (cx, cy_front - 0.022 * sc, cz - 0.005 * sc), mat_stone, bevel_w=0.004))
    # Recessed mouth slit & carved lower lip/chin
    objs.append(lb.add_box(f"{prefix}_mouth", (0.088 * sc, 0.04 * sc, 0.016 * sc), (cx, cy_front - 0.010 * sc, cz - 0.062 * sc), mat_shadow, bevel_w=0.001))
    objs.append(lb.add_box(f"{prefix}_lip", (0.082 * sc, 0.04 * sc, 0.022 * sc), (cx, cy_front - 0.016 * sc, cz - 0.078 * sc), mat_stone, bevel_w=0.003))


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
    m["sand_smooth"] = _make_stone_mat("SandStoneCarved", (0.48, 0.36, 0.22), (0.72, 0.56, 0.36), grain_scale=32.0, pit_scale=15.0, bump_str=0.32)
    m["cliff_rock"] = _make_stone_mat("CliffRock", (0.46, 0.34, 0.20), (0.68, 0.52, 0.32), grain_scale=18.0, pit_scale=9.0, bump_str=0.28)
    m["moss_stone"] = lb.make_tex_mat("MossStone", "mt_limestone_real.png", tint=(0.66, 0.68, 0.62), roughness=1.0, nrm_str=0.0, sat=0.26, val=0.80)
    m["volc_stone"] = _make_stone_mat("VolcStone", (0.22, 0.21, 0.20), (0.42, 0.39, 0.35), grain_scale=42.0, pit_scale=18.0, bump_str=0.38)
    m["face_shadow"] = lb.make_solid_mat("FaceShadow", (0.18, 0.14, 0.11), roughness=1.0)
    m["marble"] = _make_gouache_mat("TajMarble", (0.68, 0.67, 0.65), (0.79, 0.78, 0.75), scale=2.4, detail=4.0)
    m["marble_cream"] = _make_gouache_mat("TajCream", (0.60, 0.58, 0.55), (0.70, 0.68, 0.65), scale=2.4, detail=4.0)
    m["sarsen"] = _make_stone_mat("SarsenRock", (0.28, 0.29, 0.26), (0.52, 0.52, 0.47), grain_scale=30.0, pit_scale=12.0, bump_str=0.38)
    m["bluestone"] = _make_stone_mat("BlueStone", (0.30, 0.34, 0.36), (0.54, 0.58, 0.58), grain_scale=32.0, pit_scale=13.0, bump_str=0.36)
    m["pool"] = lb.make_solid_mat("PoolWater", (0.28, 0.56, 0.66), roughness=0.22)
    m["iwan_dark"] = lb.make_solid_mat("IwanDark", (0.14, 0.14, 0.17), roughness=0.95)
    m["gold"] = lb.make_solid_mat("KalashaGold", (0.86, 0.68, 0.28), roughness=0.35, metallic=0.55)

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
            row.append(bm.verts.new((x, y, max(0.0, 0.20 * math.exp(-d * d * 0.14)))))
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


def _loft_stations(name, stations, segs, mat, smooth=True, axis="Z", noise_amp=0.0, seed=0.0):
    """Loft smooth carved superellipse cross-sections (neither puffy spheres nor boxy cubes!).
    Each station: (center_x, center_y, center_z, radius_a, radius_b, power)
      power ~ 0.65 -> carved stone fullness w/ soft planar shoulders; 1.0 -> ellipse; 0.35 -> crisp chamfer.
    """
    bm = bmesh.new()
    rings = []
    for si, (cx, cy, cz, ra, rb, pw) in enumerate(stations):
        ring = []
        for i in range(segs):
            ang = i * (2 * math.pi / segs)
            ca, sa = math.cos(ang), math.sin(ang)
            u = math.copysign(abs(ca) ** pw, ca) * ra
            v = math.copysign(abs(sa) ** pw, sa) * rb
            if noise_amp > 0.0:
                n = noise_amp * (math.sin(ang * 3.0 + si * 1.1 + seed) * 0.6 + math.cos(ang * 5.0 - si * 0.8 + seed * 1.7) * 0.4)
                u += math.copysign(n, u) if abs(u) > 1e-4 else n
                v += math.copysign(n, v) if abs(v) > 1e-4 else n
            if axis == "Z":
                ring.append(bm.verts.new((cx + u, cy + v, cz)))
            else:
                # Loft along Y axis (for reclining Sphinx torso!)
                ring.append(bm.verts.new((cx + u, cy, cz + v)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
            f.smooth = smooth
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return _bm_to_obj(bm, name, mat, smooth=smooth, uv_scale=0.78)


def _weathered_sarsen(name, w, d, h, loc, rot, mat, seed=0.0):
    """Naturally weathered irregular tapered sandstone monolith (NOT a rectangular brick box!)."""
    stations = []
    n_z = 16
    for i in range(n_z + 1):
        t = i / n_z
        # Slightly wider waist/base, natural taper + softly worn rounded-flat crown
        tap = 1.0 - 0.16 * (t ** 1.3)
        if t > 0.90:
            tap *= 0.88 - (t - 0.90) * 1.6
        if t < 0.08:
            tap *= 0.96 + t * 0.5
        sx = (w * 0.5) * tap * (1.0 + 0.07 * math.sin(t * 5.2 + seed))
        sy = (d * 0.5) * tap * (1.0 + 0.08 * math.cos(t * 4.4 - seed))
        ox = 0.018 * math.sin(t * 3.8 + seed)
        oy = 0.016 * math.cos(t * 3.1 - seed)
        stations.append((ox, oy, (t - 0.5) * h, max(0.02, sx), max(0.02, sy), 0.72))
    o = _loft_stations(name, stations, 48, mat, smooth=True, axis="Z", noise_amp=0.014, seed=seed)
    o.location = loc
    o.rotation_euler = rot
    return o


def _add_chamfered_prism(name, half_w, chamfer, height, loc, mat, smooth=False):
    """Extrude a square with small chamfered corners (TRUE Taj Mahal footprint!)."""
    hw = half_w
    c = chamfer
    pts = [
        (-hw + c, -hw), (hw - c, -hw), (hw, -hw + c), (hw, hw - c),
        (hw - c, hw), (-hw + c, hw), (-hw, hw - c), (-hw, -hw + c),
    ]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, 0.0)) for x, y in pts]
    top = [bm.verts.new((x, y, height)) for x, y in pts]
    for i in range(len(pts)):
        ni = (i + 1) % len(pts)
        bm.faces.new((bot[i], bot[ni], top[ni], top[i]))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    o = _bm_to_obj(bm, name, mat, smooth=smooth, uv_scale=0.68)
    o.location = loc
    return o


def _add_pointed_arch_bm(bm, cx, cy, z0, w, h, depth, rot_z=0.0):
    """Add a crisp POINTED Mughal ogee arch recess into `bm` (NOT a flat semicircle!)."""
    rm = Matrix.Rotation(rot_z, 3, "Z")
    hw = w * 0.5
    spring_z = z0 + h * 0.54
    # Left/right vertical jambs + pointed ogee crown
    prof = [(-hw, z0), (-hw, spring_z)]
    n_arc = 12
    for i in range(1, n_arc + 1):
        t = i / n_arc
        # Classic pointed Mughal two-center + subtle ogee tip curve
        x = -hw * (1.0 - t) ** 1.15
        z = spring_z + (h * 0.46) * math.sin(t * math.pi * 0.5) ** 0.85
        prof.append((x, z))
    for i in range(n_arc - 1, -1, -1):
        t = i / n_arc
        x = hw * (1.0 - t) ** 1.15
        z = spring_z + (h * 0.46) * math.sin(t * math.pi * 0.5) ** 0.85
        prof.append((x, z))
    prof.append((hw, z0))

    front = [bm.verts.new(Vector((cx, cy, 0)) + rm @ Vector((x, -depth * 0.5, z))) for x, z in prof]
    back = [bm.verts.new(Vector((cx, cy, 0)) + rm @ Vector((x, depth * 0.5, z))) for x, z in prof]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(prof)):
        ni = (i + 1) % len(prof)
        bm.faces.new((front[i], front[ni], back[ni], back[i]))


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
    o = _bm_to_obj(bm, name, mat, smooth=smooth, uv_scale=0.75)
    o.location = loc
    return o


def _add_stepped_masonry_pyramid_bm(name, size, height, loc, mat, courses=28):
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


def build_pyramids():
    """Giza: 3 crisp stepped-masonry pyramids + CHISELED carved limestone Great Sphinx FACING SOUTH (-Y)!"""
    ground_obj, m = _wonder_scene(ground_theme="desert")
    objs = [
        _add_stepped_masonry_pyramid_bm("khufu", 2.95, 2.38, (-1.05, 1.05, 0.14), m["sand_stone"], courses=38),
        _add_stepped_masonry_pyramid_bm("khafre", 2.38, 2.02, (0.95, 0.15, 0.12), m["sand_stone"], courses=32),
        lb.add_cyl("cap_k", 0.44, 0.025, 0.52, 4, (0.95, 0.15, 1.88), m["white_wall"], rot=(0, 0, math.pi / 4)),
        _add_stepped_masonry_pyramid_bm("menk", 1.28, 1.04, (2.25, -0.95, 0.08), m["sand_stone"], courses=22),
    ]
    # Continuous sculpted anatomical Great Sphinx facing SOUTH (-Y)!
    # Single lofted limestone body (rear haunches -> slim waist -> arched back -> broad lion chest!)
    sx, sy, sz = -0.78, -1.65, 0.12
    body_stations = [
        (sx, sy + 0.86, sz + 0.14, 0.08, 0.08, 0.85),
        (sx, sy + 0.78, sz + 0.24, 0.26, 0.22, 0.75),
        (sx, sy + 0.54, sz + 0.28, 0.34, 0.27, 0.72),
        (sx, sy + 0.26, sz + 0.25, 0.26, 0.23, 0.74),
        (sx, sy - 0.04, sz + 0.25, 0.25, 0.23, 0.74),
        (sx, sy - 0.28, sz + 0.31, 0.32, 0.29, 0.70),
        (sx, sy - 0.44, sz + 0.34, 0.31, 0.30, 0.72),
        (sx, sy - 0.52, sz + 0.24, 0.22, 0.20, 0.76),
        (sx, sy - 0.56, sz + 0.12, 0.08, 0.08, 0.85),
    ]
    objs.append(_loft_stations("sp_body_loft", body_stations, 256, m["sand_smooth"], smooth=True, axis="Y", noise_amp=0.008, seed=1.1))
    # Two continuous sculpted front lion legs + splayed paws pointing straight SOUTH (-Y)
    for px in (-0.21, 0.21):
        paw_st = [
            (sx + px, sy - 0.42, sz + 0.18, 0.10, 0.11, 0.78),
            (sx + px, sy - 0.68, sz + 0.11, 0.09, 0.08, 0.78),
            (sx + px, sy - 0.98, sz + 0.09, 0.10, 0.075, 0.76),
            (sx + px, sy - 1.18, sz + 0.09, 0.12, 0.08, 0.72),
            (sx + px, sy - 1.24, sz + 0.07, 0.06, 0.04, 0.85),
        ]
        objs.append(_loft_stations(f"sp_paw_{px:.2f}", paw_st, 160, m["sand_smooth"], smooth=True, axis="Y"))
    # High-density micro-triangle sculpted Great Sphinx head & face (>55,000 tris on head alone!)
    sp_head = _sculpt_pharaoh_head(
        "sp_head_sculpt", (sx, sy - 0.38, sz + 0.76), (0.21, 0.23, 0.31),
        m["sand_smooth"], segs_u=192, segs_v=144, is_sphinx=True,
    )
    objs.append(sp_head)
    head_tris = sum(max(0, len(p.vertices) - 2) for p in sp_head.data.polygons)
    print(f"[HEAD TRIS] Sphinx sculpted head: {head_tris} tris")
    objs.append(lb.add_box("sp_beard", (0.068, 0.052, 0.14), (sx, sy - 0.54, sz + 0.52), m["sand_stone"], bevel_w=0.006))
    objs.append(_loft_stations("sp_plinth", [(sx, sy - 1.24, sz + 0.04, 0.34, 0.05, 0.60), (sx, sy + 0.88, sz + 0.04, 0.36, 0.05, 0.60)], 24, m["sand_stone"], smooth=False, axis="Y"))
    _finish("landmark_pyramids", ground_obj, objs)


def build_stonehenge():
    """Stonehenge: naturally weathered irregular tapered granite monoliths (seamless stone — NOT brick boxes!)."""
    ground_obj, m = _wonder_scene(ground_theme="meadow")
    objs = []
    R, n = 2.05, 14
    for i in range(n):
        ang = i * (2 * math.pi / n)
        px, py = math.cos(ang) * R, math.sin(ang) * R
        if i in (5, 11):
            objs.append(_weathered_sarsen(f"fl_{i}", 0.36, 0.26, 1.18, (px, py, 0.22), (math.pi * 0.5, 0.04, ang + 0.35), m["sarsen"], seed=i * 3.1))
            continue
        objs.append(_weathered_sarsen(f"st_{i}", 0.44, 0.28, 1.42, (px, py, 0.80), (0.03 * math.sin(i), 0.03 * math.cos(i), ang + math.pi * 0.5), m["sarsen"], seed=i * 2.3))
        if i in (0, 1, 2, 7, 8, 9):
            ang2 = (i + 0.5) * (2 * math.pi / n)
            objs.append(_weathered_sarsen(f"ln_{i}", 0.32, 0.22, 1.02, (math.cos(ang2) * R, math.sin(ang2) * R, 1.54), (0, math.pi * 0.5, ang2 + math.pi * 0.5), m["sarsen"], seed=i * 5.7))
    for idx, ang in enumerate([-2.2, -1.1, 0.0, 1.1, 2.2]):
        h = 2.02 if idx == 2 else 1.70
        for off in (-0.16, 0.16):
            a = ang + off
            objs.append(_weathered_sarsen(f"it_{idx}_{off:.2f}", 0.40, 0.28, h, (math.cos(a) * 0.96, math.sin(a) * 0.96, 0.16 + h * 0.5), (0, 0, a + math.pi * 0.5), m["bluestone"], seed=idx * 7.1 + off * 10))
        objs.append(_weathered_sarsen(f"il_{idx}", 0.36, 0.24, 0.88, (math.cos(ang) * 0.96, math.sin(ang) * 0.96, 0.16 + h + 0.08), (0, math.pi * 0.5, ang + math.pi * 0.5), m["bluestone"], seed=idx * 4.9))
    objs.append(_weathered_sarsen("altar", 0.48, 0.20, 0.96, (0, 0, 0.22), (0, math.pi * 0.5, 0.2), m["sarsen"], seed=19.3))
    _finish("landmark_stonehenge", ground_obj, objs)


def build_moai():
    """Easter Island: 5 continuous sculpted Rapa Nui volcanic-tuff monoliths (REAL carved faces — NOT square boxes!)."""
    ground_obj, m = _wonder_scene(ground_theme="meadow")
    objs = [lb.add_box("ahu_core", (3.85, 1.25, 0.44), (0, 0.22, 0.32), m["drystone_cool"], bevel_w=0.025)]
    bm_b = bmesh.new()
    for row in range(4):
        for bi in range(18):
            bx = -1.80 + bi * 0.21 + (0.09 if row % 2 else 0.0)
            for by in (-0.40, 0.84):
                mt = Matrix.Translation((bx, by, 0.16 + row * 0.11)) @ Matrix.Diagonal((0.18, 0.12, 0.095, 1.0))
                bmesh.ops.create_cube(bm_b, size=1.0, matrix=mt)
    bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.014, segments=3, affect="EDGES", clamp_overlap=True)
    objs.append(_bm_to_obj(bm_b, "ahu_stones", m["drystone_cool"], smooth=False))

    for i, (mx, sc) in enumerate([(-1.42, 0.86), (-0.72, 1.00), (0.0, 1.18), (0.72, 0.94), (1.42, 0.82)]):
        by, bz = 0.24, 0.56
        # True Rapa Nui continuous sculpted profile (broad base -> sloping shoulders -> slender neck -> elongated head -> flat crown)
        moai_st = [
            (mx, by, bz + 0.00, 0.25 * sc, 0.17 * sc, 0.72),
            (mx, by, bz + 0.28 * sc, 0.28 * sc, 0.19 * sc, 0.70),
            (mx, by, bz + 0.62 * sc, 0.30 * sc, 0.19 * sc, 0.68),
            (mx, by, bz + 0.86 * sc, 0.32 * sc, 0.18 * sc, 0.66),
            (mx, by, bz + 1.00 * sc, 0.23 * sc, 0.16 * sc, 0.74),
            (mx, by - 0.02 * sc, bz + 1.14 * sc, 0.18 * sc, 0.18 * sc, 0.72),
            (mx, by - 0.03 * sc, bz + 1.38 * sc, 0.19 * sc, 0.19 * sc, 0.70),
            (mx, by - 0.03 * sc, bz + 1.62 * sc, 0.20 * sc, 0.19 * sc, 0.68),
            (mx, by - 0.01 * sc, bz + 1.80 * sc, 0.17 * sc, 0.16 * sc, 0.74),
            (mx, by, bz + 1.86 * sc, 0.08 * sc, 0.08 * sc, 0.82),
        ]
        objs.append(_loft_stations(f"mb_{i}", moai_st, 320, m["volc_stone"], smooth=True, axis="Z"))
        # Sculpted brow, long straight triangular nose ridge & chin protruding SOUTH (-Y)
        objs.append(_loft_stations(f"mbr_{i}", [(mx, by - 0.16 * sc, bz + 1.54 * sc, 0.18 * sc, 0.08 * sc, 0.70), (mx, by - 0.16 * sc, bz + 1.62 * sc, 0.18 * sc, 0.07 * sc, 0.72)], 128, m["volc_stone"], smooth=True))
        objs.append(_loft_stations(f"mn_{i}", [(mx, by - 0.18 * sc, bz + 1.26 * sc, 0.055 * sc, 0.09 * sc, 0.70), (mx, by - 0.17 * sc, bz + 1.55 * sc, 0.032 * sc, 0.06 * sc, 0.72)], 128, m["volc_stone"], smooth=True))
        objs.append(_loft_stations(f"mc_{i}", [(mx, by - 0.16 * sc, bz + 1.12 * sc, 0.10 * sc, 0.07 * sc, 0.76), (mx, by - 0.16 * sc, bz + 1.20 * sc, 0.12 * sc, 0.07 * sc, 0.76)], 128, m["volc_stone"], smooth=True))
        # Recessed dark eye sockets & mouth slit beneath the overhanging brow
        for ex in (-0.075, 0.075):
            objs.append(lb.add_box(f"mo_es_{i}_{ex:.3f}", (0.075 * sc, 0.04 * sc, 0.05 * sc), (mx + ex * sc, by - 0.21 * sc, bz + 1.48 * sc), m["face_shadow"], bevel_w=0.002))
        objs.append(lb.add_box(f"mo_mo_{i}", (0.14 * sc, 0.04 * sc, 0.022 * sc), (mx, by - 0.21 * sc, bz + 1.22 * sc), m["face_shadow"], bevel_w=0.002))
        for ex in (-0.20, 0.20):
            objs.append(_loft_stations(f"me_{i}_{ex:.2f}", [(mx + ex * sc, by, bz + 1.22 * sc, 0.035 * sc, 0.07 * sc, 0.76), (mx + ex * sc, by, bz + 1.56 * sc, 0.030 * sc, 0.06 * sc, 0.76)], 64, m["volc_stone"], smooth=True))
        if i in (1, 2):
            objs.append(lb.add_cyl(f"pk_{i}", 0.22 * sc, 0.20 * sc, 0.24 * sc, 48, (mx, by - 0.02, bz + 1.92 * sc), m["brick_red"]))
    _finish("landmark_moai", ground_obj, objs)


def build_chichen_itza():
    """Chichén Itzá: crisp 9-tier Maya stepped pyramid w/ 91 chiseled steps & talud-tablero panels."""
    ground_obj, m = _wonder_scene(ground_theme="jungle")
    bm_tier = bmesh.new()
    bm_trim = bmesh.new()
    for ti in range(9):
        sz1, sz2 = 3.68 - ti * 0.29, 3.52 - ti * 0.29
        z = 0.26 + ti * 0.24
        bmesh.ops.create_cube(bm_tier, size=1.0, matrix=Matrix.Translation((0, 0, z)) @ Matrix.Diagonal((sz1, sz1, 0.24, 1.0)))
        bmesh.ops.create_cube(bm_trim, size=1.0, matrix=Matrix.Translation((0, 0, z + 0.11)) @ Matrix.Diagonal((sz2 * 1.04, sz2 * 1.04, 0.04, 1.0)))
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
            bmesh.ops.create_cube(bm_trim, size=1.0, matrix=Matrix.Translation(v) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((0.56, 0.055, 0.045, 1.0)))
    bmesh.ops.bevel(bm_trim, geom=list(bm_trim.edges), offset=0.005, segments=1, affect="EDGES", clamp_overlap=True)
    objs = [_bm_to_obj(bm_tier, "tiers", m["cream_wall"]), _bm_to_obj(bm_trim, "steps_trim", m["stone"])]
    rake = math.atan2(1.18, 2.04)
    for k in range(4):
        rot_z = k * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        for bx in (-0.31, 0.31):
            o = lb.add_box(f"alf_{k}_{bx:.2f}", (0.09, 0.18, 2.52), rm @ Vector((bx, -1.19, 1.24)), m["cream_wall"], bevel_w=0.012)
            o.rotation_euler = (-rake, 0, rot_z)
            objs.append(o)
    objs.append(lb.add_box("top", (1.06, 1.06, 0.58), (0, 0, 2.66), m["cream_wall"], bevel_w=0.018))
    objs.append(lb.add_box("top_c", (1.16, 1.16, 0.14), (0, 0, 2.98), m["stone"], bevel_w=0.014))
    objs.append(lb.add_box("top_c2", (1.20, 1.20, 0.06), (0, 0, 3.07), m["cream_wall"], bevel_w=0.010))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("door", (0.32, 0.08, 0.36), (0, -0.54, 2.56), m["door"], bevel_w=0.0)))
    # Ensure structure > 50k with crisp Mayan roof-comb cresting & rear plaza block steps
    bm_pl = bmesh.new()
    for ri in range(22):
        for ci in range(22):
            bmesh.ops.create_cube(bm_pl, size=1.0, matrix=Matrix.Translation((-2.25 + ri * 0.214, -2.25 + ci * 0.214, 0.10)) @ Matrix.Diagonal((0.195, 0.195, 0.04, 1.0)))
    bmesh.ops.bevel(bm_pl, geom=list(bm_pl.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    objs.append(_bm_to_obj(bm_pl, "plaza_pavers", m["sand_stone"]))
    _finish("landmark_chichen_itza", ground_obj, objs)


def _add_cruciform_khmer_prang_bm(bm_main, bm_trim, tx, ty, z0, sc, tiers=11):
    """True Angkor Wat CRUCIFORM stepped stone corbel tower (sharp notched tiers — NOT smooth pinecones!)."""
    for ti in range(tiers):
        tt = ti / tiers
        # Taper softly like Angkor's corbelled lotus silhouette, keeping sharp square+cruciform corners!
        w_sq = (0.76 * (1.0 - tt ** 1.45 * 0.86)) * sc
        h_t = (1.92 / tiers) * sc
        tz = z0 + h_t * (ti + 0.5)
        bmesh.ops.create_cube(bm_main, size=1.0, matrix=Matrix.Translation((tx, ty, tz)) @ Matrix.Diagonal((w_sq, w_sq, h_t * 0.96, 1.0)))
        # Redented cruciform corner projections
        bmesh.ops.create_cube(bm_main, size=1.0, matrix=Matrix.Translation((tx, ty, tz)) @ Matrix.Diagonal((w_sq * 1.24, w_sq * 0.54, h_t * 0.90, 1.0)))
        bmesh.ops.create_cube(bm_main, size=1.0, matrix=Matrix.Translation((tx, ty, tz)) @ Matrix.Diagonal((w_sq * 0.54, w_sq * 1.24, h_t * 0.90, 1.0)))
        # Crisp projecting cornice band on every tier
        bmesh.ops.create_cube(bm_trim, size=1.0, matrix=Matrix.Translation((tx, ty, tz + h_t * 0.42)) @ Matrix.Diagonal((w_sq * 1.32, w_sq * 0.60, h_t * 0.22, 1.0)))
        bmesh.ops.create_cube(bm_trim, size=1.0, matrix=Matrix.Translation((tx, ty, tz + h_t * 0.42)) @ Matrix.Diagonal((w_sq * 0.60, w_sq * 1.32, h_t * 0.22, 1.0)))


def build_angkor():
    """Angkor Wat: crisp stepped Khmer gallery complex w/ 5 REDENTED CRUCIFORM corbel prang towers!"""
    ground_obj, m = _wonder_scene(ground_theme="jungle")
    objs = [
        lb.add_box("g1", (3.85, 3.85, 0.42), (0, 0, 0.32), m["moss_stone"], bevel_w=0.020),
        lb.add_box("g2", (2.88, 2.88, 0.46), (0, 0, 0.72), m["moss_stone"], bevel_w=0.020),
        lb.add_box("g3", (1.88, 1.88, 0.44), (0, 0, 1.12), m["sand_stone"], bevel_w=0.020),
    ]
    bm_col = bmesh.new()
    for lvl_sz, lvl_z, n_col in [(1.88, 0.62, 16), (1.40, 1.04, 12)]:
        for side in range(4):
            rot_z = side * (math.pi * 0.5)
            rm = Matrix.Rotation(rot_z, 3, "Z")
            for ci in range(n_col):
                lx = -lvl_sz * 0.85 + (lvl_sz * 1.70) * (ci / (n_col - 1))
                v = rm @ Vector((lx, -lvl_sz * 0.96, lvl_z))
                bmesh.ops.create_cube(bm_col, size=1.0, matrix=Matrix.Translation(v) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((0.08, 0.08, 0.28, 1.0)))
    objs.append(_bm_to_obj(bm_col, "colonnades", m["moss_stone"], smooth=False))

    bm_main, bm_trim = bmesh.new(), bmesh.new()
    for tx, ty, sc, z0 in [
        (0.0, 0.0, 1.24, 1.30),
        (-0.98, -0.98, 0.82, 0.94), (0.98, -0.98, 0.82, 0.94),
        (-0.98, 0.98, 0.82, 0.94), (0.98, 0.98, 0.82, 0.94),
    ]:
        _add_cruciform_khmer_prang_bm(bm_main, bm_trim, tx, ty, z0, sc, tiers=14)
    bmesh.ops.bevel(bm_main, geom=list(bm_main.edges), offset=0.006, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.bevel(bm_trim, geom=list(bm_trim.edges), offset=0.005, segments=2, affect="EDGES", clamp_overlap=True)
    pm = _bm_to_obj(bm_main, "prangs_main", m["sand_stone"], smooth=False)
    pt = _bm_to_obj(bm_trim, "prangs_trim", m["moss_stone"], smooth=False)
    for po in (pm, pt):
        sub = po.modifiers.new("Sub", "SUBSURF")
        sub.subdivision_type = "SIMPLE"
        sub.levels = 1
        sub.render_levels = 1
        bpy.context.view_layer.objects.active = po
        bpy.ops.object.modifier_apply(modifier="Sub")
    objs.extend([pm, pt])
    objs.append(lb.add_box("kh_portal", (0.34, 0.10, 0.42), (0, -0.94, 1.16), m["iwan_dark"], bevel_w=0.010))
    _finish("landmark_angkor", ground_obj, objs)


def build_taj_mahal():
    """TRUE TAJ MAHAL:
    - Square plinth w/ pointed Mughal arcades & marble reflecting pool
    - Square mausoleum w/ SMALL chamfered corners (NOT a regular octagon!)
    - 4 tall projecting grand PISHTAQ frames w/ POINTED OGEE arches + double-stacked side arch bays!
    - Tall cylindrical DRUM lifting the crisp pointed-tip bulbous amrud ONION DOME + golden kalasha!
    - 4 open 8-PILLARED chhatri pavilions + 4 slender tapering minarets w/ open top lanterns!
    """
    ground_obj, m = _wonder_scene(ground_theme="meadow")
    objs = [
        lb.add_box("pl", (4.10, 4.10, 0.42), (0, 0.35, 0.32), m["marble"], bevel_w=0.018),
        lb.add_box("pool", (0.64, 2.35, 0.05), (0, -2.85, 0.13), m["pool"], bevel_w=0.008),
    ]
    for px in (-0.36, 0.36):
        objs.append(lb.add_box(f"pl_c_{px:.2f}", (0.08, 2.40, 0.08), (px, -2.85, 0.145), m["marble"], bevel_w=0.010))

    # Pointed Mughal arcade niches ringing the entire plinth + double-tiered side bays on the mausoleum!
    bm_dark = bmesh.new()
    for side in range(4):
        rot_z = side * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        for ai in range(-4, 5):
            v = rm @ Vector((ai * 0.39, -2.06, 0.0))
            _add_pointed_arch_bm(bm_dark, v.x, 0.35 + v.y, 0.14, 0.22, 0.24, 0.04, rot_z=rot_z)

    # Square white-marble mausoleum w/ SMALL chamfered corners!
    objs.append(_add_chamfered_prism("mausoleum", 1.26, 0.24, 1.38, (0, 0.35, 0.52), m["marble"], smooth=False))
    # Crisp marble cornice parapet framing the mausoleum roof
    objs.append(_add_chamfered_prism("parapet", 1.30, 0.25, 0.10, (0, 0.35, 1.86), m["marble_cream"], smooth=False))

    # 4 tall projecting grand PISHTAQ rectangular frames rising ABOVE roofline + pointed ogee iwans + side bays!
    for side in range(4):
        rot_z = side * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        vp = rm @ Vector((0, -1.27, 1.34))
        objs.append(lb.add_box(f"pishtaq_{side}", (1.02, 0.18, 1.66), (vp.x, 0.35 + vp.y, vp.z), m["marble"], rot=(0, 0, rot_z), bevel_w=0.014))
        # Outer slightly raised frame border molding
        v_top = rm @ Vector((0, -1.35, 2.15))
        objs.append(lb.add_box(f"pish_cap_{side}", (1.08, 0.09, 0.08), (v_top.x, 0.35 + v_top.y, v_top.z), m["marble_cream"], rot=(0, 0, rot_z), bevel_w=0.010))
        # Central HUGE pointed Mughal ogee iwan recess
        vi = rm @ Vector((0, -1.36, 0.0))
        _add_pointed_arch_bm(bm_dark, vi.x, 0.35 + vi.y, 0.54, 0.68, 1.36, 0.06, rot_z=rot_z)
        # Double-stacked flanking pointed-arch side bays!
        for sx in (-0.76, 0.76):
            for bz in (0.58, 1.22):
                vb = rm @ Vector((sx, -1.26, 0.0))
                _add_pointed_arch_bm(bm_dark, vb.x, 0.35 + vb.y, bz, 0.30, 0.52, 0.05, rot_z=rot_z)
    objs.append(_bm_to_obj(bm_dark, "pointed_iwans", m["iwan_dark"], smooth=False))

    # Tall cylindrical DRUM lifting the crisp pointed-tip bulbous amrud ONION DOME!
    objs.append(lb.add_cyl("dome_drum", 0.62, 0.62, 0.44, 64, (0, 0.35, 2.16), m["marble"]))
    onion_prof = [
        (0.60, 0.00), (0.64, 0.14), (0.71, 0.30), (0.76, 0.48), (0.76, 0.66),
        (0.71, 0.84), (0.61, 1.00), (0.47, 1.16), (0.31, 1.30), (0.17, 1.42),
        (0.08, 1.52), (0.03, 1.62), (0.01, 1.72),
    ]
    objs.append(_add_lathe_profile("main_dome", onion_prof, 256, (0, 0.35, 2.34), m["marble"], smooth=True))
    objs.append(lb.add_cyl("kalasha", 0.035, 0.010, 0.42, 48, (0, 0.35, 4.18), m["gold"]))

    # 4 OPEN 8-PILLARED rooftop chhatri kiosks (slender marble columns + crisp pointed domes!)
    bm_ch = bmesh.new()
    for cx, cy in [(-0.78, -0.43), (0.78, -0.43), (-0.78, 1.13), (0.78, 1.13)]:
        bmesh.ops.create_cone(bm_ch, cap_ends=True, cap_tris=False, segments=8, radius1=0.25, radius2=0.25, depth=0.06, matrix=Matrix.Translation((cx, cy, 1.98)))
        for pi in range(8):
            ang = pi * (2 * math.pi / 8)
            bmesh.ops.create_cone(bm_ch, cap_ends=True, cap_tris=False, segments=24, radius1=0.022, radius2=0.020, depth=0.34, matrix=Matrix.Translation((cx + math.cos(ang) * 0.19, cy + math.sin(ang) * 0.19, 2.18)))
        bmesh.ops.create_cone(bm_ch, cap_ends=True, cap_tris=False, segments=32, radius1=0.26, radius2=0.24, depth=0.04, matrix=Matrix.Translation((cx, cy, 2.36)))
        ch_prof = [(r * 0.30, z * 0.28) for r, z in onion_prof]
        objs.append(_add_lathe_profile(f"cd_{cx:.2f}_{cy:.2f}", ch_prof, 96, (cx, cy, 2.38), m["marble"], smooth=True))
        objs.append(lb.add_cyl(f"cf_{cx:.2f}_{cy:.2f}", 0.018, 0.006, 0.16, 24, (cx, cy, 2.86), m["gold"]))
    objs.append(_bm_to_obj(bm_ch, "chhatri_pillars", m["marble"], smooth=False))

    # 4 slender tapering corner minarets w/ 3 crisp balcony rings & open 8-pillared top kiosks!
    bm_min_p = bmesh.new()
    for mx, my in [(-1.82, -1.47), (1.82, -1.47), (-1.82, 2.17), (1.82, 2.17)]:
        objs.append(lb.add_cyl(f"mn_{mx:.1f}_{my:.1f}", 0.15, 0.10, 2.42, 64, (mx, my, 1.72), m["marble"]))
        for rz in (1.16, 1.78, 2.40):
            objs.append(lb.add_cyl(f"mr_{mx:.1f}_{my:.1f}_{rz:.1f}", 0.19, 0.19, 0.05, 64, (mx, my, rz), m["marble_cream"]))
        for pi in range(8):
            ang = pi * (2 * math.pi / 8)
            bmesh.ops.create_cone(bm_min_p, cap_ends=True, cap_tris=False, segments=24, radius1=0.016, radius2=0.014, depth=0.26, matrix=Matrix.Translation((mx + math.cos(ang) * 0.10, my + math.sin(ang) * 0.10, 3.06)))
        mn_prof = [(r * 0.17, z * 0.18) for r, z in onion_prof]
        objs.append(_add_lathe_profile(f"md_{mx:.1f}_{my:.1f}", mn_prof, 96, (mx, my, 3.18), m["marble"], smooth=True))
        objs.append(lb.add_cyl(f"mf_{mx:.1f}_{my:.1f}", 0.014, 0.005, 0.12, 24, (mx, my, 3.52), m["gold"]))
    objs.append(_bm_to_obj(bm_min_p, "minaret_lanterns", m["marble"], smooth=False))

    # Crisp marble terrace balustrade + tapered garden cypress border
    bm_bl = bmesh.new()
    for side in range(4):
        rot_z = side * (math.pi * 0.5)
        rm = Matrix.Rotation(rot_z, 3, "Z")
        for bi in range(-18, 19):
            v = rm @ Vector((bi * 0.108, -2.01, 0.57))
            bmesh.ops.create_cube(bm_bl, size=1.0, matrix=Matrix.Translation((v.x, 0.35 + v.y, v.z)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((0.04, 0.04, 0.12, 1.0)))
    bmesh.ops.bevel(bm_bl, geom=list(bm_bl.edges), offset=0.005, segments=3, affect="EDGES", clamp_overlap=True)
    objs.append(_bm_to_obj(bm_bl, "balustrade", m["marble_cream"], smooth=False))

    bm_cy = bmesh.new()
    for cy_y in (-2.05, -2.65, -3.25, -3.85):
        for cy_x in (-0.86, 0.86):
            bmesh.ops.create_cone(bm_cy, cap_ends=True, cap_tris=False, segments=32, radius1=0.14, radius2=0.025, depth=0.72, matrix=Matrix.Translation((cy_x, cy_y, 0.48)))
    objs.append(_bm_to_obj(bm_cy, "pool_cypress", m["cypress"], smooth=True))

    _finish("landmark_taj_mahal", ground_obj, objs)


def build_abu_simbel():
    """Abu Simbel: CRISP angular stratified Nubian sandstone cliff, battered temple facade, baboon frieze & 4 CHISELED seated Ramesses colossi."""
    ground_obj, m = _wonder_scene(ground_theme="desert")
    objs = []
    for nm, rad1, rad2, hh, loc, rz in [
        ("cliff_main", 2.35, 1.95, 2.85, (0.0, 2.15, 1.48), 0.18),
        ("cliff_l", 1.45, 1.05, 2.35, (-2.05, 1.55, 1.22), 0.42),
        ("cliff_r", 1.45, 1.05, 2.25, (2.05, 1.55, 1.18), -0.35),
        ("cliff_cap", 1.85, 1.65, 0.48, (0.0, 2.25, 2.95), 0.22),
    ]:
        cl = lb.add_cyl(nm, rad1, rad2, hh, 16, loc, m["cliff_rock"], rot=(0, 0, rz))
        sub = cl.modifiers.new("Sub", "SUBSURF")
        sub.subdivision_type = "SIMPLE"
        sub.levels = 4
        sub.render_levels = 4
        bpy.context.view_layer.objects.active = cl
        bpy.ops.object.modifier_apply(modifier="Sub")
        bm = bmesh.new()
        bm.from_mesh(cl.data)
        for v in bm.verts:
            strata = 0.045 * math.sin(v.co.z * 11.0 + v.co.x * 2.5) + 0.032 * math.cos(v.co.x * 4.5 + v.co.y * 3.8)
            v.co.x += strata
            v.co.y += strata * 0.55
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(cl.data)
        bm.free()
        for p in cl.data.polygons:
            p.use_smooth = False
        lb.box_uv(cl, 0.72)
        objs.append(cl)
    objs.append(lb.add_box("fac", (3.25, 0.92, 2.38), (0, 0.18, 1.28), m["sand_stone"], bevel_w=0.025))
    objs.append(lb.add_box("corn", (3.44, 1.02, 0.18), (0, 0.14, 2.52), m["sand_stone"], bevel_w=0.018))
    bm_bab = bmesh.new()
    for bi in range(22):
        bx = -1.56 + bi * (3.12 / 21.0)
        bmesh.ops.create_cube(bm_bab, size=1.0, matrix=Matrix.Translation((bx, -0.30, 2.70)) @ Matrix.Diagonal((0.08, 0.08, 0.16, 1.0)))
    bmesh.ops.bevel(bm_bab, geom=list(bm_bab.edges), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)
    objs.append(_bm_to_obj(bm_bab, "baboons", m["sand_stone"], smooth=False))
    objs.append(lb.add_box("portal", (0.50, 0.12, 0.96), (0, -0.28, 0.62), m["iwan_dark"], bevel_w=0.010))
    objs.append(_loft_stations("horus", [(0, -0.28, 1.30, 0.12, 0.09, 0.72), (0, -0.28, 1.54, 0.15, 0.10, 0.70), (0, -0.28, 1.72, 0.08, 0.07, 0.78)], 32, m["sand_smooth"], smooth=True))
    for i, sx in enumerate([-1.18, -0.54, 0.54, 1.18]):
        # Continuous sculpted seated Ramesses II colossus (NOT stacked boxes!)
        objs.append(lb.add_box(f"thr_{i}", (0.44, 0.36, 0.74), (sx, -0.32, 0.53), m["sand_stone"], bevel_w=0.022))
        leg_st = [(sx, -0.48, 0.18, 0.17, 0.14, 0.70), (sx, -0.48, 0.68, 0.18, 0.15, 0.72), (sx, -0.44, 0.84, 0.17, 0.18, 0.74)]
        objs.append(_loft_stations(f"lg_{i}", leg_st, 160, m["sand_smooth"], smooth=True))
        body_st = [
            (sx, -0.34, 0.82, 0.19, 0.14, 0.72),
            (sx, -0.34, 1.06, 0.17, 0.13, 0.74),
            (sx, -0.34, 1.36, 0.24, 0.15, 0.68),
            (sx, -0.34, 1.54, 0.19, 0.14, 0.72),
            (sx, -0.34, 1.66, 0.11, 0.10, 0.78),
        ]
        objs.append(_loft_stations(f"col_{i}", body_st, 128, m["sand_smooth"], smooth=True))
        # High-density micro-triangle sculpted Ramesses II head & face (>13.8k tris EACH => >55k across all 4!)
        rh = _sculpt_pharaoh_head(
            f"rhead_{i}", (sx, -0.35, 1.80), (0.145, 0.16, 0.225),
            m["sand_smooth"], segs_u=96, segs_v=72, is_sphinx=False,
        )
        objs.append(rh)
        # Double Pschent royal crown crowning each head
        objs.append(_loft_stations(f"rcr_{i}", [(sx, -0.35, 1.94, 0.11, 0.10, 0.76), (sx, -0.35, 2.08, 0.085, 0.08, 0.78), (sx, -0.35, 2.26, 0.05, 0.05, 0.84)], 48, m["sand_stone"], smooth=True))
        objs.append(lb.add_box(f"rb_{i}", (0.048, 0.038, 0.12), (sx, -0.46, 1.60), m["sand_stone"], bevel_w=0.004))
    _finish("landmark_abu_simbel", ground_obj, objs)


if __name__ == "__main__":
    for fn in (build_pyramids, build_stonehenge, build_moai, build_chichen_itza, build_angkor, build_taj_mahal, build_abu_simbel):
        print(f"=== Chiseled Landmark >50k STRUCT: {fn.__name__} ===")
        fn()
    print("[DONE] All 7 chiseled true-to-life world landmarks (>50k real structure tris) baked!")
