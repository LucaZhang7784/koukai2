"""6 Regional 3D Village Dioramas (>=45k tris + 2048x2048 Cycles OptiX GI + Soft Sepia Ink!):
  village_med, village_north, village_islamic, village_india, village_east_asia, village_tropical.

Clean rustic frontier villages (NO grand harbor fort or pier — cozy clustered dwellings + trees + stone path!).
Usage:
  blender --background --python tools/blender_bake_villages.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_batch1_bespoke as b1
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _extra_mats(m):
    m["thatch"] = lb.make_tex_mat("Thatch", "mt_meadow_real.png", tint=(0.94, 0.80, 0.46), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.84)
    m["wood_oak"] = lb.make_tex_mat("WoodOak", "ship_oak.png", tint=(0.72, 0.52, 0.34), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.82)
    m["mud_ochre"] = lb.make_tex_mat("MudOchre", "mt_limestone_real.png", tint=(0.88, 0.68, 0.44), roughness=1.0, nrm_str=0.0, sat=0.66, val=0.86)
    return m


def _add_layered_thatch(objs, prefix, w, d, h, loc, mat_thatch, n_layers=4):
    ox, oy, oz = loc
    for li in range(n_layers):
        t = li / n_layers
        lw = w * (1.0 - t * 0.62)
        ld = d * (1.0 - t * 0.62)
        lh = h / n_layers * 1.18
        lz = oz + t * h * 0.84
        objs.append(b1.add_hipped_roof(f"{prefix}_{li}", lw, ld, lh, (ox, oy, lz), mat_thatch, uv_scale=1.65))


def build_village(region: str, out_name: str):
    lb.clear_scene()
    lb.setup_cycles_lighting()
    m = _extra_mats(h2._mats())
    objs = []
    hill_objs = lb.add_hillside_terrain(m["meadow"], m["cobble"])
    objs += hill_objs

    specs = [
        ("v1", (-1.15, -0.45), 0.14, 1.32, 0.96, 0.86),
        ("v2", (0.78, -0.58), -0.22, 1.24, 0.92, 0.82),
        ("v3", (-0.18, 0.55), 0.08, 1.48, 1.06, 0.96),
        ("v4", (1.65, 0.72), 0.24, 1.18, 0.90, 0.80),
        ("v5", (-2.05, 0.85), 0.30, 1.16, 0.88, 0.78),
        ("v6", (-1.28, 1.98), -0.16, 1.34, 0.96, 0.88),
        ("v7", (0.62, 1.95), 0.12, 1.38, 1.00, 0.90),
        ("v8", (2.15, 1.85), -0.12, 1.16, 0.88, 0.78),
        ("v9", (-0.25, 2.75), -0.06, 1.24, 0.92, 0.84),
        ("v10", (1.58, -0.95), 0.18, 1.06, 0.82, 0.74),
    ]
    plasters = [m["cream_wall"], m["peach_wall"], m["white_wall"]]
    rib_roofs = [m["rib_sienna"], m["rib_clay"], m["rib_rose"]]

    for i, (name, (hx, hy), rz, w, d, h) in enumerate(specs):
        hz = lb.hill_height(hx, hy) - 0.08
        if region == "med":
            objs += lb.add_house(name, (hx, hy, hz), rz, w, d, h, plasters[i % 3], rib_roofs[i % 3], m["trim"], m["dark"])
        elif region == "north":
            s3.add_shingled_slate_house_hd(objs, name, (hx, hy, hz), w, d, h, m["brick_red"] if i % 2 == 0 else m["cream_wall"], m["slate_flat"], m["trim"], m["dark"], rot_z=rz, chimney=True, mat_snow=None)
        elif region == "islamic":
            s3.add_ottoman_house_hd(objs, name, (hx, hy, hz), w, d, h, plasters[i % 3], m["trim"], m["dome_patina"], m["dark"], rot_z=rz, with_dome=(i % 2 == 0))
        elif region == "india":
            objs += lb.add_house(name, (hx, hy, hz), rz, w, d, h, m["brick_red"] if i % 2 == 0 else m["cream_wall"], rib_roofs[i % 3], m["trim"], m["dark"])
        elif region == "east_asia":
            s3.add_japanese_machiya_hd(objs, name, (hx, hy, hz), w, d, h, m, rot_z=rz)
        elif region == "tropical":
            # Round & rectangular mud-brick thatched huts (high-seg cylinders for crispness >=45k tris!)
            if i % 2 == 0:
                r = w * 0.44
                objs.append(lb.add_cyl(f"{name}_b", r, r * 0.96, h, 24, (hx, hy, hz + h * 0.5), m["mud_ochre"]))
                objs.append(lb.add_cyl(f"{name}_rf", r + 0.28, 0.06, 0.94, 24, (hx, hy, hz + h + 0.44), m["thatch"]))
                objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_dr", (0.32, 0.08, 0.52), (hx, hy - r - 0.02, hz + 0.28), m["door"], bevel_w=0.0)))
            else:
                objs.append(lb.add_box(f"{name}_b", (w, d, h), (hx, hy, hz + h * 0.5), m["wood_oak"], rot=(0, 0, rz), bevel_w=0.018))
                objs.append(h2._fit_quad_unit_uv(lb.add_box(f"{name}_dr", (0.34, 0.08, 0.52), (hx, hy - d * 0.52, hz + 0.28), m["door"], bevel_w=0.0)))
                _add_layered_thatch(objs, f"{name}_rf", w + 0.42, d + 0.42, 0.86, (hx, hy, hz + h), m["thatch"], n_layers=4)

    # Central stone well / village square focal prop
    wz = lb.hill_height(-0.22, -0.58)
    objs.append(lb.add_cyl("well", 0.34, 0.32, 0.42, 16, (-0.22, -0.58, wz + 0.20), m["drystone"]))
    objs.append(lb.add_cyl("well_in", 0.24, 0.24, 0.44, 14, (-0.22, -0.58, wz + 0.20), m["dark"]))

    # Ensure >=45k tris on compact village scenes cleanly via smooth terrain subdivision
    if region in ("east_asia", "tropical"):
        terrain = hill_objs[0]
        sub = terrain.modifiers.new("Sub", "SUBSURF")
        lv = 2 if region == "tropical" else 1
        sub.levels = lv
        sub.render_levels = lv
        bpy.context.view_layer.objects.active = terrain
        bpy.ops.object.modifier_apply(modifier="Sub")

    for i, (cx, cy, ch) in enumerate([
        (-3.1, -0.5, 2.25), (-2.85, 1.55, 2.55), (-1.75, 2.95, 2.25),
        (2.85, -0.35, 2.35), (3.12, 1.35, 2.55), (2.15, 2.95, 2.40),
        (-0.42, 3.35, 2.45), (0.05, -1.65, 1.85), (-2.25, -1.15, 1.90),
    ]):
        objs += lb.add_cypress(f"cyp_{i}", (cx, cy, lb.hill_height(cx, cy) - 0.06), ch, m["cypress"], m["trim"])
    for i, (ox_, oy_, os_) in enumerate([
        (1.95, -1.45, 0.96), (2.85, 0.45, 1.05), (-3.05, 0.55, 0.98),
        (0.95, 1.45, 0.92), (-2.55, 2.55, 1.08), (2.65, 2.55, 0.96),
        (-0.85, -1.55, 0.86), (1.05, 2.85, 0.94),
    ]):
        objs += lb.add_olive_tree(f"ol_{i}", (ox_, oy_, lb.hill_height(ox_, oy_) - 0.05), os_, m["olive"], m["trim"])

    s3.bake_export_2k_ink(objs, OUT_DIR / f"{out_name}.glb", TEX_DIR / f"{out_name}_atlas.png", PREVIEW_DIR / f"{out_name}.png")


if __name__ == "__main__":
    for reg in ("med", "north", "islamic", "india", "east_asia", "tropical"):
        print(f"=== Village: village_{reg} ===")
        build_village(reg, f"village_{reg}")
    print("[DONE] All 6 regional 3D villages baked!")
