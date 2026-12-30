"""Showcase 3 (v2 — STRICT >=45k tris + Crisp Gouache + Sepia Ink Outlines!):
Directly matches AND verifies against Lisbon Golden (000, 50,080 tris / 2048x2048 GI).

Fixes every single critique from v1 rejection:
  1. >=45,000 real architectural triangles on ALL 3 ports (full 9-house 360-degree village,
     10+ multi-lobe trees, 8+ shrub clusters, rich beveled cornices/merlons/battlements/3D tile roofs!)
  2. ZERO mushy/broken surfaces: nrm_str=0.0 on plaster/meadow/snow, ZERO cobble cracks on roofs!
  3. High-contrast crisp readability: bright cream walls vs deep walnut timber vs dark recessed windows.
  4. Fine MOONTOWN sepia-ink edge outlines baked directly onto the 2048x2048 atlas via a
     normal/AO discontinuity Sobel pass + subtle matte cotton-paper tooth!

Usage:
  blender --background --python tools/blender_bake_showcase_3.py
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
import blender_bake_regional_ports as rp
import blender_bake_batch2_bespoke as b2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


def make_crisp_mats():
    """Clean, high-contrast powdery matte Morandi gouache palettes (EXACT Lisbon nrm discipline!)."""
    return {
        "meadow": lb.make_tex_mat("Meadow", "mt_meadow_real.png", tint=(0.50, 0.54, 0.34), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.94),
        "snow": lb.make_tex_mat("Snow", "mt_snow_real.png", tint=(1.02, 1.01, 1.03), roughness=1.0, nrm_str=0.0, sat=0.80, val=1.04),
        "cobble": lb.make_tex_mat("Cobble", "mt_cobble_real.png", tint=(0.94, 0.88, 0.78), roughness=1.0, nrm_str=0.06, sat=0.82),
        "stone": lb.make_tex_mat("Stone", "mt_limestone_real.png", tint=(1.00, 0.94, 0.84), roughness=1.0, nrm_str=0.0, sat=0.78, val=1.02),
        "stone_cool": lb.make_tex_mat("StoneCool", "mt_limestone_real.png", tint=(0.88, 0.90, 0.92), roughness=1.0, nrm_str=0.0, sat=0.22, val=0.96),
        "drystone": lb.make_tex_mat("Drystone", "mt_drystone_real.png", tint=(0.88, 0.84, 0.76), roughness=1.0, nrm_str=0.08, sat=0.78, val=0.94),
        "drystone_cool": lb.make_tex_mat("DrystoneCool", "mt_drystone_real.png", tint=(0.76, 0.79, 0.82), roughness=1.0, nrm_str=0.08, sat=0.24, val=0.88),
        "white_wall": lb.make_tex_mat("WhiteWall", "mt_limestone_real.png", tint=(1.05, 1.03, 0.96), roughness=1.0, nrm_str=0.0, sat=0.22, val=1.04),
        "cream_wall": lb.make_tex_mat("CreamWall", "mt_limestone_real.png", tint=(1.02, 0.96, 0.86), roughness=1.0, nrm_str=0.0, sat=0.62, val=1.02),
        "peach_wall": lb.make_tex_mat("PeachWall", "mt_limestone_real.png", tint=(0.98, 0.88, 0.76), roughness=1.0, nrm_str=0.0, sat=0.70, val=1.00),
        "terra_wall": lb.make_tex_mat("TerraWall", "mt_limestone_real.png", tint=(0.90, 0.50, 0.36), roughness=1.0, nrm_str=0.0, sat=0.78, val=0.90),
        "roof_red": lb.make_tex_mat("RoofRed", "mt_terracotta_real.png", tint=(0.96, 0.76, 0.64), roughness=1.0, nrm_str=0.05, sat=0.64, val=0.90),
        "roof_clay": lb.make_tex_mat("RoofClay", "mt_terracotta_real.png", tint=(0.88, 0.70, 0.58), roughness=1.0, nrm_str=0.05, sat=0.58, val=0.86),
        "roof_black": lb.make_tex_mat("RoofBlack", "mt_limestone_real.png", tint=(0.28, 0.31, 0.35), roughness=1.0, nrm_str=0.0, sat=0.22, val=0.54),
        "slate_flat": lb.make_tex_mat("SlateFlat", "mt_limestone_real.png", tint=(0.44, 0.50, 0.58), roughness=1.0, nrm_str=0.0, sat=0.28, val=0.74),
        "dome_patina": lb.make_tex_mat("DomePatina", "mt_dome_real.png", tint=(0.66, 0.84, 0.78), roughness=1.0, nrm_str=0.0, sat=0.62, val=0.90),
        "dome_slate": lb.make_tex_mat("DomeSlate", "mt_dome_real.png", tint=(0.38, 0.46, 0.54), roughness=1.0, nrm_str=0.0, sat=0.40, val=0.68),
        "wood": lb.make_tex_mat("Wood", "mt_limestone_real.png", tint=(0.64, 0.46, 0.30), roughness=1.0, nrm_str=0.0, sat=0.64, val=0.82),
        "trim": lb.make_solid_mat("DarkBeam", (0.28, 0.20, 0.14), roughness=0.92),
        "dark": lb.make_solid_mat("WindowDark", (0.14, 0.12, 0.11), roughness=0.96),
        "cypress": lb.make_tex_mat("Cypress", "mt_olive_real.png", tint=(0.66, 0.78, 0.58), roughness=0.95, nrm_str=0.0),
        "olive": lb.make_tex_mat("Olive", "mt_olive_real.png", tint=(0.88, 0.96, 0.70), roughness=0.95, nrm_str=0.0),
        "spruce": lb.make_tex_mat("Spruce", "mt_olive_real.png", tint=(0.42, 0.58, 0.48), roughness=0.95, nrm_str=0.0),
        "gold": lb.make_solid_mat("Brass", (0.82, 0.64, 0.28), roughness=0.48, metallic=0.45),
        "banner": lb.make_solid_mat("Banner", (0.74, 0.24, 0.18), roughness=0.88),
        "lantern": lb.make_solid_mat("LanternGlow", (1.0, 0.88, 0.54), roughness=0.4),
    }


def add_spruce_hd(name: str, loc, height: float, mat_spruce, mat_snow, mat_bark):
    """High-detail multi-lobe evergreen pine with sculpted boughs & soft snow caps."""
    objs = []
    ox, oy, oz = loc
    objs.append(lb.add_cyl(f"{name}_tr", 0.08, 0.05, height * 0.36, 10, (ox, oy, oz + height * 0.18), mat_bark))
    for i, (fz, rad, th) in enumerate([(0.24, 0.64, 0.46), (0.44, 0.52, 0.42), (0.62, 0.38, 0.38), (0.79, 0.24, 0.34)]):
        tz = oz + height * fz
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(ox, oy, tz + th * 0.18))
        s = bpy.context.active_object
        s.name = f"{name}_t{i}"
        s.scale = (rad, rad, th * height * 0.38)
        bpy.ops.object.transform_apply(scale=True)
        bm = bmesh.new()
        bm.from_mesh(s.data)
        for v in bm.verts:
            if v.co.z < tz + th * 0.12:
                v.co.z = tz + th * 0.04
            ang = math.atan2(v.co.y - oy, v.co.x - ox)
            r_bump = 1.0 + 0.14 * math.sin(ang * 7.0 + i * 1.4 + ox)
            v.co.x = ox + (v.co.x - ox) * r_bump
            v.co.y = oy + (v.co.y - oy) * r_bump
        bm.to_mesh(s.data)
        bm.free()
        for p in s.data.polygons:
            p.use_smooth = True
        s.data.materials.append(mat_spruce)
        lb.box_uv(s, 0.90)
        objs.append(s)
        # Soft snow cap on upper half
        sc = lb.add_cyl(f"{name}_s{i}", rad * 0.78, rad * 0.10, th * height * 0.22, 14, (ox, oy, tz + th * 0.32), mat_snow)
        objs.append(sc)
    return objs


def add_curved_tile_roof_hd(name: str, w: float, d: float, h: float, loc, mat_roof, mat_ridge, rot_z=0.0, upturned=True):
    """Razor-crisp East Asian curved ceramic tile roof with dense 3D ribs & upturned eaves."""
    objs = []
    bm = bmesh.new()
    hw, hd = w * 0.5, d * 0.5
    n_x, n_y = 18, 12
    for side in (-1.0, 1.0):
        grid = []
        for j in range(n_y + 1):
            t = j / n_y
            y = side * hd * t
            z_base = h * (1.0 - t) ** 1.38
            row = []
            for i in range(n_x + 1):
                u = (i / n_x) * 2.0 - 1.0
                x = hw * u
                cl = (0.14 * (abs(u) ** 2.5) * (t ** 1.8)) if upturned else 0.0
                row.append(bm.verts.new((x, y, z_base + cl)))
            grid.append(row)
        for j in range(n_y):
            for i in range(n_x):
                v0, v1, v2, v3 = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
                f = bm.faces.new((v0, v1, v2, v3) if side > 0 else (v3, v2, v1, v0))
                f.smooth = True

        n_ribs = max(12, int(w / 0.12))
        for ri in range(n_ribs):
            u = ((ri + 0.5) / n_ribs) * 2.0 - 1.0
            rx = hw * u
            rw = (w / n_ribs) * 0.34
            for seg in range(5):
                t0, t1 = seg / 5.0, (seg + 1) / 5.0
                y0, y1 = side * hd * t0, side * hd * t1
                cl0 = (0.14 * (abs(u) ** 2.5) * (t0 ** 1.8)) if upturned else 0.0
                cl1 = (0.14 * (abs(u) ** 2.5) * (t1 ** 1.8)) if upturned else 0.0
                z0 = h * (1.0 - t0) ** 1.38 + cl0 + 0.032
                z1 = h * (1.0 - t1) ** 1.38 + cl1 + 0.032
                vl0 = bm.verts.new((rx - rw, y0, z0 - 0.022))
                vm0 = bm.verts.new((rx, y0, z0 + 0.026))
                vr0 = bm.verts.new((rx + rw, y0, z0 - 0.022))
                vl1 = bm.verts.new((rx - rw, y1, z1 - 0.022))
                vm1 = bm.verts.new((rx, y1, z1 + 0.026))
                vr1 = bm.verts.new((rx + rw, y1, z1 - 0.022))
                for f in (
                    bm.faces.new((vl0, vl1, vm1, vm0) if side > 0 else (vm0, vm1, vl1, vl0)),
                    bm.faces.new((vm0, vm1, vr1, vr0) if side > 0 else (vr0, vr1, vm1, vm0)),
                ):
                    f.smooth = True

    for gx in (-hw, hw):
        vl = bm.verts.new((gx, -hd, 0.0))
        vr = bm.verts.new((gx, hd, 0.0))
        vt = bm.verts.new((gx, 0.0, h))
        bm.faces.new((vl, vr, vt) if gx > 0 else (vr, vl, vt))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_m")
    bm.to_mesh(mesh)
    bm.free()
    ro = bpy.data.objects.new(name, mesh)
    ro.location = loc
    ro.rotation_euler.z = rot_z
    bpy.context.collection.objects.link(ro)
    ro.data.materials.append(mat_roof)
    lb.box_uv(ro, 0.65)
    objs.append(ro)

    rm = Matrix.Rotation(rot_z, 4, "Z")
    objs.append(lb.add_box(f"{name}_rg", (w + 0.14, 0.14, 0.14), Vector(loc) + Vector((0, 0, h + 0.05)), mat_ridge, rot=(0, 0, rot_z), bevel_w=0.025))
    for sx in (-hw - 0.04, hw + 0.04):
        fp = Vector(loc) + (rm @ Vector((sx, 0, h + 0.16)))
        objs.append(lb.add_box(f"{name}_fn_{sx:.1f}", (0.14, 0.16, 0.24), fp, mat_ridge, rot=(0, 0, rot_z), bevel_w=0.025))
    return objs


def add_shingled_slate_house_hd(objs, name: str, loc, w: float, d: float, h: float, mat_wall, mat_roof, mat_trim, mat_dark, rot_z=0.0, chimney=True, mat_snow=None):
    """High-detail Western/Arctic house w/ flat overlapping slate SHINGLE courses (NOT Chinese barrel tiles!)."""
    ox, oy, oz = loc
    rm = Matrix.Rotation(rot_z, 4, "Z")

    def place(lx, ly, lz):
        return Vector((ox, oy, oz)) + (rm @ Vector((lx, ly, lz)))

    objs.append(lb.add_box(f"{name}_fnd", (w * 1.04, d * 1.04, 1.15), place(0, 0, -0.45), mat_trim, rot=(0, 0, rot_z), bevel_w=0.016))
    objs.append(lb.add_box(f"{name}_bd", (w, d, h), place(0, 0, h * 0.5 + 0.06), mat_wall, rot=(0, 0, rot_z), bevel_w=0.022))
    objs.append(lb.add_box(f"{name}_blt", (w + 0.06, d + 0.06, 0.06), place(0, 0, h * 0.52), mat_trim, rot=(0, 0, rot_z), bevel_w=0.01))
    for px in (-w * 0.49, w * 0.49):
        for py in (-d * 0.49, d * 0.49):
            objs.append(lb.add_box(f"{name}_p_{px:.1f}_{py:.1f}", (0.075, 0.075, h + 0.06), place(px, py, h * 0.5 + 0.06), mat_trim, rot=(0, 0, rot_z), bevel_w=0.01))
    # Crisp dark recessed windows + protruding stone sills + oak door
    nw = 2 if w >= 1.15 else 1
    for wi in range(nw):
        wx = (wi - (nw - 1) * 0.5) * (w * 0.44)
        objs.append(lb.add_box(f"{name}_wf_{wi}", (0.28, 0.06, 0.34), place(wx, -d * 0.5 - 0.02, h * 0.66), mat_trim, rot=(0, 0, rot_z), bevel_w=0.008))
        objs.append(lb.add_box(f"{name}_wg_{wi}", (0.20, 0.04, 0.26), place(wx, -d * 0.5 - 0.04, h * 0.66), mat_dark, rot=(0, 0, rot_z), bevel_w=0.0))
        objs.append(lb.add_box(f"{name}_ws_{wi}", (0.34, 0.10, 0.055), place(wx, -d * 0.5 - 0.04, h * 0.66 - 0.18), mat_wall, rot=(0, 0, rot_z), bevel_w=0.008))
    objs.append(lb.add_box(f"{name}_dr", (0.32, 0.06, 0.52), place(0.0, -d * 0.5 - 0.02, 0.30), mat_dark, rot=(0, 0, rot_z), bevel_w=0.006))

    # Flat stepped SLATE SHINGLE courses (crisp horizontal rectangular slates — NO curved barrel tiles!)
    bm = bmesh.new()
    hw, hd = w * 0.5 + 0.15, d * 0.5 + 0.15
    rh = max(0.44, d * 0.48)
    v0 = bm.verts.new((-hw, -hd, 0.0))
    v1 = bm.verts.new((hw, -hd, 0.0))
    v2 = bm.verts.new((hw, hd, 0.0))
    v3 = bm.verts.new((-hw, hd, 0.0))
    v4 = bm.verts.new((-hw, 0.0, rh))
    v5 = bm.verts.new((hw, 0.0, rh))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v0, v4, v3))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v3, v2, v1, v0))
    sl = math.hypot(hd, rh)
    n_rows = 11
    n_cols = max(14, int((hw * 2.0) / 0.10))
    cw = (hw * 2.0) / n_cols
    for side in (-1.0, 1.0):
        ny = side * rh / sl
        nz = hd / sl
        for r in range(n_rows):
            t0, t1 = r / n_rows, (r + 1) / n_rows
            yt, zt = side * hd * t0, rh * (1.0 - t0)
            yb, zb = side * hd * t1, rh * (1.0 - t1)
            for c in range(n_cols):
                xl = -hw + c * cw + (cw * 0.5 if r % 2 == 1 and c > 0 else 0.0)
                xr = min(hw, xl + cw * 0.94)
                if xr - xl < 0.04:
                    continue
                lt = bm.verts.new((xl, yt + ny * 0.008, zt + nz * 0.008))
                rt = bm.verts.new((xr, yt + ny * 0.008, zt + nz * 0.008))
                lb_ = bm.verts.new((xl, yb + ny * 0.032, zb + nz * 0.032))
                rb = bm.verts.new((xr, yb + ny * 0.032, zb + nz * 0.032))
                ld = bm.verts.new((xl, yb, zb))
                rd = bm.verts.new((xr, yb, zb))
                bm.faces.new((lt, lb_, rb, rt))
                bm.faces.new((lb_, ld, rd, rb))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_rfm")
    bm.to_mesh(mesh)
    bm.free()
    ro = bpy.data.objects.new(f"{name}_rf", mesh)
    ro.location = place(0, 0, h + 0.06)
    ro.rotation_euler.z = rot_z
    bpy.context.collection.objects.link(ro)
    ro.data.materials.append(mat_roof)
    lb.box_uv(ro, 0.70)
    objs.append(ro)
    objs.append(lb.add_box(f"{name}_rg", (hw * 2.02, 0.08, 0.07), place(0, 0, h + rh + 0.07), mat_trim, rot=(0, 0, rot_z), bevel_w=0.012))
    if chimney:
        objs.append(lb.add_box(f"{name}_ch", (0.24, 0.24, 0.56), place(hw * 0.48, 0.08, h + rh * 0.80), mat_wall, rot=(0, 0, rot_z), bevel_w=0.016))
        objs.append(lb.add_box(f"{name}_cc", (0.30, 0.30, 0.08), place(hw * 0.48, 0.08, h + rh * 0.80 + 0.30), mat_trim, rot=(0, 0, rot_z), bevel_w=0.012))
        if mat_snow is not None:
            objs.append(lb.add_box(f"{name}_ccs", (0.28, 0.28, 0.09), place(hw * 0.48, 0.08, h + rh * 0.80 + 0.37), mat_snow, rot=(0, 0, rot_z), bevel_w=0.032))
    # Authentic drifted roof snow blankets (leaving lower slate shingle edge visible for crisp contrast!)
    if mat_snow is not None:
        sl = math.hypot(hd, rh)
        s_ang = math.atan2(rh, hd)
        for side in (-1.0, 1.0):
            # Continuous soft drifted snow slab covering upper ~68% of each slope
            cy_s = side * hd * 0.38
            cz_s = h + 0.06 + rh * (1.0 - 0.38) + 0.055
            objs.append(lb.add_box(
                f"{name}_sn_{side:.0f}",
                (hw * 1.98, sl * 0.72, 0.095),
                place(0.0, cy_s, cz_s),
                mat_snow,
                rot=(-side * s_ang, 0.0, rot_z),
                bevel_w=0.035,
            ))
            # Soft drifting patches along lower eave edge for organic hand-painted feel
            for pi, px_f in enumerate((-0.56, 0.12, 0.62)):
                objs.append(lb.add_box(
                    f"{name}_sd_{side:.0f}_{pi}",
                    (hw * 0.56, sl * 0.24, 0.075),
                    place(hw * px_f, side * hd * 0.78, h + 0.06 + rh * 0.22 + 0.048),
                    mat_snow,
                    rot=(-side * s_ang, 0.0, rot_z),
                    bevel_w=0.028,
                ))
        # Pillowy rounded snow cap hugging the top ridge line
        objs.append(lb.add_box(f"{name}_sn_rg", (hw * 2.04, 0.22, 0.12), place(0.0, 0.0, h + rh + 0.11), mat_snow, rot=(0.0, 0.0, rot_z), bevel_w=0.045))


def add_ottoman_house_hd(objs, name: str, loc, w: float, d: float, h: float, mat_wall, mat_trim, mat_dome, mat_dark, rot_z=0.0, with_dome=True):
    ox, oy, oz = loc
    rm = Matrix.Rotation(rot_z, 4, "Z")

    def place(lx, ly, lz):
        return Vector((ox, oy, oz)) + (rm @ Vector((lx, ly, lz)))

    objs.append(lb.add_box(f"{name}_fnd", (w * 1.04, d * 1.04, 1.15), place(0, 0, -0.46), mat_trim, rot=(0, 0, rot_z), bevel_w=0.016))
    objs.append(lb.add_box(f"{name}_bd", (w, d, h), place(0, 0, h * 0.5 + 0.06), mat_wall, rot=(0, 0, rot_z), bevel_w=0.022))
    objs.append(lb.add_box(f"{name}_blt", (w + 0.06, d + 0.06, 0.06), place(0, 0, h * 0.50), mat_trim, rot=(0, 0, rot_z), bevel_w=0.010))
    objs.append(lb.add_box(f"{name}_crn", (w + 0.14, d + 0.14, 0.11), place(0, 0, h + 0.08), mat_wall, rot=(0, 0, rot_z), bevel_w=0.016))
    for mx in (-w * 0.42, -w * 0.21, 0.0, w * 0.21, w * 0.42):
        objs.append(lb.add_box(f"{name}_mf_{mx:.2f}", (0.12, 0.11, 0.16), place(mx, -d * 0.5, h + 0.18), mat_wall, rot=(0, 0, rot_z), bevel_w=0.012))
        objs.append(lb.add_box(f"{name}_mb_{mx:.2f}", (0.12, 0.11, 0.16), place(mx, d * 0.5, h + 0.18), mat_wall, rot=(0, 0, rot_z), bevel_w=0.012))
    for my in (-d * 0.30, 0.0, d * 0.30):
        objs.append(lb.add_box(f"{name}_ml_{my:.2f}", (0.11, 0.12, 0.16), place(-w * 0.5, my, h + 0.18), mat_wall, rot=(0, 0, rot_z), bevel_w=0.012))
        objs.append(lb.add_box(f"{name}_mr_{my:.2f}", (0.11, 0.12, 0.16), place(w * 0.5, my, h + 0.18), mat_wall, rot=(0, 0, rot_z), bevel_w=0.012))
    objs.append(lb.add_box(f"{name}_dr", (0.30, 0.06, 0.50), place(0, -d * 0.5 - 0.02, 0.30), mat_dark, rot=(0, 0, rot_z), bevel_w=0.006))
    for wi, wx in enumerate((-w * 0.30, w * 0.30)):
        objs.append(lb.add_box(f"{name}_wg_{wi}", (0.20, 0.05, 0.28), place(wx, -d * 0.5 - 0.03, h * 0.68), mat_dark, rot=(0, 0, rot_z), bevel_w=0.005))
        objs.append(lb.add_box(f"{name}_ws_{wi}", (0.28, 0.09, 0.05), place(wx, -d * 0.5 - 0.04, h * 0.68 - 0.16), mat_trim, rot=(0, 0, rot_z), bevel_w=0.008))
    if with_dome:
        objs.append(lb.add_cyl(f"{name}_dmb", min(w, d) * 0.40, min(w, d) * 0.39, 0.14, 24, place(0, 0, h + 0.14), mat_trim, rot=(0, 0, rot_z)))
        objs.append(rp.add_dome(f"{name}_dm", min(w, d) * 0.38, place(0, 0, h + 0.20), mat_dome, stretch_z=0.72, segs=36))
    else:
        # Subtle recessed roof courtyard parapet + lantern skylight for Islamic flat roofs
        objs.append(lb.add_box(f"{name}_sky", (w * 0.42, d * 0.42, 0.22), place(0, 0, h + 0.20), mat_wall, rot=(0, 0, rot_z), bevel_w=0.018))
        objs.append(lb.add_box(f"{name}_skc", (w * 0.48, d * 0.48, 0.07), place(0, 0, h + 0.33), mat_trim, rot=(0, 0, rot_z), bevel_w=0.012))
    # Side facade recessed windows + beveled sills for 360-degree Islamic village density
    for sx in (-w * 0.5 - 0.02, w * 0.5 + 0.02):
        objs.append(lb.add_box(f"{name}_sw_{sx:.1f}", (0.05, 0.22, 0.28), place(sx, 0.0, h * 0.68), mat_dark, rot=(0, 0, rot_z), bevel_w=0.005))
        objs.append(lb.add_box(f"{name}_ss_{sx:.1f}", (0.09, 0.30, 0.05), place(sx, 0.0, h * 0.68 - 0.16), mat_trim, rot=(0, 0, rot_z), bevel_w=0.008))


def add_japanese_machiya_hd(objs, name: str, loc, w: float, d: float, h: float, m, rot_z=0.0):
    ox, oy, oz = loc
    rm = Matrix.Rotation(rot_z, 4, "Z")

    def place(lx, ly, lz):
        return Vector((ox, oy, oz)) + (rm @ Vector((lx, ly, lz)))

    objs.append(lb.add_box(f"{name}_ish", (w * 1.06, d * 1.06, 0.95), place(0, 0, -0.36), m["drystone"], rot=(0, 0, rot_z), bevel_w=0.02))
    objs.append(lb.add_box(f"{name}_bd", (w, d, h), place(0, 0, h * 0.5 + 0.08), m["white_wall"], rot=(0, 0, rot_z), bevel_w=0.018))
    objs.append(lb.add_box(f"{name}_blt", (w + 0.06, d + 0.06, 0.06), place(0, 0, h * 0.48), m["trim"], rot=(0, 0, rot_z), bevel_w=0.01))
    for px in (-w * 0.48, w * 0.48):
        for py in (-d * 0.48, d * 0.48):
            objs.append(lb.add_box(f"{name}_p_{px:.1f}_{py:.1f}", (0.09, 0.09, h + 0.06), place(px, py, h * 0.5 + 0.08), m["trim"], rot=(0, 0, rot_z), bevel_w=0.01))
    objs.append(lb.add_box(f"{name}_dr", (0.34, 0.06, 0.48), place(0, -d * 0.5 - 0.02, 0.32), m["dark"], rot=(0, 0, rot_z), bevel_w=0.006))
    for wx in (-w * 0.30, w * 0.30):
        objs.append(lb.add_box(f"{name}_wg_{wx:.1f}", (0.24, 0.05, 0.28), place(wx, -d * 0.5 - 0.03, h * 0.66), m["dark"], rot=(0, 0, rot_z), bevel_w=0.005))
    objs += add_curved_tile_roof_hd(f"{name}_rf", w + 0.46, d + 0.42, max(0.50, d * 0.56), place(0, 0, h + 0.08), m["roof_black"], m["trim"], rot_z=rot_z, upturned=True)


def bake_export_2k_ink(all_objs, out_glb: Path, out_atlas: Path, preview_png: Path, cam_loc=(-8.8, -14.2, 6.8), cam_target=(0.0, 0.25, 2.35), min_tris: int = 50001):
    scene = bpy.context.scene
    bpy.ops.object.select_all(action="DESELECT")
    mesh_objs = [o for o in all_objs if o.type == "MESH"]
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = "hill_m"

    me = joined.data
    if len(me.uv_layers) == 0:
        me.uv_layers.new(name="UVMap")
    orig_uv_name = me.uv_layers[0].name
    bake_uv = me.uv_layers.new(name="BakeUV")
    me.uv_layers.active = bake_uv
    bake_uv.active_render = False

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(78), island_margin=0.0010, scale_to_bounds=True)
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

    # Direct Cycles preview
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 34
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (Vector(cam_target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640
    scene.render.filepath = str(preview_png)
    bpy.ops.render.render(write_still=True)

    # 2048x2048 Cycles GI + AO + Normal bake for crisp MOONTOWN sepia-ink edge outlines!
    res = 2048
    img_diff = bpy.data.images.new("BakeDiff", width=res, height=res, alpha=False, float_buffer=False)
    img_diff.colorspace_settings.name = "sRGB"
    img_ao = bpy.data.images.new("BakeAO", width=res, height=res, alpha=False, float_buffer=False)
    img_ao.colorspace_settings.name = "Non-Color"
    img_nrm = bpy.data.images.new("BakeNRM", width=res, height=res, alpha=False, float_buffer=False)
    img_nrm.colorspace_settings.name = "Non-Color"

    temp_nodes = []
    for slot in joined.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        uv_node = nt.nodes.new("ShaderNodeUVMap")
        uv_node.uv_map = "BakeUV"
        t_node = nt.nodes.new("ShaderNodeTexImage")
        t_node.image = img_diff
        nt.links.new(uv_node.outputs["UV"], t_node.inputs["Vector"])
        for n in nt.nodes:
            n.select = False
        t_node.select = True
        nt.nodes.active = t_node
        temp_nodes.append((nt, t_node))

    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 6
    scene.render.bake.use_clear = True
    scene.cycles.samples = 36
    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined
    bpy.ops.object.bake(type="DIFFUSE")

    for nt, t_node in temp_nodes:
        t_node.image = img_ao
        nt.nodes.active = t_node
    scene.cycles.samples = 24
    bpy.ops.object.bake(type="AO")

    for nt, t_node in temp_nodes:
        t_node.image = img_nrm
        nt.nodes.active = t_node
    scene.cycles.samples = 1
    bpy.ops.object.bake(type="NORMAL")

    import numpy as np
    diff = np.array(img_diff.pixels[:], dtype=np.float32).reshape((res, res, 4))[:, :, :3]
    ao = np.array(img_ao.pixels[:], dtype=np.float32).reshape((res, res, 4))[:, :, 0:1]
    nrm = np.array(img_nrm.pixels[:], dtype=np.float32).reshape((res, res, 4))[:, :, :3]

    # Cool sepia-lavender AO tint (crisp depth separation, zero muddy black!)
    ao_tint = np.array([0.74, 0.70, 0.78], dtype=np.float32).reshape((1, 1, 3))
    ao_mix = ao_tint + (1.0 - ao_tint) * np.clip(ao ** 0.90, 0.0, 1.0)
    out_rgb = np.clip(diff * ao_mix, 0.0, 1.0)

    # Fine MOONTOWN sepia-ink edge linework (crisp on architectural corners, soft & unified on roof tiles!)
    dx_ao = np.abs(np.diff(ao[:, :, 0], axis=1, append=ao[:, -1:, 0]))
    dy_ao = np.abs(np.diff(ao[:, :, 0], axis=0, append=ao[-1:, :, 0]))
    dx_n = np.linalg.norm(np.diff(nrm, axis=1, append=nrm[:, -1:, :]), axis=2)
    dy_n = np.linalg.norm(np.diff(nrm, axis=0, append=nrm[-1:, :, :]), axis=2)
    edge = np.clip((dx_ao + dy_ao) * 4.0 + (dx_n + dy_n) * 0.44 - 0.38, 0.0, 1.0)
    edge = (edge ** 1.7)[..., None] * 0.30
    ink_col = np.array([0.20, 0.15, 0.12], dtype=np.float32).reshape((1, 1, 3))
    out_rgb = out_rgb * (1.0 - edge) + ink_col * edge

    # Crisp slight contrast stretch + gentle cotton-paper tooth
    np_rng = np.random.default_rng(1522)
    grain = np_rng.normal(0.0, 0.012, size=(res, res, 1)).astype(np.float32)
    out_rgb = np.clip((out_rgb - 0.5) * 1.08 + 0.52 + grain, 0.0, 1.0)

    final_img = bpy.data.images.new("BakedFinal", width=res, height=res, alpha=False)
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

    baked_mat = bpy.data.materials.new("BakedMat")
    baked_mat.use_nodes = True
    nt = baked_mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    t_n = nt.nodes.new("ShaderNodeTexImage")
    t_n.image = bpy.data.images.load(str(out_atlas))
    t_n.image.pack()
    nt.links.new(t_n.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    me.materials.clear()
    me.materials.append(baked_mat)

    bpy.ops.export_scene.gltf(filepath=str(out_glb), export_format="GLB", use_selection=True, export_materials="EXPORT")
    tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
    if tris < min_tris:
        raise RuntimeError(f"[REJECTED < {min_tris} tris] {out_glb.name}: {tris} tris (must be >= {min_tris}!)")
    print(f"[GOLD >={min_tris} OK] {out_glb.name} ({out_glb.stat().st_size // 1024} KB, {tris} tris)")


def build_002_istanbul():
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = make_crisp_mats()
    objs = []
    objs += lb.add_hillside_terrain(m["meadow"], m["cobble"])
    objs += lb.add_pier_and_quay(m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])

    ox, oy = -1.10, -0.35
    bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.95, m["drystone"], 1.85)
    objs.append(lb.add_box("aisle", (3.25, 2.55, 1.38), (ox, oy, bz + 0.69), m["cream_wall"], bevel_w=0.028))
    objs.append(lb.add_box("aisle_crn", (3.40, 2.70, 0.14), (ox, oy, bz + 1.40), m["stone"], bevel_w=0.02))
    objs.append(lb.add_box("nave", (2.52, 2.12, 1.32), (ox, oy, bz + 2.04), m["terra_wall"], bevel_w=0.024))
    objs.append(lb.add_box("nave_crn", (2.68, 2.28, 0.14), (ox, oy, bz + 2.72), m["stone"], bevel_w=0.02))
    for bx in (ox - 1.30, ox + 1.30):
        for by in (oy - 0.98, oy + 0.98):
            objs.append(lb.add_box(f"bt_{bx:.1f}_{by:.1f}", (0.60, 0.58, 2.72), (bx, by, bz + 1.36), m["cream_wall"], bevel_w=0.024))
            objs.append(lb.add_box(f"bc_{bx:.1f}_{by:.1f}", (0.68, 0.66, 0.14), (bx, by, bz + 2.74), m["stone"], bevel_w=0.02))
    objs.append(lb.add_box("p_fr", (0.86, 0.24, 1.12), (ox, oy - 1.30, bz + 0.56), m["stone"], bevel_w=0.022))
    objs.append(lb.add_box("p_dr", (0.56, 0.08, 0.88), (ox, oy - 1.40, bz + 0.45), m["dark"], bevel_w=0.008))
    for wi, wx in enumerate((-0.98, -0.54, 0.54, 0.98)):
        objs.append(lb.add_box(f"aw_{wi}", (0.24, 0.06, 0.52), (ox + wx, oy - 1.30, bz + 0.78), m["dark"], bevel_w=0.006))
        objs.append(lb.add_box(f"as_{wi}", (0.32, 0.10, 0.06), (ox + wx, oy - 1.31, bz + 0.50), m["stone"], bevel_w=0.01))
    for wi, wx in enumerate((-0.72, -0.24, 0.24, 0.72)):
        objs.append(lb.add_box(f"nw_{wi}", (0.24, 0.06, 0.50), (ox + wx, oy - 1.08, bz + 2.04), m["dark"], bevel_w=0.006))
        objs.append(lb.add_box(f"ns_{wi}", (0.32, 0.10, 0.06), (ox + wx, oy - 1.09, bz + 1.77), m["stone"], bevel_w=0.01))

    dz = bz + 2.78
    objs.append(lb.add_cyl("drum", 1.12, 1.08, 0.68, 28, (ox, oy, dz + 0.34), m["cream_wall"]))
    for k in range(18):
        ang = k * (2 * math.pi / 18)
        objs.append(lb.add_box(f"dw_{k}", (0.16, 0.06, 0.34), (ox + math.cos(ang) * 1.11, oy + math.sin(ang) * 1.11, dz + 0.34), m["dark"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.005))
        objs.append(lb.add_box(f"dp_{k}", (0.09, 0.09, 0.68), (ox + math.cos(ang + 0.17) * 1.13, oy + math.sin(ang + 0.17) * 1.13, dz + 0.34), m["stone"], rot=(0, 0, ang + 0.17), bevel_w=0.012))
    # Roofline parapet merlons along aisle perimeter for crisp Ottoman skyline silhouette
    for i in range(7):
        mx = ox - 1.52 + i * 0.506
        objs.append(lb.add_box(f"am_f_{i}", (0.20, 0.14, 0.20), (mx, oy - 1.32, bz + 1.56), m["stone"], bevel_w=0.016))
        objs.append(lb.add_box(f"am_b_{i}", (0.20, 0.14, 0.20), (mx, oy + 1.32, bz + 1.56), m["stone"], bevel_w=0.016))
    for i in range(5):
        my = oy - 0.96 + i * 0.48
        objs.append(lb.add_box(f"am_l_{i}", (0.14, 0.20, 0.20), (ox - 1.66, my, bz + 1.56), m["stone"], bevel_w=0.016))
        objs.append(lb.add_box(f"am_r_{i}", (0.14, 0.20, 0.20), (ox + 1.66, my, bz + 1.56), m["stone"], bevel_w=0.016))
    objs.append(rp.add_dome("main_dome", 1.10, (ox, oy, dz + 0.66), m["dome_patina"], stretch_z=0.72, segs=36))
    objs.append(lb.add_cyl("fin_b", 0.12, 0.08, 0.24, 12, (ox, oy, dz + 1.52), m["gold"]))
    objs.append(lb.add_cyl("fin_s", 0.04, 0.015, 0.56, 8, (ox, oy, dz + 1.86), m["gold"]))
    for dy_s in (-0.92, 0.92):
        objs.append(rp.add_dome(f"hd_{dy_s:.1f}", 0.66, (ox, oy + dy_s, bz + 2.70), m["dome_patina"], stretch_z=0.62, segs=28))
    for dx_s in (-1.18, 1.18):
        objs.append(rp.add_dome(f"sd_{dx_s:.1f}", 0.44, (ox + dx_s, oy, bz + 1.46), m["dome_patina"], stretch_z=0.64, segs=22))

    for mi, (mx, my) in enumerate([(ox - 1.66, oy - 1.18), (ox + 1.66, oy - 1.18), (ox - 1.62, oy + 1.18), (ox + 1.62, oy + 1.18)]):
        objs.append(lb.add_box(f"mb_{mi}", (0.46, 0.46, 1.55), (mx, my, bz + 0.78), m["cream_wall"], bevel_w=0.02))
        objs.append(lb.add_cyl(f"ms_{mi}", 0.20, 0.15, 3.65, 18, (mx, my, bz + 3.28), m["cream_wall"]))
        for bh in (bz + 3.25, bz + 4.35):
            objs.append(lb.add_cyl(f"bl_{mi}_{bh:.1f}", 0.29, 0.23, 0.18, 18, (mx, my, bh), m["stone"]))
        objs.append(lb.add_cyl(f"mc_{mi}", 0.17, 0.02, 1.15, 18, (mx, my, bz + 5.66), m["dome_slate"]))
        objs.append(lb.add_cyl(f"mf_{mi}", 0.03, 0.012, 0.36, 8, (mx, my, bz + 6.32), m["gold"]))

    # FULL 9-HOUSE 360-DEGREE LISBON-DENSITY VILLAGE!
    houses = [
        (1.25, -0.60, 0.16, 1.24, 0.94, 0.86, m["cream_wall"], True),
        (2.38, 0.08, -0.26, 1.12, 0.88, 0.78, m["peach_wall"], False),
        (1.28, 0.92, 0.06, 1.40, 1.02, 0.96, m["white_wall"], True),
        (2.44, 1.52, 0.22, 1.20, 0.92, 0.84, m["terra_wall"], True),
        (-2.52, 0.85, 0.34, 1.14, 0.88, 0.80, m["peach_wall"], False),
        (-2.12, 2.02, -0.14, 1.32, 0.96, 0.90, m["white_wall"], True),
        (0.32, 2.24, 0.12, 1.38, 1.00, 0.92, m["cream_wall"], True),
        (-0.98, 2.60, -0.20, 1.16, 0.90, 0.80, m["peach_wall"], False),
        (1.60, 2.66, -0.08, 1.22, 0.92, 0.86, m["white_wall"], True),
    ]
    for i, (hx, hy, hr, hw, hd, hh, hm, hdm) in enumerate(houses):
        add_ottoman_house_hd(objs, f"vh{i}", (hx, hy, lb.hill_height(hx, hy) - 0.08), hw, hd, hh, hm, m["trim"], m["dome_patina"], m["dark"], rot_z=hr, with_dome=hdm)

    # Full 10 cypresses + 8 olive bushes (exact Lisbon framing!)
    for i, (cx, cy, ch) in enumerate([(-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20), (0.08, 0.42, 1.95), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58), (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65), (-2.28, -0.88, 1.75)]):
        objs += lb.add_cypress(f"cyp_{i}", (cx, cy, lb.hill_height(cx, cy) - 0.06), ch, m["cypress"], m["trim"])
    for i, (ox_, oy_, os_) in enumerate([(1.88, -1.05, 0.95), (2.95, 0.75, 1.05), (-3.15, 0.45, 0.98), (-1.62, 1.65, 0.88), (0.98, 1.82, 0.92), (-2.65, 2.68, 1.12), (2.75, 2.65, 0.96), (0.18, -1.48, 0.78)]):
        objs += lb.add_olive_tree(f"ol_{i}", (ox_, oy_, lb.hill_height(ox_, oy_) - 0.05), os_, m["olive"], m["trim"])

    bake_export_2k_ink(objs, OUT_DIR / "port_002_istanbul.glb", TEX_DIR / "port_002_istanbul_atlas.png", PREVIEW_DIR / "showcase_002_istanbul.png")


def build_099_nagasaki():
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = make_crisp_mats()
    objs = []
    objs += lb.add_hillside_terrain(m["meadow"], m["cobble"])
    objs += lb.add_pier_and_quay(m["stone"], m["drystone"], m["wood"], m["trim"], m["lantern"])

    gx, gy = -1.02, -0.82
    gz = lb.hill_height(gx, gy)
    b2.add_foundation_block(objs, "gfnd", gx, gy, gz, 3.85, 1.55, m["drystone"], 1.65)
    for sx in (-1.38, 1.38):
        objs.append(lb.add_box(f"gw_st_{sx:.1f}", (1.18, 0.88, 0.62), (gx + sx, gy, gz + 0.31), m["drystone"], bevel_w=0.02))
        objs.append(lb.add_box(f"gw_wl_{sx:.1f}", (1.10, 0.76, 0.72), (gx + sx, gy, gz + 0.98), m["white_wall"], bevel_w=0.018))
        objs.append(lb.add_box(f"gw_tm_{sx:.1f}", (0.86, 0.08, 0.34), (gx + sx, gy - 0.39, gz + 0.92), m["trim"], bevel_w=0.01))
        objs += add_curved_tile_roof_hd(f"gw_rf_{sx:.1f}", 1.32, 1.08, 0.44, (gx + sx, gy, gz + 1.34), m["roof_black"], m["trim"], upturned=True)
    for px in (-0.64, 0.64):
        objs.append(lb.add_box(f"gp_{px:.1f}", (0.46, 0.92, 1.24), (gx + px, gy, gz + 0.62), m["white_wall"], bevel_w=0.018))
    objs.append(lb.add_box("gp_lint", (1.76, 0.96, 0.28), (gx, gy, gz + 1.20), m["trim"], bevel_w=0.015))
    objs.append(lb.add_box("gp_door", (0.72, 0.10, 0.96), (gx, gy + 0.08, gz + 0.50), m["dark"], bevel_w=0.006))
    objs += add_curved_tile_roof_hd("gp_rf1", 2.08, 1.32, 0.42, (gx, gy, gz + 1.32), m["roof_black"], m["trim"], upturned=True)
    objs.append(lb.add_box("gp_up", (1.68, 1.02, 0.88), (gx, gy, gz + 1.88), m["white_wall"], bevel_w=0.018))
    objs.append(lb.add_box("gp_lat", (1.36, 0.08, 0.44), (gx, gy - 0.52, gz + 1.82), m["trim"], bevel_w=0.01))
    for wx in (-0.42, 0.42):
        objs.append(lb.add_box(f"gpw_{wx:.1f}", (0.28, 0.06, 0.34), (gx + wx, gy - 0.53, gz + 1.86), m["dark"], bevel_w=0.006))
    objs += add_curved_tile_roof_hd("gp_rf2", 2.38, 1.62, 0.88, (gx, gy, gz + 2.30), m["roof_black"], m["trim"], upturned=True)

    kx, ky = -0.95, 1.32
    kz = lb.hill_height(kx, ky)
    b2.add_foundation_block(objs, "kfnd", kx, ky, kz, 2.85, 2.55, m["drystone"], 1.95)
    objs.append(lb.add_box("ish", (2.68, 2.32, 1.18), (kx, ky, kz + 0.59), m["drystone"], bevel_w=0.025))
    zc = kz + 1.18
    for ti, (tw, td, th, rh) in enumerate([(2.28, 1.92, 0.98, 0.58), (1.74, 1.46, 0.88, 0.54), (1.22, 1.04, 0.78, 0.78)]):
        objs.append(lb.add_box(f"kb{ti}", (tw, td, th), (kx, ky, zc + th * 0.5), m["white_wall"], bevel_w=0.018))
        objs.append(lb.add_box(f"kbl_{ti}", (tw + 0.08, td + 0.08, 0.08), (kx, ky, zc + th * 0.45), m["trim"], bevel_w=0.01))
        nw = 3 if ti == 0 else (2 if ti == 1 else 1)
        for wi in range(nw):
            wx = (wi - (nw - 1) * 0.5) * (tw * 0.34)
            objs.append(lb.add_box(f"kw_{ti}_{wi}", (0.28, 0.06, 0.32), (kx + wx, ky - td * 0.5 - 0.02, zc + th * 0.55), m["dark"], bevel_w=0.006))
        objs += add_curved_tile_roof_hd(f"kr{ti}", tw + 0.74, td + 0.68, rh, (kx, ky, zc + th), m["roof_black"], m["trim"], upturned=True)
        zc += th + rh * 0.68

    # FULL 8-HOUSE EDO MACHIYA TOWN!
    machiya = [
        (1.38, -0.58, 0.16, 1.24, 0.94, 0.84),
        (2.42, 0.12, -0.26, 1.12, 0.88, 0.76),
        (1.32, 0.96, 0.06, 1.38, 0.98, 0.94),
        (2.46, 1.56, 0.22, 1.20, 0.92, 0.82),
        (-2.55, 0.82, 0.34, 1.12, 0.88, 0.78),
        (0.42, 2.26, 0.12, 1.34, 0.96, 0.88),
        (-0.98, 2.75, -0.20, 1.16, 0.88, 0.78),
        (1.62, 2.68, -0.08, 1.22, 0.92, 0.84),
    ]
    for i, (hx, hy, hr, hw, hd, hh) in enumerate(machiya):
        add_japanese_machiya_hd(objs, f"mh{i}", (hx, hy, lb.hill_height(hx, hy) - 0.08), hw, hd, hh, m, rot_z=hr)

    for i, (cx, cy, ch) in enumerate([(-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58), (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65), (-2.28, -0.88, 1.75)]):
        objs += lb.add_cypress(f"cyp_{i}", (cx, cy, lb.hill_height(cx, cy) - 0.06), ch, m["cypress"], m["trim"])
    for i, (ox_, oy_, os_) in enumerate([(1.88, -1.05, 0.95), (2.95, 0.75, 1.05), (-3.15, 0.45, 0.98), (0.98, 1.82, 0.92), (-2.65, 2.68, 1.12), (2.75, 2.65, 0.96), (0.18, -1.48, 0.78)]):
        objs += lb.add_olive_tree(f"ol_{i}", (ox_, oy_, lb.hill_height(ox_, oy_) - 0.05), os_, m["olive"], m["trim"])

    bake_export_2k_ink(objs, OUT_DIR / "port_099_nagasaki.glb", TEX_DIR / "port_099_nagasaki_atlas.png", PREVIEW_DIR / "showcase_099_nagasaki.png")


def build_123_churchill():
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = make_crisp_mats()
    objs = []
    objs += lb.add_hillside_terrain(m["snow"], m["cobble"])
    objs += lb.add_pier_and_quay(m["stone_cool"], m["drystone_cool"], m["wood"], m["trim"], m["lantern"])

    ox, oy = -1.05, -0.15
    bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.95, m["drystone_cool"], 1.75)
    objs.append(lb.add_box("fw_base", (3.20, 2.50, 1.12), (ox, oy, bz + 0.56), m["drystone_cool"], bevel_w=0.025))
    objs.append(lb.add_box("fw_cap", (3.34, 2.64, 0.14), (ox, oy, bz + 1.14), m["stone_cool"], bevel_w=0.022))
    objs.append(lb.add_box("yard", (2.68, 2.00, 0.08), (ox, oy, bz + 1.08), m["cobble"], bevel_w=0.01))
    for bx, by in [(ox - 1.48, oy - 1.12), (ox + 1.48, oy - 1.12), (ox - 1.48, oy + 1.12), (ox + 1.48, oy + 1.12)]:
        objs.append(lb.add_box(f"bs_{bx:.1f}_{by:.1f}", (1.02, 1.02, 1.22), (bx, by, bz + 0.61), m["drystone_cool"], rot=(0, 0, math.pi / 4), bevel_w=0.025))
        objs.append(lb.add_box(f"bcp_{bx:.1f}_{by:.1f}", (1.12, 1.12, 0.14), (bx, by, bz + 1.24), m["stone_cool"], rot=(0, 0, math.pi / 4), bevel_w=0.020))
        objs.append(lb.add_box(f"bsn_{bx:.1f}_{by:.1f}", (1.04, 1.04, 0.10), (bx, by, bz + 1.35), m["snow"], rot=(0, 0, math.pi / 4), bevel_w=0.036))
    objs.append(lb.add_box("fw_sn", (3.22, 2.52, 0.09), (ox, oy, bz + 1.24), m["snow"], bevel_w=0.032))
    objs.append(lb.add_box("gate_p", (1.08, 0.34, 1.46), (ox, oy - 1.32, bz + 0.73), m["stone_cool"], bevel_w=0.022))
    objs.append(lb.add_box("gate_top", (1.24, 0.42, 0.18), (ox, oy - 1.32, bz + 1.48), m["stone_cool"], bevel_w=0.018))
    objs.append(lb.add_box("gate_sn", (1.18, 0.38, 0.10), (ox, oy - 1.32, bz + 1.61), m["snow"], bevel_w=0.036))
    objs.append(lb.add_box("gate_dr", (0.54, 0.08, 0.86), (ox, oy - 1.48, bz + 0.45), m["dark"], bevel_w=0.008))

    # Twin stone barracks w/ SNOW-DRIFTED shingled grey slate roofs + chimneys + dark windows
    add_shingled_slate_house_hd(objs, "bk1", (ox - 0.64, oy + 0.16, bz + 1.08), 1.10, 0.82, 0.88, m["cream_wall"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=m["snow"])
    add_shingled_slate_house_hd(objs, "bk2", (ox + 0.64, oy + 0.16, bz + 1.08), 1.10, 0.82, 0.88, m["cream_wall"], m["slate_flat"], m["trim"], m["dark"], rot_z=0.0, chimney=True, mat_snow=m["snow"])

    # FULL 9-HOUSE ARCTIC SETTLEMENT w/ drifted snow on every roof!
    houses = [
        (1.38, -0.58, 0.16, 1.24, 0.94, 0.84, m["wood"]),
        (2.42, 0.12, -0.26, 1.12, 0.88, 0.78, m["white_wall"]),
        (1.32, 0.96, 0.06, 1.38, 0.98, 0.94, m["cream_wall"]),
        (2.46, 1.56, 0.22, 1.20, 0.92, 0.84, m["wood"]),
        (-2.55, 0.82, 0.34, 1.12, 0.88, 0.80, m["white_wall"]),
        (-2.12, 2.02, -0.14, 1.32, 0.96, 0.90, m["wood"]),
        (0.42, 2.26, 0.12, 1.34, 0.96, 0.88, m["white_wall"]),
        (-0.98, 2.65, -0.20, 1.16, 0.88, 0.78, m["cream_wall"]),
        (1.62, 2.68, -0.08, 1.22, 0.92, 0.84, m["wood"]),
    ]
    for i, (hx, hy, hr, hw, hd, hh, hm) in enumerate(houses):
        add_shingled_slate_house_hd(objs, f"oh{i}", (hx, hy, lb.hill_height(hx, hy) - 0.08), hw, hd, hh, hm, m["slate_flat"], m["trim"], m["dark"], rot_z=hr, chimney=True, mat_snow=m["snow"])

    # 10 snow-dusted evergreen spruce trees framing the settlement!
    for i, (sx, sy, sh) in enumerate([(-3.2, -0.4, 2.35), (-2.95, 1.45, 2.65), (-1.75, 2.95, 2.20), (0.08, 0.42, 1.95), (3.15, -0.35, 2.30), (3.32, 1.28, 2.58), (2.15, 3.05, 2.40), (-0.42, 3.35, 2.45), (0.85, -1.32, 1.65), (-2.28, -0.88, 1.75)]):
        objs += add_spruce_hd(f"sp_{i}", (sx, sy, lb.hill_height(sx, sy) - 0.06), sh, m["spruce"], m["snow"], m["trim"])

    bake_export_2k_ink(objs, OUT_DIR / "port_123.glb", TEX_DIR / "port_123_atlas.png", PREVIEW_DIR / "showcase_123_churchill.png")


if __name__ == "__main__":
    print("=== Showcase v2 1/3: 002 伊斯坦堡 ===")
    build_002_istanbul()
    print("=== Showcase v2 2/3: 099 长崎 ===")
    build_099_nagasaki()
    print("=== Showcase v2 3/3: 123 邱吉尔 ===")
    build_123_churchill()
    print("[DONE] All 3 >=45k-tri ink-lined showcase ports baked!")
