"""HD Batch 10 (12 Balkans / East Asia / Pacific Islands Gold-Standard >=45k tris + 2K GI + Soft Sepia Ink!):
  103 贝尔格莱德, 104 塔马塔夫, 106 旅顺, 107 雷堡桥, 108 棉兰老, 110 北海道(天守阁),
  111 基隆(红毛城), 112 关岛, 113 莫尔兹比港, 116 苏瓦, 118 欧胡岛, 119 塔希提.

Usage:
  blender --background --python tools/blender_bake_hd_batch10.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_batch1_bespoke as b1
import blender_bake_batch2_bespoke as b2
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch2 as h2

TEX_DIR = lb.TEX_DIR
OUT_DIR = TEX_DIR / "glb"
PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")


def _extra(m):
    m["dark_stone"] = lb.make_tex_mat("DarkStone", "mt_limestone_real.png", tint=(0.44, 0.46, 0.50), roughness=1.0, nrm_str=0.0, sat=0.18, val=0.66)
    m["thatch"] = lb.make_tex_mat("Thatch", "mt_meadow_real.png", tint=(0.94, 0.80, 0.46), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.84)
    m["wood_oak"] = lb.make_tex_mat("WoodOak", "ship_oak.png", tint=(0.72, 0.52, 0.34), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.82)
    m["stone_ochre"] = lb.make_tex_mat("StoneOchre", "mt_limestone_real.png", tint=(0.96, 0.80, 0.56), roughness=1.0, nrm_str=0.0, sat=0.68, val=0.94)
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


def build_103():
    """Belgrade: Kalemegdan Fortress bastion walls + tall red-brick keep tower."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.42, 1.36), (ox, oy, bz + 0.68), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox - 0.34, oy - 1.23, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("kp", (1.16, 1.16, 2.82), (ox + 0.66, oy + 0.24, bz + 2.10), m["brick_red"], bevel_w=0.022))
    for wz in (2.22, 2.98):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"kw_{wz:.2f}", (0.30, 0.06, 0.42), (ox + 0.66, oy - 0.35, bz + wz), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("kr", 1.38, 1.38, 0.66, (ox + 0.66, oy + 0.24, bz + 3.50), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_103.glb", TEX_DIR / "port_103_atlas.png", PREVIEW_DIR / "hd10_103.png")


def build_104():
    """Tamatave: Madagascar timber palisade fort w/ thatched central hall & wooden watchtower."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.55, m["drystone"], 1.60)
    objs.append(lb.add_box("pal", (3.22, 2.32, 1.04), (ox, oy, bz + 0.52), m["wood_oak"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.56, 0.08, 0.78), (ox, oy - 1.18, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("hl", (1.46, 1.16, 0.90), (ox - 0.50, oy + 0.14, bz + 1.48), m["cream_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("hw", (0.28, 0.06, 0.36), (ox - 0.50, oy - 0.45, bz + 1.56), m["glass"], bevel_w=0.0)))
    _add_layered_thatch(objs, "hr", 1.78, 1.46, 0.82, (ox - 0.50, oy + 0.14, bz + 1.92), m["thatch"])
    objs.append(lb.add_box("wt", (0.82, 0.82, 2.34), (ox + 0.96, oy + 0.24, bz + 1.60), m["wood_oak"], bevel_w=0.018))
    _add_layered_thatch(objs, "wr", 1.12, 1.12, 0.58, (ox + 0.96, oy + 0.24, bz + 2.76), m["thatch"], n_layers=3)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_104.glb", TEX_DIR / "port_104_atlas.png", PREVIEW_DIR / "hd10_104.png")


def build_106():
    """Lüshun: battered grey-stone sea bastion topped by a red-columned Chinese pavilion."""
    objs, m = h2._add_village("china"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.65, m["drystone_cool"], 1.60)
    objs.append(lb.add_box("bast", (2.62, 2.32, 1.76), (ox, oy, bz + 0.88), m["stone_cool"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 0.86), (ox, oy - 1.18, bz + 0.46), m["door"], bevel_w=0.0)))
    for px in (-0.64, 0.64):
        for py in (-0.54, 0.54):
            objs.append(lb.add_cyl(f"p_{px:.1f}_{py:.1f}", 0.075, 0.07, 1.06, 10, (ox + px, oy + py, bz + 2.28), m["brick_red"]))
    objs += s3.add_curved_tile_roof_hd("rf", 2.18, 1.98, 0.82, (ox, oy, bz + 2.82), m["roof_black"], m["stone"], upturned=True)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_106.glb", TEX_DIR / "port_106_atlas.png", PREVIEW_DIR / "hd10_106.png")


def build_107():
    """Leibaoqiao: Pacific thatched stilt hut w/ elevated veranda."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.35, m["drystone"], 1.55)
    for px in (-0.96, 0.0, 0.96):
        objs.append(lb.add_cyl(f"p_{px:.1f}", 0.085, 0.08, 0.94, 8, (ox + px, oy - 0.70, bz + 0.47), m["trim"]))
    objs.append(lb.add_box("ht", (2.22, 1.52, 1.02), (ox, oy, bz + 1.42), m["wood_oak"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.76), (ox, oy - 0.78, bz + 1.28), m["door"], bevel_w=0.0)))
    _add_layered_thatch(objs, "rf", 2.68, 1.96, 0.96, (ox, oy, bz + 1.92), m["thatch"])
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_107.glb", TEX_DIR / "port_107_atlas.png", PREVIEW_DIR / "hd10_107.png")


def build_108():
    """Mindanao: low stone Spanish fort w/ corner domed garita & thatched shed."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.12, 2.32, 1.32), (ox, oy, bz + 0.66), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox - 0.24, oy - 1.18, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_cyl("bt", 0.34, 0.30, 0.94, 16, (ox + 1.46, oy - 1.06, bz + 1.52), m["cream_wall"]))
    h2._seat_dome_finial(objs, "bc", ox + 1.46, oy - 1.06, bz + 1.98, 0.35, 0.72, m["stone"], m["dome_bronze"], segs=18)
    objs.append(lb.add_box("sh", (1.46, 0.90, 0.64), (ox - 0.34, oy + 0.22, bz + 1.60), m["wood_oak"], bevel_w=0.018))
    _add_layered_thatch(objs, "sr", 1.76, 1.18, 0.64, (ox - 0.34, oy + 0.22, bz + 1.92), m["thatch"], n_layers=3)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_108.glb", TEX_DIR / "port_108_atlas.png", PREVIEW_DIR / "hd10_108.png")


def build_110():
    """Hokkaido: white-wall black-tile Japanese 3-tier castle keep (天守阁) on battered ishigaki."""
    objs, m = h2._add_village("china"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.55, m["drystone"], 1.65)
    objs.append(lb.add_box("ish", (2.64, 2.22, 0.94), (ox, oy, bz + 0.47), m["drystone"], bevel_w=0.02))
    zc = bz + 0.94
    for ti, (tw, td, th, rh) in enumerate([(2.24, 1.84, 0.94, 0.54), (1.72, 1.42, 0.84, 0.50), (1.20, 1.00, 0.76, 0.60)]):
        objs.append(lb.add_box(f"b{ti}", (tw, td, th), (ox, oy, zc + th * 0.5), m["white_wall"], bevel_w=0.02))
        if ti == 0:
            objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.48, 0.08, 0.72), (ox, oy - td * 0.5 - 0.02, zc + 0.38), m["door"], bevel_w=0.0)))
        else:
            objs.append(h2._fit_quad_unit_uv(lb.add_box(f"w{ti}", (0.28, 0.06, 0.34), (ox, oy - td * 0.5 - 0.02, zc + th * 0.52), m["glass"], bevel_w=0.0)))
        objs += s3.add_curved_tile_roof_hd(f"r{ti}", tw + 0.76, td + 0.70, rh, (ox, oy, zc + th), m["roof_black"], m["stone"], upturned=True)
        zc += th + rh * 0.58
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_110.glb", TEX_DIR / "port_110_atlas.png", PREVIEW_DIR / "hd10_110.png")


def build_111():
    """Keelung: Fort San Domingo red-brick bastion fort w/ white triumphal gate & garitas."""
    objs, m = h2._add_village("china"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.65, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.42, 1.40), (ox, oy, bz + 0.70), m["brick_red"], bevel_w=0.024))
    objs.append(lb.add_box("gate", (0.98, 0.34, 1.48), (ox, oy - 1.22, bz + 0.74), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.80), (ox, oy - 1.40, bz + 0.44), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.56, oy - 1.14), (ox + 1.56, oy - 1.14)]:
        objs.append(lb.add_cyl(f"g_{tx:.1f}", 0.26, 0.24, 0.68, 14, (tx, ty, bz + 1.56), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"c_{tx:.1f}", tx, ty, bz + 1.90, 0.27, 0.72, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("in", (1.68, 0.94, 0.68), (ox, oy + 0.28, bz + 1.72), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("ir", 1.90, 1.16, 0.56, (ox, oy + 0.28, bz + 2.06), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_111.glb", TEX_DIR / "port_111_atlas.png", PREVIEW_DIR / "hd10_111.png")


def build_112():
    """Guam: white colonial watchtower w/ matte terracotta cone + small arched chapel."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.35, m["drystone"], 1.60)
    objs.append(lb.add_cyl("tw", 0.76, 0.62, 2.82, 20, (ox - 0.76, oy, bz + 1.41), m["white_wall"]))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("tw_w", (0.24, 0.06, 0.36), (ox - 0.76, oy - 0.70, bz + 2.18), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_cyl("tc", 0.84, 0.06, 0.88, 20, (ox - 0.76, oy, bz + 3.24), m["rib_sienna"]))
    objs.append(lb.add_box("ch", (1.46, 1.14, 0.90), (ox + 0.68, oy, bz + 0.50), m["white_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.46, 0.08, 0.70), (ox + 0.68, oy - 0.59, bz + 0.38), m["door"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("cr", 1.68, 1.36, 0.62, (ox + 0.68, oy, bz + 0.94), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_cyl("cv", 0.03, 0.018, 0.42, 8, (ox + 0.68, oy - 0.54, bz + 1.88), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_112.glb", TEX_DIR / "port_112_atlas.png", PREVIEW_DIR / "hd10_112.png")


def build_113():
    """Port Moresby: haus tambaran stilt spirit house w/ tall layered woven-thatch gable & carved mask."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 2.45, m["drystone"], 1.55)
    for sx in (ox - 0.90, ox + 0.90):
        for sy in (oy - 0.80, oy + 0.80):
            objs.append(lb.add_cyl(f"st_{sx:.1f}_{sy:.1f}", 0.12, 0.10, 1.16, 10, (sx, sy, bz + 0.58), m["wood_oak"]))
    objs.append(lb.add_box("deck", (2.26, 2.06, 0.18), (ox, oy, bz + 1.20), m["wood_oak"], bevel_w=0.016))
    objs.append(lb.add_box("hall", (2.02, 1.86, 0.52), (ox, oy, bz + 1.52), m["stone_ochre"], bevel_w=0.018))
    _add_layered_thatch(objs, "rf", 2.58, 2.38, 1.66, (ox, oy, bz + 1.72), m["thatch"], n_layers=5)
    objs.append(lb.add_box("msk", (0.76, 0.08, 0.82), (ox, oy - 1.16, bz + 2.06), m["brick_red"], bevel_w=0.014))
    objs.append(lb.add_box("mskt", (0.46, 0.10, 0.44), (ox, oy - 1.18, bz + 2.10), m["white_wall"], bevel_w=0.01))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_113.glb", TEX_DIR / "port_113_atlas.png", PREVIEW_DIR / "hd10_113.png")


def build_116():
    """Suva: Fiji bure w/ tall layered steep woven-thatch roof on low stone plinth."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.35, m["drystone"], 1.55)
    objs.append(lb.add_box("pl", (2.56, 1.96, 0.36), (ox, oy, bz + 0.18), m["drystone"], bevel_w=0.018))
    objs.append(lb.add_box("wl", (2.20, 1.64, 0.94), (ox, oy, bz + 0.83), m["stone_ochre"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.48, 0.08, 0.76), (ox, oy - 0.84, bz + 0.74), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("st", (0.68, 0.36, 0.24), (ox, oy - 1.10, bz + 0.12), m["wood_oak"], bevel_w=0.012))
    _add_layered_thatch(objs, "rf", 2.96, 2.36, 1.66, (ox, oy, bz + 1.24), m["thatch"], n_layers=5)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_116.glb", TEX_DIR / "port_116_atlas.png", PREVIEW_DIR / "hd10_116.png")


def build_118():
    """Oahu: Hawaiian heiau 3-step dark volcanic stone pyramid w/ open thatched pavilion."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.95, m["dark_stone"], 1.65)
    objs.append(lb.add_box("t1", (3.32, 2.62, 0.62), (ox, oy, bz + 0.31), m["dark_stone"], bevel_w=0.022))
    objs.append(lb.add_box("t2", (2.64, 2.04, 0.60), (ox, oy + 0.08, bz + 0.92), m["dark_stone"], bevel_w=0.02))
    objs.append(lb.add_box("t3", (1.98, 1.54, 0.50), (ox, oy + 0.12, bz + 1.46), m["dark_stone"], bevel_w=0.02))
    for si in range(5):
        objs.append(lb.add_box(f"st_{si}", (0.70, 0.30, 0.32 + si * 0.28), (ox, oy - 1.36 + si * 0.22, bz + 0.16 + si * 0.14), m["drystone"], bevel_w=0.012))
    pz = bz + 1.72
    for sx in (ox - 0.60, ox + 0.60):
        for sy in (oy - 0.34, oy + 0.54):
            objs.append(lb.add_cyl(f"p_{sx:.1f}_{sy:.1f}", 0.075, 0.068, 0.86, 10, (sx, sy, pz + 0.43), m["wood_oak"]))
    _add_layered_thatch(objs, "rf", 1.88, 1.52, 0.88, (ox, oy + 0.10, pz + 0.84), m["thatch"], n_layers=4)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_118.glb", TEX_DIR / "port_118_atlas.png", PREVIEW_DIR / "hd10_118.png")


def build_119():
    """Tahiti: Polynesian marae coral-stone terrace w/ 3 upright ahu stones + open thatched pavilion."""
    objs, m = h2._add_village("med"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.55, m["drystone"], 1.55)
    objs.append(lb.add_box("pl", (3.26, 2.26, 0.52), (ox, oy, bz + 0.26), m["cream_wall"], bevel_w=0.02))
    objs.append(lb.add_box("st", (0.96, 0.34, 0.28), (ox - 0.54, oy - 1.22, bz + 0.14), m["cream_wall"], bevel_w=0.014))
    for i, (sx, sh) in enumerate([(-1.26, 0.90), (-0.86, 1.12), (-0.46, 0.76)]):
        objs.append(lb.add_box(f"ahu_{i}", (0.28, 0.14, sh), (ox + sx, oy + 0.18, bz + 0.52 + sh * 0.5), m["drystone"], bevel_w=0.014))
    for sx in (ox + 0.12, ox + 1.20):
        for sy in (oy - 0.50, oy + 0.50):
            objs.append(lb.add_cyl(f"p_{sx:.1f}_{sy:.1f}", 0.075, 0.068, 0.90, 10, (sx, sy, bz + 0.96), m["wood_oak"]))
    _add_layered_thatch(objs, "rf", 1.72, 1.58, 0.88, (ox + 0.66, oy, bz + 1.40), m["thatch"], n_layers=4)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_119.glb", TEX_DIR / "port_119_atlas.png", PREVIEW_DIR / "hd10_119.png")


if __name__ == "__main__":
    for fn in (build_103, build_104, build_106, build_107, build_108, build_110, build_111, build_112, build_113, build_116, build_118, build_119):
        print(f"=== HD Batch 10: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 10 (12 ports >=45k tris) baked!")
