"""Export the approved MOONTOWN 3D ship meshes & clean gouache textures from model_3d_ship_moontown.py
for direct rendering inside Three.js (web/src/renderer/stage_3d/).

Outputs into web/assets/art/3d/:
  - ship_oak.png         (clean seamless horizontal oak-plank gouache texture — NO door X-braces/rivets)
  - ship_sail_linen.png  (exact woven sail-linen gouache texture)
  - ship_sail_cross.png  (sail linen + Order-of-Christ red cross)
  - ship_caravel.json    (exact triangles, linear RGB vertex colors, clean hull-aligned UVs)
  - ship_carrack.json    (large carrack variant)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import model_3d_ship_moontown as m3d  # noqa: E402

OUT_DIR = ROOT / "web" / "assets" / "art" / "3d"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def srgb_to_linear(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _build_clean_oak_plank_texture(paper_path: Path) -> np.ndarray:
    """Build a clean, seamless 256x256 horizontal oak-plank gouache luminance map
    with subtle paper tooth (ZERO barn-door X-braces, ZERO iron rivets).
    Values centered around ~234 so multiplying by vertex colors preserves warm sunlit oak."""
    H, W = 256, 256
    rng = np.random.default_rng(42)

    # Multi-scale horizontal wood fiber streaks (periodic in X so seamless)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    fiber = (
        np.sin(yy * 0.55 + np.sin(xx * 2.0 * math.pi / W) * 1.4) * 5.0
        + np.sin(yy * 1.35 + np.cos(xx * 4.0 * math.pi / W) * 0.9) * 3.5
        + np.sin(yy * 2.85 + np.sin(xx * 6.0 * math.pi / W) * 0.6) * 2.0
    )

    # Gentle organic gouache blotches blurred horizontally
    raw_noise = rng.normal(0.0, 9.0, (H, W)).astype(np.float32)
    # Tile-safe wrap blur
    padded = np.tile(raw_noise, (1, 3))
    blotch = cv2.GaussianBlur(padded, (25, 3), 6.0)[:, W : 2 * W]

    # 8 horizontal plank courses (32px tall each) with slight per-plank brightness shift
    plank_h = 32
    plank_idx = (yy // plank_h).astype(np.int32)
    plank_shifts = np.array([4.0, -5.0, 2.0, -3.0, 6.0, -4.0, 1.0, -2.0], dtype=np.float32)
    course_bias = plank_shifts[plank_idx % len(plank_shifts)]

    base = 234.0 + fiber + blotch * 0.65 + course_bias

    # Crisp thin horizontal plank seams (soft warm darkening)
    local_y = yy % plank_h
    seam_mask = np.where((local_y < 1.5) | (local_y > plank_h - 1.5), 0.78, 1.0).astype(np.float32)
    # Soft highlight on upper bevel of each plank
    bevel = np.where((local_y >= 1.5) & (local_y < 4.0), 1.045, 1.0).astype(np.float32)

    # Subtle staggered vertical butt-joints (one per plank course, tiny dark seam)
    for row in range(H // plank_h):
        jx = int((row * 97 + 41) % W)
        y0, y1 = row * plank_h + 2, (row + 1) * plank_h - 2
        base[y0:y1, max(0, jx - 1) : min(W, jx + 1)] *= 0.86

    lum = base * seam_mask * bevel

    # Mix real MOONTOWN paper grain tooth if available
    if paper_path.exists():
        paper = np.array(Image.open(paper_path).convert("L"), dtype=np.float32)
        paper_256 = cv2.resize(paper, (W, H), interpolation=cv2.INTER_AREA)
        p_norm = np.clip(paper_256 / max(1.0, float(paper_256.mean())), 0.92, 1.08)
        lum *= p_norm

    lum = np.clip(lum, 165.0, 255.0).astype(np.uint8)
    return np.repeat(lum[:, :, None], 3, axis=-1)


def export_textures() -> None:
    _oak, sail, _paper = m3d._get_textures()
    paper_path = ROOT / "web" / "assets" / "art" / "ui" / "title_paper_tex.png"
    clean_oak = _build_clean_oak_plank_texture(paper_path)
    Image.fromarray(clean_oak, "RGB").save(OUT_DIR / "ship_oak.png")

    Image.fromarray(np.clip(sail, 0, 255).astype(np.uint8), "RGB").save(OUT_DIR / "ship_sail_linen.png")

    # Build matching mainsail texture with Order-of-Christ warm terracotta cross
    cross_img = Image.fromarray(np.clip(sail, 0, 255).astype(np.uint8), "RGB").copy()
    d = ImageDraw.Draw(cross_img)
    col = (182, 86, 62)   # Warm terracotta red matching approved 2D ship
    ink = (76, 54, 40)    # Delicate warm sepia ink
    poly = [
        (106, 42), (150, 42), (140, 108),
        (206, 98), (206, 150), (140, 140),
        (150, 214), (106, 214), (116, 140),
        (50, 150), (50, 98), (116, 108),
    ]
    d.polygon(poly, fill=col, outline=ink, width=4)
    cross_img.save(OUT_DIR / "ship_sail_cross.png")
    print("Exported clean ship_oak.png, ship_sail_linen.png, ship_sail_cross.png")


def _lift_moontown_color(rgb: np.ndarray) -> tuple[float, float, float]:
    """Lift raw model_3d_ship_moontown RGB slightly warmer/brighter to match the approved
    sunlit golden-ochre gouache 2D ship under Three.js NoToneMapping + toon shading."""
    r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
    # Warm honey-oak shift for hull/deck/mast colors (leave flags/lantern/sails crisp)
    if r > 170 and g < 110 and b < 90:
        # Pennant flag: crisp warm terracotta-red
        return (198.0, 92.0, 64.0)
    if r > 200 and g > 165 and b < 120:
        # Stern lantern brass: bright warm lantern gold
        return (246.0, 208.0, 112.0)
    # Lift wood tones from dim [112..184] -> sunlit golden-ochre [154..216]
    lr = min(255.0, r * 1.18 + 16.0)
    lg = min(255.0, g * 1.18 + 14.0)
    lb = min(255.0, b * 1.08 + 8.0)
    return (lr, lg, lb)


def export_mesh(filename: str, is_large: bool, is_hero: bool) -> None:
    mesh = m3d.build_ship_mesh(is_large=is_large, is_hero=is_hero)
    all_v = np.concatenate([t.v for t in mesh.tris], axis=0)
    vmin = all_v.min(axis=0)
    vmax = all_v.max(axis=0)

    # Check stern symmetry numerically (raw model X < -0.5, excluding angled sails/flags)
    stern_ys = [
        float(v[1]) for t in mesh.tris if not t.is_sail and t.color[0] < 195
        for v in t.v if v[0] < -0.55 and v[2] > 0.35
    ]
    print(
        f"{filename}: {len(mesh.tris)} tris | raw bbox min={np.round(vmin,2)} max={np.round(vmax,2)} "
        f"| stern hull Y=[{min(stern_ys):.3f}, {max(stern_ys):.3f}]"
    )

    raw_len = float(max(vmax[0] - vmin[0], vmax[1] - vmin[1], 1e-3))
    scale = (3.0 if is_large else 2.55) / raw_len

    buckets: dict[str, dict[str, list]] = {
        "wood": {"pos": [], "col": [], "uv": []},
        "sail": {"pos": [], "col": [], "uv": []},
        "sail_cross": {"pos": [], "col": [], "uv": []},
        "flat": {"pos": [], "col": [], "uv": []},
    }
    for tri in mesh.tris:
        cr_i, cg_i, cb_i = float(tri.color[0]), float(tri.color[1]), float(tri.color[2])
        looks_like_sail = (cr_i > 192 and cg_i > 178 and cb_i > 145)
        is_flag = (cr_i > 160 and cg_i < 110 and cb_i < 90) or (
            abs(cr_i - 134) < 10 and abs(cg_i - 144) < 10 and abs(cb_i - 106) < 10
        )
        is_lantern = (cr_i > 200 and cg_i > 165 and cb_i < 120)

        if tri.is_sail and tri.sail_uv is not None:
            mat = "sail_cross"
        elif tri.is_sail or tri.mat == "sail" or looks_like_sail:
            mat = "sail"
        elif is_flag or is_lantern:
            mat = "flat"
        else:
            mat = "wood"

        b = buckets[mat]
        lr, lg, lb = _lift_moontown_color(tri.color)
        # Convert sRGB -> Linear RGB because Three.js BufferAttribute("color") expects linear space!
        cr = srgb_to_linear(lr / 255.0)
        cg = srgb_to_linear(lg / 255.0)
        cb = srgb_to_linear(lb / 255.0)

        # Pick clean planar projection per triangle normal so horizontal planks NEVER warp
        e1 = tri.v[1] - tri.v[0]
        e2 = tri.v[2] - tri.v[0]
        fn = np.cross(e1, e2)
        anx, any_, anz = abs(float(fn[0])), abs(float(fn[1])), abs(float(fn[2]))

        for vi in range(3):
            x, y, z = float(tri.v[vi, 0]), float(tri.v[vi, 1]), float(tri.v[vi, 2])
            # Convert Z-up -> Y-up, scale nicely
            tx, ty, tz = x * scale, z * scale, -y * scale
            # Slight flush tuck for the stern cabin box overhang so transom reads rock-solid
            b["pos"].extend([round(tx, 4), round(ty, 4), round(tz, 4)])
            b["col"].extend([round(cr, 4), round(cg, 4), round(cb, 4)])
            if tri.sail_uv is not None:
                u, v = float(tri.sail_uv[vi, 0]), 1.0 - float(tri.sail_uv[vi, 1])
                b["uv"].extend([round(u, 4), round(v, 4)])
            elif mat == "wood":
                if anz > anx and anz > any_:
                    # Deck / top surfaces: planks run fore-to-aft (along X)
                    u = tx * 0.65
                    v = tz * 1.15
                elif anx > any_:
                    # Stern transom & front bulkheads: horizontal planks across Y
                    u = tz * 0.85
                    v = ty * 1.15
                else:
                    # Hull sides (port/starboard): horizontal planks along X!
                    u = tx * 0.65
                    v = ty * 1.15
                b["uv"].extend([round(u, 4), round(v, 4)])
            else:
                u = (tx + tz) * 0.45
                v = ty * 0.75
                b["uv"].extend([round(u, 4), round(v, 4)])

    out = {"scale": round(scale, 5), "buckets": buckets}
    out_path = OUT_DIR / filename
    out_path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    export_textures()
    export_mesh("ship_caravel.json", is_large=False, is_hero=True)
    export_mesh("ship_carrack.json", is_large=True, is_hero=False)
