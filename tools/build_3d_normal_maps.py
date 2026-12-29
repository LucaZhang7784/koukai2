"""Generate crisp tangent-space normal maps from our real hand-painted MOONTOWN albedo textures
so Blender & Three.js render genuine 3D sunlight relief on every roof tile, stone, plank & seam."""
from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np
from PIL import Image

TEX_DIR = Path(__file__).resolve().parents[1] / "web" / "assets" / "art" / "3d"

TARGETS = [
    ("mt_terracotta_real.png", "mt_terracotta_nrm.png", 3.6),
    ("mt_limestone_real.png", "mt_limestone_nrm.png", 2.8),
    ("mt_drystone_real.png", "mt_drystone_nrm.png", 4.2),
    ("mt_cobble_real.png", "mt_cobble_nrm.png", 3.4),
    ("mt_meadow_real.png", "mt_meadow_nrm.png", 1.8),
    ("mt_olive_real.png", "mt_olive_nrm.png", 2.2),
    ("ship_oak.png", "ship_oak_nrm.png", 3.2),
    ("ship_sail_linen.png", "ship_sail_nrm.png", 1.8),
]


def albedo_to_normal(src: Path, dst: Path, strength: float) -> None:
    gray = np.array(Image.open(src).convert("L"), dtype=np.float32) / 255.0
    # Gentle denoise so paper grain doesn't turn into noisy sparkles
    gray = cv2.GaussianBlur(gray, (3, 3), 0.7)
    dx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3) * strength
    dy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3) * strength
    dz = np.ones_like(gray, dtype=np.float32)
    norm = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    nx = (-dx / norm) * 0.5 + 0.5
    ny = (dy / norm) * 0.5 + 0.5
    nz = (dz / norm) * 0.5 + 0.5
    rgb = np.stack([nx, ny, nz], axis=-1)
    Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB").save(dst)
    print(f"Saved {dst.name} ({rgb.shape[1]}x{rgb.shape[0]}, strength={strength})")


if __name__ == "__main__":
    for s, d, k in TARGETS:
        sp = TEX_DIR / s
        if sp.exists():
            albedo_to_normal(sp, TEX_DIR / d, k)
