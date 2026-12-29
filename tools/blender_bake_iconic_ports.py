"""Builds & Cycles OptiX bakes 12 iconic real-world port landmark GLBs matching the REAL
port IDs in web/assets/data/world.json, with crisp FRAMED RECESSED WINDOWS & ARCHED DOORS!

Ports:
  1  塞维尔     port_001_seville.glb      (Giralda terracotta belltower + arched belfry)
  2  伊斯坦堡   port_002_istanbul.glb     (Hagia Sophia great dome + 4 slender minarets)
  9  比萨       port_009_pisa.glb         (Leaning Tower of Pisa!)
  13 威尼斯     port_013_venice.glb       (St. Mark's Campanile + arched Doge's Palace)
  16 雅典       port_016_athens.glb       (Parthenon marble columned Greek temple)
  18 亚力山卓   port_018_alexandria.glb   (Pharos 3-tier Lighthouse + golden beacon)
  29 伦敦       port_029_london.glb       (Tower of London White Tower + 4 corner turrets)
  33 阿母斯特丹 port_033_amsterdam.glb    (Dutch Windmill with timber sails + stepped gables)
  75 开罗       port_075_cairo.glb        (Great Pyramids of Giza)
  94 泉州       port_094_quanzhou.glb     (Twin Octagonal Stone Pagodas)
  95 澳门       port_095_macao.glb        (Ruins of St. Paul's baroque stone facade)
  99 长崎       port_099_nagasaki.glb     (Japanese multi-tier Tenshu castle keep)

Usage:
  blender --background --python tools/blender_bake_iconic_ports.py
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_regional_ports as rp


def add_framed_window(objs, name, loc, w, h, mat_frame, mat_glass, mat_sill, rot=(0, 0, 0)):
    """Real architectural recessed dark window + stone sill + surround frame (never invisible!)."""
    objs.append(rp.add_box(f"{name}_g", (w, 0.08, h), loc, mat_glass, rot=rot, bevel_w=0.004))
    objs.append(rp.add_box(f"{name}_s", (w + 0.08, 0.14, 0.05), (loc[0], loc[1], loc[2] - h * 0.5 - 0.02), mat_sill, rot=rot, bevel_w=0.008))
    objs.append(rp.add_box(f"{name}_t", (w + 0.06, 0.12, 0.05), (loc[0], loc[1], loc[2] + h * 0.5 + 0.02), mat_frame, rot=rot, bevel_w=0.008))


def add_windows_on_box(objs, prefix, cx, cy, z_base, w, d, h, rows, cols, mat_frame, mat_glass, mat_sill):
    """Populates all 4 faces of a building/tower with crisp framed windows!"""
    for r in range(rows):
        wz = z_base + (r + 0.52) * (h / rows)
        for c in range(cols):
            ox = cx - w * 0.36 + (c / max(1, cols - 1) if cols > 1 else 0.5) * w * 0.72
            add_framed_window(objs, f"{prefix}_f{r}_{c}", (ox, cy - d * 0.50 - 0.01, wz), 0.18, 0.28, mat_frame, mat_glass, mat_sill)
            add_framed_window(objs, f"{prefix}_b{r}_{c}", (ox, cy + d * 0.50 + 0.01, wz), 0.18, 0.28, mat_frame, mat_glass, mat_sill)
            oy = cy - d * 0.36 + (c / max(1, cols - 1) if cols > 1 else 0.5) * d * 0.72
            add_framed_window(objs, f"{prefix}_l{r}_{c}", (cx - w * 0.50 - 0.01, oy, wz), 0.18, 0.28, mat_frame, mat_glass, mat_sill, rot=(0, 0, math.pi * 0.5))
            add_framed_window(objs, f"{prefix}_r{r}_{c}", (cx + w * 0.50 + 0.01, oy, wz), 0.18, 0.28, mat_frame, mat_glass, mat_sill, rot=(0, 0, math.pi * 0.5))


def build_iconic(port_id: int, out_name: str):
    rp.clear_scene()
    if port_id in (29, 33):
        rp.setup_cycles(sun_col=(0.94, 0.94, 0.98), sky_col=(0.60, 0.68, 0.78))
    elif port_id in (1, 2, 18, 75):
        rp.setup_cycles(sun_col=(1.0, 0.90, 0.72), sky_col=(0.62, 0.70, 0.80))
    else:
        rp.setup_cycles()

    grass = rp.make_tex_mat("Meadow", "mt_meadow_real.png", tint=(0.48, 0.50, 0.34), sat=0.72, val=0.92)
    sand = rp.make_tex_mat("Sand", "mt_ochre_real.png", tint=(0.78, 0.68, 0.50), sat=0.58, val=0.90)
    cobble = rp.make_tex_mat("Cobble", "mt_cobble_real.png", tint=(0.94, 0.88, 0.78), sat=0.80)
    drystone = rp.make_tex_mat("DryStone", "mt_drystone_real.png", tint=(0.88, 0.84, 0.76), sat=0.78)
    wood = rp.make_tex_mat("Wood", "ship_oak.png", tint=(0.74, 0.54, 0.36), sat=0.80)
    stone = rp.make_tex_mat("Limestone", "mt_limestone_real.png", tint=(0.98, 0.93, 0.84), sat=0.72)
    marble = rp.make_tex_mat("Marble", "mt_limestone_real.png", tint=(1.02, 1.00, 0.96), sat=0.35)
    brick = rp.make_tex_mat("Brick", "mt_limestone_real.png", tint=(0.96, 0.72, 0.58), sat=0.68)
    plaster = rp.make_tex_mat("Plaster", "mt_limestone_real.png", tint=(1.00, 0.96, 0.88), sat=0.55)
    roof_red = rp.make_tex_mat("RoofRed", "mt_terracotta_real.png", tint=(0.96, 0.78, 0.68), sat=0.60, val=0.90)
    slate = rp.make_solid_mat("Slate", (0.28, 0.34, 0.40))
    jade = rp.make_solid_mat("JadeSlate", (0.28, 0.44, 0.42))
    dome_teal = rp.make_solid_mat("DomeTeal", (0.48, 0.60, 0.58))
    vermilion = rp.make_solid_mat("Vermilion", (0.64, 0.28, 0.22))
    fol = rp.make_tex_mat("Fol", "mt_olive_real.png", tint=(0.80, 0.90, 0.68), sat=0.76)
    trim = rp.make_solid_mat("Trim", (0.34, 0.25, 0.18))
    glass = rp.make_solid_mat("Glass", (0.09, 0.08, 0.09))
    sill = rp.make_solid_mat("Sill", (0.86, 0.80, 0.70))
    gold = rp.make_solid_mat("Brass", (0.82, 0.66, 0.30), metallic=0.35)
    lantern = rp.make_solid_mat("Glow", (1.0, 0.88, 0.52))
    sail_mat = rp.make_solid_mat("MillSail", (0.92, 0.88, 0.78))

    ground = sand if port_id in (2, 18, 75) else grass
    objs = rp.add_terrain_and_pier(ground, cobble, stone, drystone, wood, trim, lantern)
    bz = rp.hill_height(-1.0, -0.5)

    # Surround village cluster with real framed windows
    houses = [(1.25, -0.52, 0.14, 1.26, 0.96, 0.84), (2.28, 0.20, -0.22, 1.12, 0.88, 0.78), (1.18, 0.96, 0.06, 1.40, 1.00, 0.92), (-2.38, 0.62, 0.28, 1.14, 0.90, 0.80), (0.32, 2.22, 0.10, 1.36, 0.98, 0.88)]
    h_roof = slate if port_id in (29, 33) else (jade if port_id in (94, 99) else roof_red)
    h_wall = brick if port_id in (1, 13, 33) else plaster
    for i, (hx, hy, rz, w, d, h) in enumerate(houses):
        hz = rp.hill_height(hx, hy) - 0.08
        if port_id in (2, 18, 75):
            objs += rp.add_flat_house(f"h{i}", (hx, hy, hz), rz, w, d, h, sand, trim, glass, sill)
        else:
            objs += rp.add_pitched_house(f"h{i}", (hx, hy, hz), rz, w, d, h, h_wall, h_roof, trim, glass, corrugated=True, upturned=(port_id in (94, 99)))

    # Bespoke iconic landmark for EACH real port!
    if port_id == 1:  # 塞维尔: 吉拉尔达钟楼
        objs.append(rp.add_box("gv_base", (1.65, 1.65, 3.85), (-1.0, -0.35, bz + 1.80), brick))
        add_windows_on_box(objs, "gv_w", -1.0, -0.35, bz + 0.8, 1.65, 1.65, 2.6, 3, 2, trim, glass, sill)
        objs.append(rp.add_box("gv_belfry", (1.32, 1.32, 1.05), (-1.0, -0.35, bz + 4.25), stone))
        add_windows_on_box(objs, "gv_b", -1.0, -0.35, bz + 3.8, 1.32, 1.32, 0.9, 1, 2, trim, glass, sill)
        objs.append(rp.add_box("gv_top", (0.78, 0.78, 0.78), (-1.0, -0.35, bz + 5.15), stone))
        objs.append(rp.add_cyl("gv_fin", 0.04, 0.01, 0.65, 8, (-1.0, -0.35, bz + 5.85), gold))
    elif port_id == 2:  # 伊斯坦堡: 圣索菲亚大教堂 (giant dome + 4 pencil minarets!)
        objs.append(rp.add_box("hs_hall", (2.65, 2.35, 2.15), (-0.92, -0.25, bz + 0.95), brick))
        add_windows_on_box(objs, "hs_w", -0.92, -0.25, bz + 0.55, 2.65, 2.35, 1.4, 2, 3, trim, glass, sill)
        objs.append(rp.add_dome("hs_dome", 1.18, (-0.92, -0.25, bz + 2.12), dome_teal, stretch_z=0.78))
        objs.append(rp.add_cyl("hs_fin", 0.04, 0.01, 0.65, 8, (-0.92, -0.25, bz + 3.22), gold))
        for mx, my in [(-2.35, -1.45), (0.50, -1.45), (-2.35, 0.95), (0.50, 0.95)]:
            objs.append(rp.add_cyl(f"mn_{mx:.1f}_{my:.1f}", 0.22, 0.16, 4.65, 12, (mx, my, bz + 2.25), marble))
            objs.append(rp.add_cyl(f"mnb_{mx:.1f}_{my:.1f}", 0.29, 0.29, 0.14, 12, (mx, my, bz + 3.75), sill))
            objs.append(rp.add_cyl(f"mnc_{mx:.1f}_{my:.1f}", 0.19, 0.02, 0.95, 12, (mx, my, bz + 4.98), dome_teal))
    elif port_id == 9:  # 比萨: 比萨斜塔 (iconic 6-tier tilting marble cylinder!)
        tilt = (0.0, math.radians(7.5), 0.0)
        for ti in range(6):
            tx = -1.0 + ti * 0.11
            tz = bz + 0.55 + ti * 0.72
            objs.append(rp.add_cyl(f"ps_{ti}", 0.68 - ti * 0.02, 0.66 - ti * 0.02, 0.66, 16, (tx, -0.35, tz), marble, rot=tilt))
            objs.append(rp.add_cyl(f"psr_{ti}", 0.74 - ti * 0.02, 0.74 - ti * 0.02, 0.09, 16, (tx, -0.35, tz + 0.34), sill, rot=tilt))
        objs.append(rp.add_cyl("ps_top", 0.44, 0.42, 0.72, 14, (-1.0 + 6 * 0.11, -0.35, bz + 4.88), marble, rot=tilt))
    elif port_id == 13:  # 威尼斯: 圣马可钟楼 + 总督府
        objs.append(rp.add_box("vn_pal", (2.15, 1.55, 1.75), (-0.45, -0.25, bz + 0.78), brick))
        add_windows_on_box(objs, "vn_pw", -0.45, -0.25, bz + 0.35, 2.15, 1.55, 1.25, 2, 3, sill, glass, sill)
        objs.append(rp.add_box("vn_camp", (0.98, 0.98, 4.45), (-1.75, -0.65, bz + 2.15), brick))
        add_windows_on_box(objs, "vn_cw", -1.75, -0.65, bz + 1.2, 0.98, 0.98, 2.6, 3, 1, trim, glass, sill)
        objs.append(rp.add_box("vn_belf", (1.06, 1.06, 0.78), (-1.75, -0.65, bz + 4.65), marble))
        objs.append(rp.add_cyl("vn_spire", 0.76, 0.03, 1.45, 4, (-1.75, -0.65, bz + 5.72), roof_red, rot=(0, 0, math.pi / 4)))
        objs.append(rp.add_cyl("vn_fin", 0.03, 0.01, 0.45, 8, (-1.75, -0.65, bz + 6.56), gold))
    elif port_id == 16:  # 雅典: 帕特农神庙
        objs.append(rp.add_box("pt_base", (2.85, 1.85, 0.45), (-0.95, -0.35, bz + 0.25), marble))
        objs.append(rp.add_box("pt_cella", (1.95, 1.05, 1.45), (-0.95, -0.35, bz + 1.15), stone))
        for cx in (-2.15, -1.65, -1.15, -0.65, -0.15, 0.35):
            for cy in (-1.12, 0.42):
                objs.append(rp.add_cyl(f"pc_{cx:.1f}_{cy:.1f}", 0.11, 0.09, 1.55, 10, (cx, cy, bz + 1.20), marble))
        objs.append(rp.add_box("pt_ent", (2.82, 1.82, 0.24), (-0.95, -0.35, bz + 2.08), marble))
        objs.append(rp.add_cyl("pt_ped", 1.15, 0.05, 0.65, 4, (-0.95, -0.35, bz + 2.48), roof_red, rot=(0, 0, math.pi / 4)))
    elif port_id == 18:  # 亚力山卓: 亚历山大灯塔
        objs.append(rp.add_box("ph_1", (1.65, 1.65, 2.15), (-1.0, -0.45, bz + 1.05), marble))
        add_windows_on_box(objs, "ph_w1", -1.0, -0.45, bz + 0.45, 1.65, 1.65, 1.4, 2, 2, trim, glass, sill)
        objs.append(rp.add_cyl("ph_2", 0.72, 0.68, 1.65, 8, (-1.0, -0.45, bz + 2.95), marble))
        objs.append(rp.add_cyl("ph_3", 0.48, 0.46, 0.95, 12, (-1.0, -0.45, bz + 4.25), lantern))
        objs.append(rp.add_dome("ph_cap", 0.50, (-1.0, -0.45, bz + 4.78), gold, stretch_z=1.15))
    elif port_id == 29:  # 伦敦: 伦敦塔白塔
        objs.append(rp.add_box("lt_keep", (2.15, 1.95, 2.85), (-1.0, -0.35, bz + 1.35), marble))
        add_windows_on_box(objs, "lt_w", -1.0, -0.35, bz + 0.55, 2.15, 1.95, 2.0, 2, 3, trim, glass, sill)
        for tx, ty in [(-2.02, -1.28), (0.02, -1.28), (-2.02, 0.58), (0.02, 0.58)]:
            objs.append(rp.add_cyl(f"lt_t_{tx:.1f}_{ty:.1f}", 0.34, 0.34, 3.65, 10, (tx, ty, bz + 1.85), marble))
            objs.append(rp.add_cyl(f"lt_c_{tx:.1f}_{ty:.1f}", 0.42, 0.04, 0.85, 10, (tx, ty, bz + 4.08), slate))
    elif port_id == 33:  # 阿母斯特丹: 荷兰风车!
        objs.append(rp.add_cyl("wm_body", 0.98, 0.58, 3.35, 12, (-1.05, -0.35, bz + 1.65), brick))
        objs.append(rp.add_dome("wm_cap", 0.62, (-1.05, -0.35, bz + 3.38), slate, stretch_z=0.9))
        objs.append(rp.add_box("wm_door", (0.28, 0.12, 0.56), (-1.05, -1.28, bz + 0.42), glass))
        add_framed_window(objs, "wm_w1", (-1.05, -1.08, bz + 1.85), 0.20, 0.28, trim, glass, sill)
        # Iconic 4-blade timber Dutch windmill sails!
        hub = Vector((-1.05, -1.06, bz + 2.95))
        for si in range(4):
            ang = si * (math.pi * 0.5) + 0.42
            dx, dz = math.cos(ang), math.sin(ang)
            objs.append(rp.add_box(f"wm_arm_{si}", (0.10, 0.08, 2.05), (hub.x + dx * 0.95, hub.y, hub.z + dz * 0.95), trim, rot=(0, -ang + math.pi * 0.5, 0)))
            objs.append(rp.add_box(f"wm_sail_{si}", (0.38, 0.04, 1.55), (hub.x + dx * 1.15, hub.y - 0.04, hub.z + dz * 1.15), sail_mat, rot=(0, -ang + math.pi * 0.5, 0)))
    elif port_id == 75:  # 开罗: 吉萨大金字塔!
        objs.append(rp.add_cyl("pyr_main", 2.05, 0.04, 2.95, 4, (-1.05, -0.15, bz + 1.38), sand, rot=(0, 0, math.pi / 4)))
        objs.append(rp.add_cyl("pyr_sub", 1.35, 0.04, 1.95, 4, (0.85, 0.65, bz + 0.92), sand, rot=(0, 0, math.pi / 4)))
    elif port_id == 94:  # 泉州: 开元寺双塔!
        for idx, px in enumerate((-1.75, -0.15)):
            for ti in range(5):
                s = 1.0 - ti * 0.14
                tz = bz + 0.55 + ti * 0.82
                objs.append(rp.add_cyl(f"qz_{idx}_{ti}", 0.56 * s, 0.52 * s, 0.62, 8, (px, -0.35, tz), marble))
                objs.append(rp.add_cyl(f"qzr_{idx}_{ti}", 0.78 * s, 0.50 * s, 0.24, 8, (px, -0.35, tz + 0.38), jade))
            objs.append(rp.add_cyl(f"qzf_{idx}", 0.03, 0.01, 0.62, 8, (px, -0.35, bz + 4.92), gold))
    elif port_id == 95:  # 澳门: 大三巴牌坊!
        objs.append(rp.add_box("mc_st", (2.25, 0.45, 0.35), (-1.0, -0.55, bz + 0.20), marble))
        objs.append(rp.add_box("mc_wall", (2.15, 0.36, 2.85), (-1.0, -0.35, bz + 1.68), marble))
        objs.append(rp.add_box("mc_top", (1.35, 0.36, 1.15), (-1.0, -0.35, bz + 3.65), marble))
        objs.append(rp.add_cyl("mc_ped", 0.78, 0.04, 0.82, 4, (-1.0, -0.35, bz + 4.58), marble, rot=(0, 0, math.pi / 4)))
        for wx in (-1.58, -1.0, -0.42):
            add_framed_window(objs, f"mc_w1_{wx:.1f}", (wx, -0.54, bz + 1.15), 0.26, 0.62, trim, glass, sill)
            add_framed_window(objs, f"mc_w2_{wx:.1f}", (wx, -0.54, bz + 2.38), 0.22, 0.46, trim, glass, sill)
        add_framed_window(objs, "mc_w3", (-1.0, -0.54, bz + 3.62), 0.24, 0.48, trim, glass, sill)
    elif port_id == 99:  # 长崎: 日本天守阁!
        objs.append(rp.add_box("ng_stone", (2.35, 2.15, 1.35), (-1.0, -0.35, bz + 0.55), drystone))
        y_cur = bz + 1.25
        for ti in range(4):
            s = 1.0 - ti * 0.20
            objs.append(rp.add_box(f"ng_w{ti}", (1.68 * s, 1.56 * s, 0.92), (-1.0, -0.35, y_cur + 0.46), marble))
            add_windows_on_box(objs, f"ng_win{ti}", -1.0, -0.35, y_cur + 0.16, 1.68 * s, 1.56 * s, 0.55, 1, 2 if ti < 2 else 1, trim, glass, sill)
            objs.append(rp.add_cyl(f"ng_r{ti}", 1.72 * s, 0.68 * s, 0.46, 4, (-1.0, -0.35, y_cur + 1.02), jade, rot=(0, 0, math.pi / 4)))
            y_cur += 1.18
        objs.append(rp.add_cyl("ng_fin", 0.04, 0.01, 0.55, 8, (-1.0, -0.35, y_cur + 0.35), gold))

    # Foliage
    for i, (cx, cy, ch) in enumerate([(-3.1, -0.3, 2.3), (3.05, -0.2, 2.2), (3.15, 1.3, 2.4)]):
        objs += rp.add_cypress(f"c{i}", (cx, cy, rp.hill_height(cx, cy) - 0.05), ch, fol, trim)

    rp.bake_and_export(objs, out_name)


ICONICS = [
    (1, "port_001_seville"),
    (2, "port_002_istanbul"),
    (9, "port_009_pisa"),
    (13, "port_013_venice"),
    (16, "port_016_athens"),
    (18, "port_018_alexandria"),
    (29, "port_029_london"),
    (33, "port_033_amsterdam"),
    (75, "port_075_cairo"),
    (94, "port_094_quanzhou"),
    (95, "port_095_macao"),
    (99, "port_099_nagasaki"),
]

if __name__ == "__main__":
    for pid, nm in ICONICS:
        print(f"=== Baking iconic port {pid}: {nm} ===")
        build_iconic(pid, nm)
