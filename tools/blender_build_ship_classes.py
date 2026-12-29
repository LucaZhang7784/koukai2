"""Blender Python (bpy) builder for additional 16th-century ship classes matching the
matte Morandi gouache + warm-sepia ink style:
  - ship_carrack_blender.glb  (Merchant / NPC Carrack: fuller hull, raised forecastle, cream linen sails)
  - ship_galleon_blender.glb  (Enemy / War Galleon: darker walnut hull, long gun-port band, slate-crimson trim)

Usage:
  blender --background --python tools/blender_build_ship_classes.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_build_caravel as bc

OUT_DIR = bc.ROOT / "web" / "assets" / "art" / "3d" / "glb"


def build_variant(kind: str) -> None:
    bc.clear_scene()
    is_galleon = (kind == "galleon")

    oak_tint = (0.48, 0.36, 0.25) if is_galleon else (0.72, 0.56, 0.39)
    deck_tint = (0.62, 0.50, 0.36) if is_galleon else (0.80, 0.66, 0.48)
    trim_tint = (0.28, 0.20, 0.15) if is_galleon else (0.38, 0.28, 0.20)
    sail_tint = (0.82, 0.78, 0.72) if is_galleon else (0.94, 0.90, 0.80)
    flag_rgb = (0.56, 0.22, 0.20) if is_galleon else (0.36, 0.50, 0.54)

    mat_oak = bc.make_tex_mat("HullOak", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=oak_tint, roughness=1.0, double_sided=True, nrm_str=0.22)
    mat_deck = bc.make_tex_mat("DeckOak", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=deck_tint, roughness=1.0, double_sided=True, nrm_str=0.18)
    mat_dark = bc.make_tex_mat("TrimSepia", bc.TEX_OAK, bc.TEX_OAK.with_name("ship_oak_nrm.png"), tint=trim_tint, roughness=1.0, double_sided=True, nrm_str=0.18)
    mat_sail = bc.make_tex_mat("SailLinen", bc.TEX_SAIL, bc.TEX_SAIL.with_name("ship_sail_nrm.png"), tint=sail_tint, roughness=1.0, double_sided=True, nrm_str=0.16)
    mat_flag = bc.make_solid_mat("PennantFlag", flag_rgb, roughness=1.0)
    mat_brass = bc.make_solid_mat("Brass", (0.76, 0.60, 0.28), roughness=0.55, metallic=0.45)
    mat_glass = bc.make_solid_mat("LanternGlow", (0.92, 0.80, 0.52), roughness=0.4)
    mat_dark_win = bc.make_solid_mat("CabinDark", (0.14, 0.11, 0.09), roughness=1.0)
    mat_rope = bc.make_solid_mat("Rope", (0.40, 0.32, 0.24), roughness=1.0)

    bc.build_hull(mat_oak, mat_dark, mat_deck)

    # Distinct forecastle & stern castle silhouettes!
    stern_h = 0.62 if is_galleon else 0.54
    stern_z = 0.88 if is_galleon else 0.84
    bc.add_box("stern_cabin", (0.76, 0.72, stern_h), (-1.00, 0.0, stern_z), mat_oak)
    bc.add_box("stern_roof", (0.80, 0.76, 0.08), (-1.00, 0.0, stern_z + stern_h * 0.5 + 0.04), mat_dark)
    if is_galleon:
        # Upper gallery deck & twin row stern windows + broadside gun-port trim
        bc.add_box("stern_gallery", (0.52, 0.66, 0.26), (-1.12, 0.0, stern_z + stern_h * 0.5 + 0.20), mat_oak)
        bc.add_box("stern_g_roof", (0.56, 0.70, 0.07), (-1.12, 0.0, stern_z + stern_h * 0.5 + 0.36), mat_dark)
        for gx in (-0.36, -0.02, 0.32, 0.66):
            for side in (-1, 1):
                bc.add_box(f"gun_{gx:.2f}_{side}", (0.11, 0.05, 0.09), (gx, side * 0.49, 0.44), mat_dark_win, bevel_w=0.005)
    # Raised forecastle (characteristic of Carrack/Nao & Galleon!)
    bc.add_box("forecastle", (0.56 if is_galleon else 0.50, 0.62, 0.34 if is_galleon else 0.28), (0.98, 0.0, 0.68), mat_oak)
    bc.add_box("fore_deck", (0.60 if is_galleon else 0.54, 0.66, 0.06), (0.98, 0.0, 0.86 if is_galleon else 0.83), mat_dark)

    for wy in (-0.18, 0.18):
        bc.add_box(f"st_w_{wy:.2f}", (0.06, 0.14, 0.20), (-1.38, wy, stern_z + 0.04), mat_dark_win)
    # Stern lantern
    lz_base = stern_z + stern_h * 0.5 + (0.40 if is_galleon else 0.08)
    bc.add_rod("lan_post", Vector((-1.30, 0, lz_base)), Vector((-1.30, 0, lz_base + 0.18)), 0.028, 0.024, 6, mat_dark)
    bc.add_rod("lan_glass", Vector((-1.30, 0, lz_base + 0.18)), Vector((-1.30, 0, lz_base + 0.34)), 0.065, 0.075, 6, mat_glass)
    bc.add_rod("lan_cap", Vector((-1.30, 0, lz_base + 0.34)), Vector((-1.30, 0, lz_base + 0.46)), 0.088, 0.012, 6, mat_brass)

    bow_base = Vector((1.12, 0.0, 0.72))
    bow_tip = Vector((2.08 if is_galleon else 1.88, 0.0, 1.12))
    bc.add_rod("bowsprit", bow_base, bow_tip, 0.046, 0.025, 8, mat_dark)

    # Taller 3-mast square-rigged silhouette
    main_x = 0.04
    main_h = 2.68 if is_galleon else 2.46
    bc.add_rod("mast_main", Vector((main_x, 0, 0.42)), Vector((main_x, 0, main_h)), 0.060, 0.032, 8, mat_dark)
    bc.add_rod("crows_nest", Vector((main_x, 0, 1.72)), Vector((main_x, 0, 1.86)), 0.12, 0.15, 10, mat_oak)
    bc.add_rod("yard_main", Vector((main_x + 0.06, -0.78, 1.66)), Vector((main_x + 0.06, 0.78, 1.66)), 0.030, 0.024, 6, mat_dark)
    bc.build_sail("MainSail", Vector((main_x + 0.09, 0.0, 1.24)), 1.42 if is_galleon else 1.32, 0.90, 0.25, mat_sail, yaw=0.18)
    bc.add_rod("yard_top", Vector((main_x + 0.05, -0.52, main_h - 0.32)), Vector((main_x + 0.05, 0.52, main_h - 0.32)), 0.024, 0.018, 6, mat_dark)
    bc.build_sail("TopSail", Vector((main_x + 0.07, 0.0, main_h - 0.58)), 0.94, 0.48, 0.15, mat_sail, yaw=0.18)
    bc.build_pennant("MainFlag", Vector((main_x, 0, main_h - 0.06)), 0.64, 0.18, mat_flag)

    fore_x = 0.76
    fore_h = 2.12 if is_galleon else 1.94
    bc.add_rod("mast_fore", Vector((fore_x, 0, 0.54)), Vector((fore_x, 0, fore_h)), 0.048, 0.026, 8, mat_dark)
    bc.add_rod("yard_fore", Vector((fore_x + 0.05, -0.56, 1.64)), Vector((fore_x + 0.05, 0.56, 1.64)), 0.024, 0.020, 6, mat_dark)
    bc.build_sail("ForeSail", Vector((fore_x + 0.07, 0.0, 1.30)), 1.02, 0.72, 0.18, mat_sail, yaw=0.18)
    bc.build_pennant("ForeFlag", Vector((fore_x, 0, fore_h - 0.06)), 0.48, 0.13, mat_flag)

    miz_x = -0.88
    bc.add_rod("mast_mizzen", Vector((miz_x, 0, stern_z + 0.2)), Vector((miz_x, 0, 2.16 if is_galleon else 1.98)), 0.038, 0.022, 8, mat_dark)
    bc.add_rod("yard_mizzen", Vector((miz_x + 0.04, -0.40, 1.78)), Vector((miz_x + 0.04, 0.40, 1.78)), 0.022, 0.018, 6, mat_dark)
    bc.build_sail("MizzenSail", Vector((miz_x + 0.06, 0.0, 1.50)), 0.72, 0.54, 0.14, mat_sail, yaw=0.18)
    bc.build_pennant("MizzenFlag", Vector((miz_x, 0, 2.10 if is_galleon else 1.92)), 0.40, 0.12, mat_flag)

    bc.build_jib("JibSail", Vector((fore_x + 0.02, 0.0, 1.78)), bow_tip * 0.96, Vector((1.18, 0.0, 0.80)), mat_sail)
    bc.add_rod("stay_jib", Vector((fore_x, 0, 1.84)), bow_tip, 0.010, 0.010, 4, mat_rope)
    bc.add_rod("stay_mf", Vector((main_x, 0, main_h - 0.22)), Vector((fore_x, 0, 1.80)), 0.010, 0.010, 4, mat_rope)
    bc.add_rod("stay_mm", Vector((main_x, 0, main_h - 0.24)), Vector((miz_x, 0, 1.88)), 0.010, 0.010, 4, mat_rope)

    out_glb = OUT_DIR / f"ship_{kind}_blender.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[OK] Exported {out_glb.name} ({out_glb.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    for k in ("carrack", "galleon"):
        build_variant(k)
