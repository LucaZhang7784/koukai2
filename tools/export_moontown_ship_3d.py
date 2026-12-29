"""Export the approved MOONTOWN 3D ship meshes & high-res 1024x1024 gouache textures
from model_3d_ship_moontown.py for Three.js (web/src/renderer/stage_3d/).

Outputs into web/assets/art/3d/:
  - ship_oak.png         (1024x1024 seamless horizontal oak planks, knots, bevels, paper tooth)
  - ship_sail_linen.png  (1024x1024 fine woven canvas, stitched seams, running-stitch ticks)
  - ship_sail_cross.png  (1024x1024 sail linen + crisp Order-of-Christ terracotta cross)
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
TEX_SZ = 1024


def srgb_to_linear(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _tile_blur(arr: np.ndarray, kx: int, ky: int, sigma: float) -> np.ndarray:
    H, W = arr.shape[:2]
    pad_x = max(1, W // 2)
    pad_y = max(1, H // 2)
    tiled = np.pad(arr, ((pad_y, pad_y), (pad_x, pad_x)), mode="wrap")
    blurred = cv2.GaussianBlur(tiled, (kx, ky), sigma)
    return blurred[pad_y : pad_y + H, pad_x : pad_x + W]


def _build_clean_oak_plank_texture(paper_path: Path) -> np.ndarray:
    """1024x1024 seamless horizontal oak-plank gouache luminance map with rich wood grain,
    subtle knots, crisp bevel highlights, staggered butt-joints, and real paper tooth."""
    H = W = TEX_SZ
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # Multi-scale tileable horizontal wood grain fibers
    u = xx * (2.0 * math.pi / W)
    fiber = (
        np.sin(yy * 0.22 + np.sin(u) * 2.2 + np.cos(u * 2.0) * 1.1) * 5.2
        + np.sin(yy * 0.58 + np.cos(u * 2.0) * 1.4 + np.sin(u * 3.0) * 0.7) * 3.6
        + np.sin(yy * 1.32 + np.sin(u * 4.0) * 0.9) * 2.2
        + np.sin(yy * 2.75 + np.cos(u * 5.0) * 0.5) * 1.2
    )

    # Fine horizontal gouache brush streaks (seamless)
    noise_fine = _tile_blur(rng.normal(0.0, 12.0, (H, W)).astype(np.float32), 45, 3, 9.0)
    noise_macro = _tile_blur(rng.normal(0.0, 10.0, (H, W)).astype(np.float32), 81, 21, 18.0)

    # 8 horizontal plank courses (128px tall each) with organic per-plank tone variation
    plank_h = 128
    plank_idx = (yy // plank_h).astype(np.int32)
    plank_shifts = np.array([4.5, -5.5, 2.5, -3.5, 6.0, -4.5, 1.5, -2.5], dtype=np.float32)
    base = 234.0 + fiber + noise_fine * 0.65 + noise_macro * 0.35 + plank_shifts[plank_idx % len(plank_shifts)]

    # Subtle hand-painted oak knots (small & tasteful, strictly inside plank bands)
    for ki in range(10):
        row = ki % 8
        kx = float((ki * 233 + 117) % W)
        ky = float(row * plank_h + 36 + (ki * 29) % 56)
        dx = np.minimum(np.abs(xx - kx), W - np.abs(xx - kx)) / 36.0
        dy = (yy - ky) / 14.0
        dist = np.sqrt(dx * dx + dy * dy)
        knot = np.exp(-dist * dist * 2.6) * (0.86 + 0.14 * np.cos(dist * 9.0))
        base -= knot * 18.0

    # Crisp horizontal plank seams + subtle bevel highlight on upper lip
    local_y = yy % plank_h
    seam_mask = np.where((local_y < 3.5) | (local_y > plank_h - 3.5), 0.74, 1.0).astype(np.float32)
    seam_soft = np.where(((local_y >= 3.5) & (local_y < 7.0)) | ((local_y <= plank_h - 3.5) & (local_y > plank_h - 7.0)), 0.91, 1.0).astype(np.float32)
    bevel = np.where((local_y >= 7.0) & (local_y < 14.0), 1.04, 1.0).astype(np.float32)

    # Staggered vertical butt-joints + subtle twin wooden treenails near joints
    for row in range(H // plank_h):
        for j_idx in range(2):
            jx = int((row * 389 + j_idx * 512 + 164) % W)
            y0, y1 = row * plank_h + 4, (row + 1) * plank_h - 4
            base[y0:y1, max(0, jx - 2) : min(W, jx + 2)] *= 0.80
            for nx_off in (-14, 14):
                nx = (jx + nx_off) % W
                for ny_off in (30, plank_h - 30):
                    ny = row * plank_h + ny_off
                    cv2.circle(base, (nx, ny), 4, float(base[ny, nx] * 0.80), -1, lineType=cv2.LINE_AA)

    lum = base * seam_mask * seam_soft * bevel

    # Mix real MOONTOWN paper grain tooth
    if paper_path.exists():
        paper = np.array(Image.open(paper_path).convert("L"), dtype=np.float32)
        paper_hr = cv2.resize(paper, (W, H), interpolation=cv2.INTER_CUBIC)
        p_norm = np.clip(paper_hr / max(1.0, float(paper_hr.mean())), 0.92, 1.08)
        lum *= p_norm

    lum = np.clip(lum, 158.0, 255.0).astype(np.uint8)
    return np.repeat(lum[:, :, None], 3, axis=-1)


def _build_sail_linen_texture(paper_path: Path) -> np.ndarray:
    """1024x1024 crisp woven sailcloth linen with stitched seams & subtle running stitches."""
    H = W = TEX_SZ
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # Fine canvas weave
    weave = (
        np.sin(xx * 0.92) * 3.0
        + np.sin(yy * 1.05) * 3.4
        + np.sin((xx + yy) * 0.31) * 1.2
    )
    noise = _tile_blur(rng.normal(0.0, 7.5, (H, W)).astype(np.float32), 19, 19, 4.0)
    blotch = _tile_blur(rng.normal(0.0, 6.0, (H, W)).astype(np.float32), 85, 85, 22.0)

    sail = np.empty((H, W, 3), dtype=np.float32)
    sail[..., 0] = 236.0 + weave + noise * 0.65 + blotch * 0.45
    sail[..., 1] = 223.0 + weave * 0.95 + noise * 0.60 + blotch * 0.40
    sail[..., 2] = 194.0 + weave * 0.80 + noise * 0.50 + blotch * 0.32

    # Crisp vertical sailcloth seams with delicate stitched tick marks
    for sx in (170, 341, 512, 682, 853):
        sail[:, sx - 2 : sx + 2, :] *= 0.88
        for sy in range(8, H, 22):
            sail[sy : sy + 10, sx - 6 : sx - 4, :] *= 0.84
            sail[sy : sy + 10, sx + 4 : sx + 6, :] *= 0.84

    # Subtle stitched hem borders near top and bottom
    for hy in (24, H - 24):
        sail[hy - 2 : hy + 2, :, :] *= 0.89

    # Warm sun-bleached top-to-bottom gradient
    grad = np.linspace(1.04, 0.92, H, dtype=np.float32)[:, None, None]
    sail *= grad

    if paper_path.exists():
        paper = np.array(Image.open(paper_path).convert("L"), dtype=np.float32)
        paper_hr = cv2.resize(paper, (W, H), interpolation=cv2.INTER_CUBIC)
        p_norm = np.clip(paper_hr / max(1.0, float(paper_hr.mean())), 0.94, 1.06)[..., None]
        sail *= p_norm

    return np.clip(sail, 0, 255).astype(np.uint8)


def export_textures() -> None:
    paper_path = ROOT / "web" / "assets" / "art" / "ui" / "title_paper_tex.png"
    clean_oak = _build_clean_oak_plank_texture(paper_path)
    Image.fromarray(clean_oak, "RGB").save(OUT_DIR / "ship_oak.png")

    sail = _build_sail_linen_texture(paper_path)
    Image.fromarray(sail, "RGB").save(OUT_DIR / "ship_sail_linen.png")

    # Crisp 1024x1024 mainsail with Order-of-Christ warm terracotta cross
    cross_img = Image.fromarray(sail, "RGB").copy()
    d = ImageDraw.Draw(cross_img)
    col = (182, 86, 62)
    ink = (74, 52, 38)
    s = TEX_SZ / 256.0
    poly = [
        (106 * s, 42 * s), (150 * s, 42 * s), (140 * s, 108 * s),
        (206 * s, 98 * s), (206 * s, 150 * s), (140 * s, 140 * s),
        (150 * s, 214 * s), (106 * s, 214 * s), (116 * s, 140 * s),
        (50 * s, 150 * s), (50 * s, 98 * s), (116 * s, 108 * s),
    ]
    d.polygon(poly, fill=col, outline=ink, width=14)
    # Subtle inner painted highlight along cross arms
    cross_arr = np.array(cross_img, dtype=np.float32)
    sail_lum = sail.mean(axis=-1, keepdims=True) / 218.0
    # Let woven sailcloth texture subtly show through the painted red cross
    red_mask = (cross_arr[..., 0] > 155) & (cross_arr[..., 1] < 115) & (cross_arr[..., 2] < 95)
    cross_arr[red_mask] = np.clip(cross_arr[red_mask] * (0.90 + 0.14 * sail_lum[red_mask]), 0, 255)
    Image.fromarray(cross_arr.astype(np.uint8), "RGB").save(OUT_DIR / "ship_sail_cross.png")
    print(f"Exported {TEX_SZ}x{TEX_SZ} ship_oak.png, ship_sail_linen.png, ship_sail_cross.png")


def _lift_moontown_color(rgb: np.ndarray) -> tuple[float, float, float]:
    r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
    if r > 170 and g < 110 and b < 90:
        return (198.0, 92.0, 64.0)
    if r > 200 and g > 165 and b < 120:
        return (246.0, 208.0, 112.0)
    lr = min(255.0, r * 1.18 + 16.0)
    lg = min(255.0, g * 1.18 + 14.0)
    lb = min(255.0, b * 1.08 + 8.0)
    return (lr, lg, lb)


def export_mesh(filename: str, is_large: bool, is_hero: bool) -> None:
    mesh = m3d.build_ship_mesh(is_large=is_large, is_hero=is_hero)
    all_v = np.concatenate([t.v for t in mesh.tris], axis=0)
    vmin = all_v.min(axis=0)
    vmax = all_v.max(axis=0)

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
        cr = srgb_to_linear(lr / 255.0)
        cg = srgb_to_linear(lg / 255.0)
        cb = srgb_to_linear(lb / 255.0)

        e1 = tri.v[1] - tri.v[0]
        e2 = tri.v[2] - tri.v[0]
        fn = np.cross(e1, e2)
        anx, any_, anz = abs(float(fn[0])), abs(float(fn[1])), abs(float(fn[2]))

        for vi in range(3):
            x, y, z = float(tri.v[vi, 0]), float(tri.v[vi, 1]), float(tri.v[vi, 2])
            tx, ty, tz = x * scale, z * scale, -y * scale
            b["pos"].extend([round(tx, 4), round(ty, 4), round(tz, 4)])
            b["col"].extend([round(cr, 4), round(cg, 4), round(cb, 4)])
            if tri.sail_uv is not None:
                u, v = float(tri.sail_uv[vi, 0]), 1.0 - float(tri.sail_uv[vi, 1])
                b["uv"].extend([round(u, 4), round(v, 4)])
            elif mat == "wood":
                if anz > anx and anz > any_:
                    u, v = tx * 0.65, tz * 1.15
                elif anx > any_:
                    u, v = tz * 0.85, ty * 1.15
                else:
                    u, v = tx * 0.65, ty * 1.15
                b["uv"].extend([round(u, 4), round(v, 4)])
            else:
                b["uv"].extend([round((tx + tz) * 0.45, 4), round(ty * 0.75, 4)])

    out = {"scale": round(scale, 5), "buckets": buckets}
    out_path = OUT_DIR / filename
    out_path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    export_textures()
    export_mesh("ship_caravel.json", is_large=False, is_hero=True)
    export_mesh("ship_carrack.json", is_large=True, is_hero=False)
