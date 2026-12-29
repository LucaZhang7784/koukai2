"""Generate crisp 1024x1024 seamless MOONTOWN architectural textures for 3D port landmarks:
  - web/assets/art/3d/port_stone_tex.png : Warm sunlit limestone ashlar masonry + paper tooth
  - web/assets/art/3d/port_roof_tex.png  : Muted terracotta barrel-tile roof courses + paper tooth
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "web" / "assets" / "art" / "3d"
OUT_DIR.mkdir(parents=True, exist_ok=True)
PAPER_PATH = ROOT / "web" / "assets" / "art" / "ui" / "title_paper_tex.png"
SZ = 1024


def _tile_blur(arr: np.ndarray, k: int, sigma: float) -> np.ndarray:
    pad = SZ // 2
    tiled = np.pad(arr, ((pad, pad), (pad, pad)) if arr.ndim == 2 else ((pad, pad), (pad, pad), (0, 0)), mode="wrap")
    out = cv2.GaussianBlur(tiled, (k, k), sigma)
    return out[pad : pad + SZ, pad : pad + SZ]


def _paper_norm() -> np.ndarray:
    if not PAPER_PATH.exists():
        return np.ones((SZ, SZ, 1), dtype=np.float32)
    p = np.array(Image.open(PAPER_PATH).convert("L"), dtype=np.float32)
    p = cv2.resize(p, (SZ, SZ), interpolation=cv2.INTER_CUBIC)
    return np.clip(p / max(1.0, float(p.mean())), 0.92, 1.08)[..., None]


def build_stone_tex() -> None:
    """1024x1024 warm limestone ashlar block texture matching port_000.png."""
    rng = np.random.default_rng(701)
    yy, xx = np.mgrid[0:SZ, 0:SZ].astype(np.float32)

    rows = 12
    cols = 6
    rh = SZ / rows
    cw = SZ / cols

    row_i = np.floor(yy / rh).astype(np.int32) % rows
    offset = (row_i % 2) * (cw * 0.5)
    col_i = np.floor((xx + offset) / cw).astype(np.int32) % cols

    # Subtle per-block tone variation (warm ivory / cream / limestone)
    block_tones = rng.normal(0.0, 1.0, (rows, cols)).astype(np.float32)
    tone = block_tones[row_i, col_i]

    base = np.array([218.0, 206.0, 182.0], dtype=np.float32)[None, None, :]
    img = base + tone[..., None] * np.array([10.0, 9.5, 8.0], dtype=np.float32)

    # Organic weathered gouache patches
    macro = _tile_blur(rng.normal(0.0, 1.0, (SZ, SZ)).astype(np.float32), 111, 24.0)
    fine = _tile_blur(rng.normal(0.0, 1.0, (SZ, SZ)).astype(np.float32), 9, 2.0)
    img += macro[..., None] * 6.5 + fine[..., None] * 4.5

    # Soft mortar joints + subtle upper bevel highlight
    ly = yy % rh
    lx = (xx + offset) % cw
    mortar = (ly < 3.0) | (ly > rh - 3.0) | (lx < 3.0) | (lx > cw - 3.0)
    bevel = (ly >= 3.0) & (ly < 8.0)
    img[mortar] *= 0.80
    img[bevel] = np.clip(img[bevel] * 1.045, 0, 255)

    img *= _paper_norm()
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(OUT_DIR / "port_stone_tex.png")
    print(f"Saved {OUT_DIR / 'port_stone_tex.png'} ({SZ}x{SZ})")


def build_roof_tex() -> None:
    """1024x1024 muted terracotta barrel-tile roof texture matching MOONTOWN palette."""
    rng = np.random.default_rng(802)
    yy, xx = np.mgrid[0:SZ, 0:SZ].astype(np.float32)

    rows = 16
    cols = 20
    rh = SZ / rows
    cw = SZ / cols

    row_i = np.floor(yy / rh).astype(np.int32) % rows
    offset = (row_i % 2) * (cw * 0.5)
    col_i = np.floor((xx + offset) / cw).astype(np.int32) % cols
    tile_var = rng.normal(0.0, 1.0, (rows, cols)).astype(np.float32)[row_i, col_i]

    # Rounded barrel-tile shading across X
    lx = ((xx + offset) % cw) / cw
    ly = (yy % rh) / rh
    barrel = np.sin(lx * math.pi)

    base = np.array([186.0, 108.0, 76.0], dtype=np.float32)[None, None, :]
    img = base + tile_var[..., None] * np.array([14.0, 9.0, 7.0], dtype=np.float32)
    img *= (0.84 + 0.24 * barrel[..., None])
    # Horizontal course overlap shadow at bottom of each tile
    course_shade = np.where(ly < 0.14, 0.78, 0.96 + 0.08 * (1.0 - ly))
    img *= course_shade[..., None]
    # Vertical groove shadow between adjacent barrel tiles
    groove = np.where((lx < 0.07) | (lx > 0.93), 0.76, 1.0)
    img *= groove[..., None]

    # Subtle matte gouache grain + paper tooth
    img += _tile_blur(rng.normal(0.0, 1.0, (SZ, SZ)).astype(np.float32), 11, 2.5)[..., None] * 4.5
    img *= _paper_norm()
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(OUT_DIR / "port_roof_tex.png")
    print(f"Saved {OUT_DIR / 'port_roof_tex.png'} ({SZ}x{SZ})")


if __name__ == "__main__":
    build_stone_tex()
    build_roof_tex()
