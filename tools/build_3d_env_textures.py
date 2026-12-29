"""Generate crisp 1024x1024 seamless MOONTOWN-styled environment textures for Three.js Sea Diorama:
  - web/assets/art/3d/sea_3d_tex.png  : Fine low-poly faceted Morandi slate-teal ocean (NO giant waves/crests!)
  - web/assets/art/3d/land_3d_tex.png : Organic non-repetitive matte gouache olive-meadow & limestone grain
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


def _periodic_voronoi_id(n_pts: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Compute seamless tiled Voronoi cell ID and edge distance on SZxSZ using fast scipy/numpy chunking."""
    rng = np.random.default_rng(seed)
    pts = rng.random((n_pts, 2), dtype=np.float32) * SZ
    # Build cell color shift lookup
    cell_vals = rng.normal(0.0, 1.0, (n_pts,)).astype(np.float32)

    # Render Voronoi by stamping distance-transform? Even faster & exact: 8x8 tile grid KDTree if scipy exists,
    # otherwise chunked numpy over 3x3 wrapped points.
    try:
        from scipy.spatial import cKDTree  # type: ignore

        wrapped = []
        ids = []
        for ox in (-SZ, 0, SZ):
            for oy in (-SZ, 0, SZ):
                wrapped.append(pts + np.array([ox, oy], dtype=np.float32))
                ids.append(np.arange(n_pts, dtype=np.int32))
        all_pts = np.vstack(wrapped)
        all_ids = np.concatenate(ids)
        tree = cKDTree(all_pts)

        yy, xx = np.mgrid[0:SZ, 0:SZ].astype(np.float32)
        coords = np.stack([xx, yy], axis=-1).reshape(-1, 2)
        dists, idxs = tree.query(coords, k=2, workers=-1)
        cid = all_ids[idxs[:, 0]].reshape(SZ, SZ)
        edge = (dists[:, 1] - dists[:, 0]).reshape(SZ, SZ)
        return cell_vals[cid], edge
    except Exception:
        # Clean fast fallback using OpenCV Subdiv2D / nearest-center on 512 upsampled to 1024
        small = 512
        pts_s = pts * (small / SZ)
        best_d = np.full((small, small), 1e12, dtype=np.float32)
        second_d = np.full((small, small), 1e12, dtype=np.float32)
        best_id = np.zeros((small, small), dtype=np.int32)
        yy, xx = np.mgrid[0:small, 0:small].astype(np.float32)
        for i in range(n_pts):
            dx = np.abs(xx - pts_s[i, 0])
            dx = np.minimum(dx, small - dx)
            dy = np.abs(yy - pts_s[i, 1])
            dy = np.minimum(dy, small - dy)
            d = dx * dx + dy * dy
            m1 = d < best_d
            second_d = np.where(m1, best_d, np.minimum(second_d, d))
            best_d = np.where(m1, d, best_d)
            best_id = np.where(m1, i, best_id)
        vals = cv2.resize(cell_vals[best_id], (SZ, SZ), interpolation=cv2.INTER_NEAREST)
        edge = cv2.resize(np.sqrt(second_d) - np.sqrt(best_d), (SZ, SZ), interpolation=cv2.INTER_LINEAR)
        return vals, edge


def _load_paper_norm() -> np.ndarray:
    if not PAPER_PATH.exists():
        return np.ones((SZ, SZ, 1), dtype=np.float32)
    p = np.array(Image.open(PAPER_PATH).convert("L"), dtype=np.float32)
    p = cv2.resize(p, (SZ, SZ), interpolation=cv2.INTER_CUBIC)
    return np.clip(p / max(1.0, float(p.mean())), 0.93, 1.07)[..., None]


def build_sea_3d_tex() -> None:
    """1024x1024 fine low-poly faceted Morandi slate-teal sea texture."""
    # Two-layer Voronoi: fine crisp micro-facets (~480 cells) + medium subtle facets (~110 cells)
    v_fine, e_fine = _periodic_voronoi_id(460, seed=101)
    v_med, _e_med = _periodic_voronoi_id(110, seed=202)

    # Exact MOONTOWN Morandi slate-teal base matching battle/sea_tex.png (~[106, 134, 136])
    base = np.array([104.0, 135.0, 140.0], dtype=np.float32)[None, None, :]
    img = base + v_fine[..., None] * np.array([5.5, 6.2, 6.8], dtype=np.float32)
    img += v_med[..., None] * np.array([4.0, 4.8, 5.2], dtype=np.float32)

    # Soft subtle facet edge bevels (crisp polygon reading without harsh white crests!)
    bevel = np.clip(e_fine / 2.6, 0.0, 1.0)[..., None]
    img *= (0.955 + 0.045 * bevel)

    # Very subtle delicate horizontal water ripple shading (NO white wave crests!)
    yy, xx = np.mgrid[0:SZ, 0:SZ].astype(np.float32)
    ux = xx * (2.0 * math.pi / SZ)
    uy = yy * (2.0 * math.pi / SZ)
    swell = (
        np.sin(uy * 6.0 + np.sin(ux * 3.0) * 1.1) * 3.2
        + np.cos(uy * 11.0 - np.cos(ux * 4.0) * 0.9) * 1.9
        + np.sin(uy * 17.0 + ux * 2.0) * 1.2
    )
    img += swell[..., None] * np.array([0.85, 1.0, 1.05], dtype=np.float32)

    # Gentle paper grain tooth
    img *= _load_paper_norm()
    out = np.clip(img, 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGB").save(OUT_DIR / "sea_3d_tex.png")
    print(f"Saved {OUT_DIR / 'sea_3d_tex.png'} ({SZ}x{SZ})")


def build_land_3d_tex() -> None:
    """1024x1024 fine organic matte gouache olive-meadow & limestone texture (ZERO obvious repeating stamps!)."""
    rng = np.random.default_rng(303)
    # Fine subtle Voronoi gouache brush facets (NO giant rocks or big blotches!)
    v_fine, e_fine = _periodic_voronoi_id(620, seed=303)
    v_micro, _ = _periodic_voronoi_id(1500, seed=404)

    # Match approved land_tex.png sunlit Morandi olive-meadow mean RGB (~[162, 148, 96])
    base = np.array([156.0, 146.0, 96.0], dtype=np.float32)[None, None, :]
    n_macro = _tile_blur(rng.normal(0.0, 1.0, (SZ, SZ)).astype(np.float32), 141, 34.0)
    n_mid = _tile_blur(rng.normal(0.0, 1.0, (SZ, SZ)).astype(np.float32), 41, 9.5)
    n_fine = _tile_blur(rng.normal(0.0, 1.0, (SZ, SZ)).astype(np.float32), 7, 1.6)

    # Blend subtle warm ochre earth & cooler sage-olive patches organically
    img = base + n_macro[..., None] * np.array([18.0, 12.0, 8.0], dtype=np.float32)
    img += n_mid[..., None] * np.array([9.0, 8.5, 5.0], dtype=np.float32)
    img += v_fine[..., None] * np.array([4.8, 4.4, 3.2], dtype=np.float32)
    img += v_micro[..., None] * np.array([2.6, 2.5, 1.8], dtype=np.float32)
    img += n_fine[..., None] * 4.5

    # Soft micro-facet edge shading
    bevel = np.clip(e_fine / 2.2, 0.0, 1.0)[..., None]
    img *= (0.96 + 0.04 * bevel)

    # Scattered delicate small hand-inked grass wisps & tiny limestone flecks (low-contrast so non-repetitive!)
    canvas = np.clip(img, 0, 255).astype(np.uint8)
    for _ in range(190):
        gx = int(rng.integers(0, SZ))
        gy = int(rng.integers(0, SZ))
        col = (int(rng.integers(98, 122)), int(rng.integers(100, 122)), int(rng.integers(62, 82)))
        h = int(rng.integers(8, 16))
        for b in range(int(rng.integers(2, 4))):
            dx = int((b - 1) * rng.integers(3, 7))
            pts = np.array([[gx, gy], [gx + dx // 2, gy - h // 2], [gx + dx, gy - h]], dtype=np.int32)
            cv2.polylines(canvas, [pts], False, col, 1, lineType=cv2.LINE_AA)

    for _ in range(65):
        px = int(rng.integers(0, SZ))
        py = int(rng.integers(0, SZ))
        r = int(rng.integers(2, 5))
        col = (int(rng.integers(184, 208)), int(rng.integers(174, 194)), int(rng.integers(142, 162)))
        cv2.ellipse(canvas, (px, py), (r + 1, max(1, r - 1)), float(rng.integers(0, 180)), 0, 360, col, -1, lineType=cv2.LINE_AA)

    out = np.clip(canvas.astype(np.float32) * _load_paper_norm(), 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGB").save(OUT_DIR / "land_3d_tex.png")
    print(f"Saved {OUT_DIR / 'land_3d_tex.png'} ({SZ}x{SZ})")


if __name__ == "__main__":
    build_sea_3d_tex()
    build_land_3d_tex()
