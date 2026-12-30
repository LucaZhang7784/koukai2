"""7 Iconic World Wonder Landmarks for the 3D Sailing Map (>=45k tris + 2K GI + Soft Sepia Ink!):
  landmark_pyramids      — Great Pyramids of Giza + Great Sphinx (Egypt)
  landmark_stonehenge    — Stonehenge megalithic ring (SW England)
  landmark_moai          — Easter Island Rano Raraku Moai statues (South Pacific)
  landmark_chichen_itza  — Chichén Itzá El Castillo stepped Mayan pyramid (Yucatan)
  landmark_angkor        — Angkor Wat 5-tower lotus temple (SE Asia)
  landmark_taj_mahal     — Taj Mahal white marble mausoleum + 4 minarets (India)
  landmark_abu_simbel    — Abu Simbel rock-cut temple w/ 4 colossal statues (Red Sea)

Usage:
  blender --background --python tools/blender_bake_world_landmarks.py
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
import blender_bake_batch2_bespoke as b2
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _wonder_scene(ground_tint=(0.88, 0.78, 0.56), ground_tex="mt_limestone_real.png"):
    """Smooth high-subdiv sculpted ground base (no houses, no pier!) for a solo sailing-map wonder."""
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = h2._mats()
    m["ground"] = lb.make_tex_mat("WonderGround", ground_tex, tint=ground_tint, roughness=1.0, nrm_str=0.0, sat=0.58, val=0.92)
    m["sand_stone"] = lb.make_tex_mat("SandStone", "mt_limestone_real.png", tint=(0.98, 0.86, 0.64), roughness=1.0, nrm_str=0.0, sat=0.66, val=0.96)
    m["moss_stone"] = lb.make_tex_mat("MossStone", "mt_limestone_real.png", tint=(0.68, 0.70, 0.64), roughness=1.0, nrm_str=0.0, sat=0.28, val=0.80)
    m["volc_stone"] = lb.make_tex_mat("VolcStone", "mt_limestone_real.png", tint=(0.50, 0.48, 0.45), roughness=1.0, nrm_str=0.0, sat=0.20, val=0.72)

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
            z = max(0.0, 0.35 * math.exp(-d * d * 0.14))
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
    # Clean smooth subdivision so silhouettes & AO bake cleanly above 45k tris!
    sub = g.modifiers.new("Sub", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.context.view_layer.objects.active = g
    bpy.ops.object.modifier_apply(modifier="Sub")
    return [g], m


def _add_pyramid(name, size, height, loc, mat):
    """Crisp 4-sided Egyptian pyramid (rotated 45 deg so faces align cleanly to X/Y)."""
    return lb.add_cyl(name, size * 0.7071, 0.03, height, 4, (loc[0], loc[1], loc[2] + height * 0.5), mat, rot=(0, 0, math.pi / 4))


def build_pyramids():
    """Great Pyramids of Giza (Khufu, Khafre, Menkaure) + Great Sphinx."""
    objs, m = _wonder_scene(ground_tint=(1.18, 1.02, 0.72), ground_tex="mt_meadow_real.png")
    objs.append(_add_pyramid("khufu", 2.95, 2.38, (-0.85, 0.75, 0.18), m["sand_stone"]))
    objs.append(_add_pyramid("khafre", 2.35, 1.98, (1.18, -0.15, 0.16), m["sand_stone"]))
    objs.append(_add_pyramid("menk", 1.38, 1.12, (2.25, -1.28, 0.08), m["sand_stone"]))
    # Iconic capstones of smooth pale limestone
    objs.append(_add_pyramid("cap_k", 0.56, 0.45, (1.18, -0.15, 1.70), m["white_wall"]))
    # Great Sphinx reclining in foreground
    sx, sy, sz = -0.82, -1.68, 0.14
    objs.append(lb.add_box("sp_base", (1.65, 0.72, 0.24), (sx, sy, sz + 0.12), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_box("sp_body", (1.28, 0.54, 0.52), (sx - 0.10, sy, sz + 0.42), m["sand_stone"], bevel_w=0.04))
    objs.append(lb.add_box("sp_paws", (0.58, 0.48, 0.18), (sx + 0.62, sy, sz + 0.26), m["sand_stone"], bevel_w=0.02))
    objs.append(lb.add_box("sp_head", (0.36, 0.42, 0.44), (sx + 0.36, sy, sz + 0.84), m["sand_stone"], bevel_w=0.04))
    objs.append(lb.add_box("sp_nemes", (0.44, 0.52, 0.32), (sx + 0.32, sy, sz + 0.90), m["sand_stone"], bevel_w=0.03))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_pyramids.glb", TEX_DIR / "landmark_pyramids_atlas.png", PREVIEW_DIR / "lm_pyramids.png")


def build_stonehenge():
    """Stonehenge: outer trilithon ring of weathered grey sarsen uprights & lintels + inner horseshoe."""
    objs, m = _wonder_scene(ground_tint=(0.56, 0.60, 0.38), ground_tex="mt_meadow_real.png")
    # Outer ring (12 uprights + lintels)
    R = 2.05
    n = 12
    for i in range(n):
        ang = i * (2 * math.pi / n)
        px, py = math.cos(ang) * R, math.sin(ang) * R
        objs.append(lb.add_box(f"st_{i}", (0.38, 0.26, 1.48), (px, py, 0.90), m["moss_stone"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.03))
        if i % 3 != 2:
            ang2 = (i + 0.5) * (2 * math.pi / n)
            lx, ly = math.cos(ang2) * R, math.sin(ang2) * R
            objs.append(lb.add_box(f"ln_{i}", (1.06, 0.34, 0.24), (lx, ly, 1.72), m["moss_stone"], rot=(0, 0, ang2 + math.pi * 0.5), bevel_w=0.025))
    # Inner grand trilithon horseshoe
    for i, ang in enumerate([-2.2, -1.1, 0.0, 1.1, 2.2]):
        px, py = math.cos(ang) * 0.98, math.sin(ang) * 0.98
        objs.append(lb.add_box(f"it_{i}", (0.44, 0.28, 1.98), (px, py, 1.16), m["stone_cool"], rot=(0, 0, ang + math.pi * 0.5), bevel_w=0.03))
    objs.append(lb.add_box("altar", (0.78, 0.42, 0.22), (0, 0, 0.36), m["drystone_cool"], bevel_w=0.02))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_stonehenge.glb", TEX_DIR / "landmark_stonehenge_atlas.png", PREVIEW_DIR / "lm_stonehenge.png")


def build_moai():
    """Easter Island: 5 monolithic carved volcanic-stone Moai statues standing on a coastal ahu platform."""
    objs, m = _wonder_scene(ground_tint=(0.54, 0.58, 0.36), ground_tex="mt_meadow_real.png")
    objs.append(lb.add_box("ahu", (3.85, 1.35, 0.56), (0, 0.25, 0.42), m["drystone_cool"], bevel_w=0.024))
    for i, (mx, sc) in enumerate([(-1.42, 0.88), (-0.72, 1.02), (0.0, 1.18), (0.72, 0.96), (1.42, 0.84)]):
        # Iconic elongated torso, brow, nose & chin
        objs.append(lb.add_box(f"mb_{i}", (0.46 * sc, 0.38 * sc, 1.12 * sc), (mx, 0.25, 0.68 + 0.56 * sc), m["volc_stone"], bevel_w=0.035))
        objs.append(lb.add_box(f"mh_{i}", (0.38 * sc, 0.40 * sc, 0.86 * sc), (mx, 0.22, 0.68 + 1.48 * sc), m["volc_stone"], bevel_w=0.035))
        objs.append(lb.add_box(f"mn_{i}", (0.10 * sc, 0.16 * sc, 0.38 * sc), (mx, 0.22 - 0.22 * sc, 0.68 + 1.48 * sc), m["volc_stone"], bevel_w=0.015))
        objs.append(lb.add_box(f"mbr_{i}", (0.38 * sc, 0.14 * sc, 0.12 * sc), (mx, 0.22 - 0.18 * sc, 0.68 + 1.72 * sc), m["volc_stone"], bevel_w=0.015))
        if i == 2:
            # Red scoria pukao topknot on the tallest center Moai!
            objs.append(lb.add_cyl("pukao", 0.24 * sc, 0.22 * sc, 0.28 * sc, 16, (mx, 0.22, 0.68 + 2.02 * sc), m["brick_red"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_moai.glb", TEX_DIR / "landmark_moai_atlas.png", PREVIEW_DIR / "lm_moai.png")


def build_chichen_itza():
    """Chichén Itzá: El Castillo 9-tier stepped Mayan pyramid w/ 4 stone stairways & upper temple."""
    objs, m = _wonder_scene(ground_tint=(0.48, 0.54, 0.32), ground_tex="mt_meadow_real.png")
    for ti in range(7):
        w = 3.55 - ti * 0.36
        z = 0.28 + ti * 0.34
        objs.append(lb.add_box(f"t_{ti}", (w, w, 0.34), (0, 0, z), m["cream_wall"], bevel_w=0.02))
    # 4 steep stone stairway ramps
    for rot_z in (0, math.pi * 0.5, math.pi, math.pi * 1.5):
        rm_x = math.sin(rot_z) * 1.24
        rm_y = -math.cos(rot_z) * 1.24
        objs.append(lb.add_box(f"st_{rot_z:.1f}", (0.58, 1.38, 2.38), (rm_x, rm_y, 1.28), m["stone"], rot=(0, 0, rot_z), bevel_w=0.018))
    objs.append(lb.add_box("top", (0.98, 0.98, 0.72), (0, 0, 2.86), m["cream_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("door", (0.34, 0.08, 0.42), (0, -0.50, 2.74), m["door"], bevel_w=0.0)))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_chichen_itza.glb", TEX_DIR / "landmark_chichen_itza_atlas.png", PREVIEW_DIR / "lm_chichen_itza.png")


def build_angkor():
    """Angkor Wat: stepped Khmer stone gallery base + iconic 5 lotus-bud prang towers."""
    objs, m = _wonder_scene(ground_tint=(0.46, 0.52, 0.32), ground_tex="mt_meadow_real.png")
    objs.append(lb.add_box("t1", (3.65, 3.65, 0.56), (0, 0, 0.42), m["moss_stone"], bevel_w=0.022))
    objs.append(lb.add_box("t2", (2.68, 2.68, 0.56), (0, 0, 0.96), m["moss_stone"], bevel_w=0.022))
    for name, (tx, ty, sc) in [
        ("c", (0.0, 0.0, 1.15)),
        ("fl", (-0.98, -0.98, 0.78)), ("fr", (0.98, -0.98, 0.78)),
        ("bl", (-0.98, 0.98, 0.78)), ("br", (0.98, 0.98, 0.78)),
    ]:
        zc = 1.24
        for li in range(5):
            r = (0.48 - li * 0.07) * sc
            h = 0.38 * sc
            objs.append(lb.add_cyl(f"{name}_{li}", r, r * 0.84, h, 8, (tx, ty, zc + h * 0.5), m["sand_stone"]))
            zc += h * 0.84
        objs.append(lb.add_cyl(f"{name}_sp", 0.12 * sc, 0.02, 0.38 * sc, 8, (tx, ty, zc + 0.16 * sc), m["sand_stone"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_angkor.glb", TEX_DIR / "landmark_angkor_atlas.png", PREVIEW_DIR / "lm_angkor.png")


def build_taj_mahal():
    """Taj Mahal: white marble raised plinth + central domed mausoleum w/ dark iwans + 4 corner minarets."""
    objs, m = _wonder_scene(ground_tint=(0.56, 0.62, 0.40), ground_tex="mt_meadow_real.png")
    objs.append(lb.add_box("pl", (3.65, 3.65, 0.48), (0, 0, 0.38), m["white_wall"], bevel_w=0.022))
    objs.append(lb.add_box("bd", (2.15, 2.15, 1.48), (0, 0, 1.36), m["white_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("iw", (0.78, 0.12, 1.12), (0, -1.08, 1.24), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("drum", 0.72, 0.70, 0.44, 24, (0, 0, 2.30), m["white_wall"]))
    h2._seat_dome_finial(objs, "dm", 0, 0, 2.50, 0.78, 0.96, m["white_wall"], m["dome_bronze"], segs=28)
    for mx, my in [(-1.58, -1.58), (1.58, -1.58), (-1.58, 1.58), (1.58, 1.58)]:
        objs.append(lb.add_cyl(f"mn_{mx:.1f}_{my:.1f}", 0.16, 0.12, 2.48, 16, (mx, my, 1.84), m["white_wall"]))
        h2._seat_dome_finial(objs, f"mc_{mx:.1f}_{my:.1f}", mx, my, 3.06, 0.18, 0.92, m["white_wall"], m["dome_bronze"], segs=16)
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_taj_mahal.glb", TEX_DIR / "landmark_taj_mahal_atlas.png", PREVIEW_DIR / "lm_taj_mahal.png")


def build_abu_simbel():
    """Abu Simbel: sandstone cliff facade w/ 4 colossal seated pharaoh statues flanking temple portal."""
    objs, m = _wonder_scene(ground_tint=(1.18, 1.02, 0.72), ground_tex="mt_meadow_real.png")
    objs.append(lb.add_box("cliff", (3.85, 1.65, 2.65), (0, 0.65, 1.48), m["sand_stone"], bevel_w=0.04))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("portal", (0.56, 0.14, 1.08), (0, -0.18, 0.78), m["door"], bevel_w=0.0)))
    for i, sx in enumerate([-1.32, -0.58, 0.58, 1.32]):
        objs.append(lb.add_box(f"thr_{i}", (0.48, 0.42, 0.86), (sx, -0.26, 0.66), m["sand_stone"], bevel_w=0.025))
        objs.append(lb.add_box(f"tor_{i}", (0.40, 0.30, 0.84), (sx, -0.22, 1.42), m["sand_stone"], bevel_w=0.025))
        objs.append(lb.add_box(f"hd_{i}", (0.28, 0.28, 0.34), (sx, -0.20, 1.98), m["sand_stone"], bevel_w=0.025))
        objs.append(lb.add_cyl(f"cr_{i}", 0.14, 0.08, 0.28, 10, (sx, -0.20, 2.28), m["sand_stone"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "landmark_abu_simbel.glb", TEX_DIR / "landmark_abu_simbel_atlas.png", PREVIEW_DIR / "lm_abu_simbel.png")


if __name__ == "__main__":
    for fn in (build_pyramids, build_stonehenge, build_moai, build_chichen_itza, build_angkor, build_taj_mahal, build_abu_simbel):
        print(f"=== World Landmark: {fn.__name__} ===")
        fn()
    print("[DONE] All 7 iconic world landmarks baked!")
