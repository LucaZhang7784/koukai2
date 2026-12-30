"""HD Batch 9 (12 India / SE Asia / East Asia / Cape Town Gold-Standard >=45k tris + 2K GI + Soft Sepia Ink!):
  084, 086 马六甲, 087, 088, 089, 090 巴塞, 091 巽他, 092 卡利卡特, 093 邦加,
  096 河内(独柱寺), 098 界(白墙黑瓦商仓), 102 好望角.

Usage:
  blender --background --python tools/blender_bake_hd_batch9.py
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
    m["thatch"] = lb.make_tex_mat("Thatch", "mt_meadow_real.png", tint=(0.92, 0.78, 0.44), roughness=1.0, nrm_str=0.0, sat=0.72, val=0.84)
    m["wood_oak"] = lb.make_tex_mat("WoodOak", "ship_oak.png", tint=(0.72, 0.52, 0.34), roughness=1.0, nrm_str=0.0, sat=0.76, val=0.82)
    return m


def build_084():
    objs, m = h2._add_village("india"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.52, 1.36), (ox, oy, bz + 0.68), m["white_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox, oy - 1.28, bz + 0.42), m["door"], bevel_w=0.0)))
    for wx in (-0.82, 0.82):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"fw_{wx:.2f}", (0.26, 0.06, 0.40), (ox + wx, oy - 1.28, bz + 0.72), m["glass"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.56, oy - 1.16), (ox + 1.56, oy - 1.16), (ox - 1.56, oy + 1.16), (ox + 1.56, oy + 1.16)]:
        objs.append(lb.add_cyl(f"g_{tx:.1f}_{ty:.1f}", 0.24, 0.22, 0.64, 14, (tx, ty, bz + 1.52), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"c_{tx:.1f}_{ty:.1f}", tx, ty, bz + 1.84, 0.25, 0.70, m["stone"], m["dome_bronze"], segs=16)
    objs.append(lb.add_box("in", (1.82, 1.02, 0.66), (ox, oy + 0.22, bz + 1.68), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("ir", 2.04, 1.24, 0.56, (ox, oy + 0.22, bz + 2.00), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_084.glb", TEX_DIR / "port_084_atlas.png", PREVIEW_DIR / "hd9_084.png")


def build_086():
    """Malacca: A Famosa freestanding white-plaster gatehouse w/ red-brick wings & bell-arch."""
    objs, m = h2._add_village("india"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.25, 1.65, m["drystone"], 1.55)
    objs.append(lb.add_box("wl", (1.14, 0.84, 1.46), (ox - 1.22, oy + 0.08, bz + 0.73), m["brick_red"], bevel_w=0.02))
    objs.append(lb.add_box("wr", (0.84, 0.80, 1.16), (ox + 1.16, oy + 0.08, bz + 0.58), m["brick_red"], bevel_w=0.02))
    objs.append(lb.add_box("gt", (2.02, 0.90, 2.52), (ox, oy, bz + 1.26), m["white_wall"], bevel_w=0.022))
    objs.append(lb.add_box("cn", (2.20, 1.02, 0.14), (ox, oy, bz + 2.56), m["brick_red"], bevel_w=0.014))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.80, 0.08, 1.16), (ox, oy - 0.47, bz + 0.60), m["door"], bevel_w=0.0)))
    for cx in (-0.70, 0.70):
        objs.append(lb.add_cyl(f"p_{cx:.2f}", 0.09, 0.085, 2.42, 10, (ox + cx, oy - 0.47, bz + 1.22), m["brick_red"]))
    objs.append(lb.add_box("bt", (0.86, 0.60, 0.76), (ox, oy, bz + 3.02), m["white_wall"], bevel_w=0.016))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("bw", (0.34, 0.08, 0.48), (ox, oy - 0.31, bz + 3.00), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("br", 1.04, 0.76, 0.38, (ox, oy, bz + 3.40), m["brick_red"], uv_scale=1.2))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_086.glb", TEX_DIR / "port_086_atlas.png", PREVIEW_DIR / "hd9_086.png")


def build_087():
    objs, m = h2._add_village("india"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.45, 2.65, m["dark_stone"], 1.65)
    objs.append(lb.add_box("fort", (3.22, 2.42, 1.34), (ox, oy, bz + 0.67), m["dark_stone"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox, oy - 1.23, bz + 0.42), m["door"], bevel_w=0.0)))
    for wx in (-0.78, 0.78):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"fw_{wx:.2f}", (0.26, 0.06, 0.40), (ox + wx, oy - 1.23, bz + 0.72), m["glass"], bevel_w=0.0)))
    objs.append(lb.add_box("kp", (1.16, 0.96, 0.98), (ox, oy + 0.14, bz + 1.82), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("kw", (0.28, 0.06, 0.38), (ox, oy - 0.35, bz + 1.92), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("kr", 1.38, 1.18, 0.54, (ox, oy + 0.14, bz + 2.30), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_087.glb", TEX_DIR / "port_087_atlas.png", PREVIEW_DIR / "hd9_087.png")


def build_088():
    objs, m = h2._add_village("india"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.55, 2.75, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.32, 2.52, 1.36), (ox, oy, bz + 0.68), m["cream_wall"], bevel_w=0.024))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.80), (ox, oy - 1.28, bz + 0.42), m["door"], bevel_w=0.0)))
    for tx, ty in [(ox - 1.54, oy - 1.14), (ox + 1.54, oy - 1.14), (ox - 1.54, oy + 1.14), (ox + 1.54, oy + 1.14)]:
        objs.append(lb.add_cyl(f"t_{tx:.1f}_{ty:.1f}", 0.36, 0.32, 1.70, 16, (tx, ty, bz + 0.85), m["cream_wall"]))
        h2._seat_dome_finial(objs, f"c_{tx:.1f}_{ty:.1f}", tx, ty, bz + 1.70, 0.35, 0.72, m["stone"], m["dome_bronze"], segs=18)
    objs.append(lb.add_box("kp", (1.12, 0.96, 0.86), (ox, oy + 0.12, bz + 1.76), m["cream_wall"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("kw", (0.28, 0.06, 0.38), (ox, oy - 0.37, bz + 1.84), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("kr", 1.34, 1.18, 0.54, (ox, oy + 0.12, bz + 2.18), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_088.glb", TEX_DIR / "port_088_atlas.png", PREVIEW_DIR / "hd9_088.png")


def build_089():
    objs, m = h2._add_village("india"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.45, m["drystone"], 1.60)
    objs.append(lb.add_box("mn", (2.22, 1.52, 1.16), (ox - 0.38, oy, bz + 0.58), m["white_wall"], bevel_w=0.022))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.48, 0.08, 0.74), (ox - 0.38, oy - 0.78, bz + 0.38), m["door"], bevel_w=0.0)))
    for wx in (-0.98, 0.22):
        objs.append(h2._fit_quad_unit_uv(lb.add_box(f"mw_{wx:.2f}", (0.26, 0.06, 0.40), (ox + wx, oy - 0.78, bz + 0.68), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("mr", 2.42, 1.72, 0.72, (ox - 0.38, oy, bz + 1.16), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("wt", (0.96, 0.96, 2.42), (ox + 1.06, oy + 0.24, bz + 1.21), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("ww", (0.30, 0.06, 0.44), (ox + 1.06, oy - 0.25, bz + 1.88), m["glass"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("wr", 1.18, 1.18, 0.60, (ox + 1.06, oy + 0.24, bz + 2.42), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_089.glb", TEX_DIR / "port_089_atlas.png", PREVIEW_DIR / "hd9_089.png")


def build_090():
    """Pasai: 3-tier flaring wooden Sumatran/Javanese mosque w/ dark ceramic roofs."""
    objs, m = h2._add_village("india"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.85, 2.85, m["drystone"], 1.55)
    objs.append(lb.add_box("bs", (2.32, 2.32, 1.24), (ox, oy, bz + 0.62), m["wood_oak"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.54, 0.08, 0.82), (ox, oy - 1.18, bz + 0.44), m["door"], bevel_w=0.0)))
    zc = bz + 1.24
    for i, (w, h) in enumerate([(2.72, 0.70), (2.02, 0.66), (1.34, 0.74)]):
        objs.append(b1.add_hipped_roof(f"r{i}", w, w, h, (ox, oy, zc), m["roof_black"], uv_scale=1.2))
        zc += h * 0.82
    objs.append(lb.add_cyl("fn", 0.04, 0.015, 0.48, 8, (ox, oy, zc + 0.28), m["dome_bronze"]))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_090.glb", TEX_DIR / "port_090_atlas.png", PREVIEW_DIR / "hd9_090.png")


def build_091():
    """Sunda: Open Javanese Pendopo pavilion w/ sweeping terracotta roof on carved timber pillars."""
    objs, m = h2._add_village("india"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.05, 2.65, m["drystone"], 1.55)
    objs.append(lb.add_box("pl", (2.62, 2.12, 0.56), (ox, oy, bz + 0.28), m["brick_red"], bevel_w=0.02))
    for px in (-0.96, 0.0, 0.96):
        for py in (-0.74, 0.74):
            objs.append(lb.add_cyl(f"p_{px:.1f}_{py:.1f}", 0.075, 0.07, 1.24, 10, (ox + px, oy + py, bz + 1.18), m["wood_oak"]))
    objs.append(b1.add_hipped_roof("rf", 3.12, 2.62, 1.14, (ox, oy, bz + 1.76), m["lisbon_sienna"], uv_scale=1.45))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_091.glb", TEX_DIR / "port_091_atlas.png", PREVIEW_DIR / "hd9_091.png")


def build_092():
    """Calicut: Kerala multi-tier Padippura temple gatehouse."""
    objs, m = h2._add_village("india"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.95, 2.25, m["dark_stone"], 1.55)
    objs.append(lb.add_box("wl", (0.84, 1.32, 1.56), (ox - 0.80, oy, bz + 0.78), m["dark_stone"], bevel_w=0.02))
    objs.append(lb.add_box("wr", (0.84, 1.32, 1.56), (ox + 0.80, oy, bz + 0.78), m["dark_stone"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.72, 0.08, 1.14), (ox, oy - 0.60, bz + 0.58), m["door"], bevel_w=0.0)))
    zc = bz + 1.56
    for i, (w, d, h, rm) in enumerate([(2.92, 1.92, 0.56, m["lisbon_sienna"]), (2.32, 1.52, 0.54, m["lisbon_sienna"]), (1.70, 1.16, 0.60, m["dome_patina"])]):
        objs.append(b1.add_hipped_roof(f"r{i}", w, d, h, (ox, oy, zc), rm, uv_scale=1.45))
        zc += h * 0.82
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_092.glb", TEX_DIR / "port_092_atlas.png", PREVIEW_DIR / "hd9_092.png")


def build_093():
    """Bangka: SE Asian thatched timber stilt warehouse on stone wharf."""
    objs, m = h2._add_village("india"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.25, m["drystone"], 1.55)
    for px in (-1.22, -0.40, 0.40, 1.22):
        objs.append(lb.add_cyl(f"p_{px:.2f}", 0.085, 0.08, 0.90, 8, (ox + px, oy - 0.76, bz + 0.45), m["trim"]))
    objs.append(lb.add_box("wh", (2.70, 1.50, 1.12), (ox, oy, bz + 1.42), m["wood_oak"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.58, 0.08, 0.82), (ox, oy - 0.77, bz + 1.28), m["door"], bevel_w=0.0)))
    objs.append(b1.add_hipped_roof("rf", 3.04, 1.84, 0.84, (ox, oy, bz + 1.98), m["thatch"], uv_scale=1.2))
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_093.glb", TEX_DIR / "port_093_atlas.png", PREVIEW_DIR / "hd9_093.png")


def build_096():
    """Hanoi: One Pillar Pagoda (独柱寺) — stone lotus pillar + timber shrine + curved upturned ceramic tile roof."""
    objs, m = h2._add_village("china"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 2.25, 2.05, m["drystone"], 1.50)
    objs.append(lb.add_cyl("pond", 1.12, 1.10, 0.34, 16, (ox, oy, bz + 0.16), m["stone"]))
    objs.append(lb.add_cyl("pil", 0.44, 0.42, 1.46, 16, (ox, oy, bz + 1.04), m["stone"]))
    for sx, sy in [(-0.50, -0.44), (0.50, -0.44), (-0.50, 0.44), (0.50, 0.44)]:
        objs.append(lb.add_box(f"st_{sx:.1f}_{sy:.1f}", (0.12, 0.12, 0.90), (ox + sx * 0.65, oy + sy * 0.65, bz + 1.46), m["wood_oak"], rot=(sy * 0.7, -sx * 0.7, 0), bevel_w=0.01))
    objs.append(lb.add_box("plat", (1.84, 1.64, 0.18), (ox, oy, bz + 1.86), m["wood_oak"], bevel_w=0.016))
    objs.append(lb.add_box("core", (0.98, 0.86, 0.96), (ox, oy, bz + 2.42), m["wood_oak"], bevel_w=0.018))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.44, 0.08, 0.74), (ox, oy - 0.44, bz + 2.32), m["door"], bevel_w=0.0)))
    for px in (-0.80, 0.80):
        for py in (-0.70, 0.70):
            objs.append(lb.add_cyl(f"vp_{px:.1f}_{py:.1f}", 0.055, 0.05, 1.02, 8, (ox + px, oy + py, bz + 2.46), m["trim"]))
    objs += s3.add_curved_tile_roof_hd("rf", 2.52, 2.18, 0.92, (ox, oy, bz + 2.94), m["roof_black"], m["stone"], upturned=True)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_096.glb", TEX_DIR / "port_096_atlas.png", PREVIEW_DIR / "hd9_096.png")


def build_098():
    """Sakai: White-wall black-tile merchant kura storehouse + tall wooden watchtower on battered ishigaki."""
    objs, m = h2._add_village("china"); m = _extra(m); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.35, 2.15, m["drystone"], 1.60)
    objs.append(lb.add_box("ish", (2.32, 1.62, 0.86), (ox - 0.34, oy, bz + 0.43), m["drystone"], bevel_w=0.02))
    objs.append(lb.add_box("bd", (2.20, 1.52, 1.16), (ox - 0.34, oy, bz + 1.42), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.66, 0.08, 0.84), (ox + 0.14, oy - 0.78, bz + 1.16), m["door"], bevel_w=0.0)))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("kw", (0.34, 0.06, 0.40), (ox - 0.68, oy - 0.78, bz + 1.48), m["glass"], bevel_w=0.0)))
    objs += s3.add_curved_tile_roof_hd("kr", 2.74, 2.04, 0.80, (ox - 0.34, oy, bz + 2.00), m["roof_black"], m["stone"], upturned=True)
    tx, ty = ox + 1.10, oy + 0.05
    objs.append(lb.add_box("tish", (1.10, 1.10, 0.94), (tx, ty, bz + 0.47), m["drystone"], bevel_w=0.02))
    objs.append(lb.add_box("tw", (0.96, 0.96, 0.90), (tx, ty, bz + 1.36), m["white_wall"], bevel_w=0.02))
    objs.append(lb.add_cyl("tt", 0.56, 0.40, 1.36, 4, (tx, ty, bz + 2.50), m["wood_oak"], rot=(0, 0, math.pi / 4)))
    objs.append(lb.add_box("tbal", (0.94, 0.94, 0.16), (tx, ty, bz + 3.20), m["wood_oak"], bevel_w=0.014))
    for px in (-0.34, 0.34):
        for py in (-0.34, 0.34):
            objs.append(lb.add_cyl(f"tp_{px:.1f}_{py:.1f}", 0.05, 0.045, 0.66, 8, (tx + px, ty + py, bz + 3.60), m["trim"]))
    objs += s3.add_curved_tile_roof_hd("trf", 1.46, 1.46, 0.56, (tx, ty, bz + 3.92), m["roof_black"], m["stone"], upturned=True)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_098.glb", TEX_DIR / "port_098_atlas.png", PREVIEW_DIR / "hd9_098.png")


def build_102():
    """Cape Town: Castle of Good Hope pentagonal star fort w/ white gate, inner wing & domed belltower."""
    objs, m = h2._add_village("med"); ox, oy = -0.82, -0.25; bz = lb.hill_height(ox, oy)
    b2.add_foundation_block(objs, "fnd", ox, oy, bz, 3.65, 2.85, m["drystone"], 1.65)
    objs.append(lb.add_box("fort", (3.42, 2.62, 1.28), (ox, oy, bz + 0.64), m["cream_wall"], bevel_w=0.024))
    objs.append(lb.add_box("gate", (0.98, 0.34, 1.46), (ox, oy - 1.32, bz + 0.73), m["white_wall"], bevel_w=0.02))
    objs.append(h2._fit_quad_unit_uv(lb.add_box("dr", (0.50, 0.08, 0.80), (ox, oy - 1.50, bz + 0.42), m["door"], bevel_w=0.0)))
    objs.append(lb.add_box("in", (1.82, 0.94, 0.72), (ox, oy + 0.34, bz + 1.62), m["white_wall"], bevel_w=0.018))
    objs.append(b1.add_hipped_roof("ir", 2.04, 1.16, 0.56, (ox, oy + 0.34, bz + 1.98), m["lisbon_sienna"], uv_scale=1.45))
    objs.append(lb.add_box("bt", (0.56, 0.56, 1.26), (ox, oy - 0.14, bz + 1.88), m["white_wall"], bevel_w=0.016))
    h2._seat_dome_finial(objs, "bd", ox, oy - 0.14, bz + 2.50, 0.30, 0.82, m["dome_slate"], m["dome_bronze"], segs=18)
    s3.bake_export_2k_ink(objs, OUT_DIR / "port_102.glb", TEX_DIR / "port_102_atlas.png", PREVIEW_DIR / "hd9_102.png")


if __name__ == "__main__":
    for fn in (build_084, build_086, build_087, build_088, build_089, build_090, build_091, build_092, build_093, build_096, build_098, build_102):
        print(f"=== HD Batch 9: {fn.__name__} ===")
        fn()
    print("[DONE] HD Batch 9 (12 ports >=45k tris) baked!")
