"""Deterministic, alpha-locked MOONTOWN reskin from the original Git tag.

Usage: python tools/reskin_moontown.py --group buildings_slice0 [--strength 1]
Requires Pillow and NumPy. OpenCV is optional.
"""

from __future__ import annotations

import argparse
import io
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:
    cv2 = None


ROOT = Path(__file__).resolve().parents[1]
TAG = "v1.0-pre-moontown"
ART = Path("web/assets/art")
PAPER = ART / "ui/title_paper_tex.png"
INK = np.array([59.0, 50.0, 44.0], dtype=np.float32)
NEUTRAL_NORMAL = np.array([128.0, 128.0, 255.0], dtype=np.float32)

GROUPS = {
    "buildings_slice0": [ART / "buildings/bld_style_0.png"],
    "buildings_rest": [ART / f"buildings/bld_style_{i}.png" for i in range(1, 7)],
    "ground_props": [ART / f"{name}.png" for name in
                     ("ground_atlas", "port_props", "door_arrows")],
    "chars": [ART / "sheets/chars.png"],
    "gaiden_chars": [ART / "gaiden/sheets/chars.png"],
}


def original(path: Path) -> Image.Image:
    """Read a clean image from the tag, independent of existing output."""
    rel = path.as_posix()
    result = subprocess.run(
        ["git", "show", f"{TAG}:{rel}"], cwd=ROOT,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if result.returncode:
        raise RuntimeError(f"Cannot read {TAG}:{rel}: "
                           f"{result.stderr.decode('utf-8', 'replace').strip()}")
    with Image.open(io.BytesIO(result.stdout)) as im:
        return im.convert("RGBA")


def shift(a: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """Shift with replicated edges, with no wraparound."""
    h, w = a.shape[:2]
    y = np.clip(np.arange(h) + dy, 0, h - 1)
    x = np.clip(np.arange(w) + dx, 0, w - 1)
    return a[y[:, None], x[None, :]]


def gradients(a: np.ndarray) -> np.ndarray:
    """Sobel magnitude, averaged across channels when needed."""
    a = a.astype(np.float32)
    gx = (shift(a, -1, 1) + 2 * shift(a, 0, 1) + shift(a, 1, 1)
          - shift(a, -1, -1) - 2 * shift(a, 0, -1) - shift(a, 1, -1)) / 8
    gy = (shift(a, 1, -1) + 2 * shift(a, 1, 0) + shift(a, 1, 1)
          - shift(a, -1, -1) - 2 * shift(a, -1, 0) - shift(a, -1, 1)) / 8
    if a.ndim == 3:
        return np.sqrt(np.sum(gx * gx + gy * gy, axis=2) / a.shape[2])
    return np.sqrt(gx * gx + gy * gy)


def smoothstep(a: np.ndarray, low: float, high: float) -> np.ndarray:
    t = np.clip((a - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def filled_edges(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Extend valid colors two pixels into transparency before filtering."""
    out = rgb.copy()
    known = alpha > 0
    for _ in range(2):
        pending = ~known
        if not pending.any():
            break
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1),
                       (-1, -1), (-1, 1), (1, -1), (1, 1)):
            neighbor = shift(known, dy, dx)
            take = pending & neighbor
            out[take] = shift(out, dy, dx)[take]
            known[take] = True
            pending[take] = False
    return out


def edge_preserving(rgb: np.ndarray) -> np.ndarray:
    if cv2 is not None:
        u8 = np.clip(rgb, 0, 255).astype(np.uint8)
        for _ in range(2):
            u8 = cv2.bilateralFilter(u8, 5, 24, 2.0)
        return u8.astype(np.float32)
    # Small bilateral filter in NumPy; identical semantics without OpenCV.
    src = rgb.astype(np.float32)
    for _ in range(2):
        accum = np.zeros_like(src)
        weights = np.zeros(src.shape[:2], dtype=np.float32)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                neighbor = shift(src, dy, dx)
                color_distance = np.sum((src - neighbor) ** 2, axis=2)
                weight = np.exp(-(dx * dx + dy * dy) / 8.0
                                - color_distance / (2 * 24.0 ** 2))
                accum += neighbor * weight[..., None]
                weights += weight
        src = accum / weights[..., None]
    return src


def palette(rgb: np.ndarray) -> np.ndarray:
    lum = np.sum(rgb * np.array([0.2126, 0.7152, 0.0722], np.float32), axis=2)
    rgb = lum[..., None] + (rgb - lum[..., None]) * 0.85
    highlight = smoothstep(lum, 125, 245)[..., None]
    shadow = (1 - smoothstep(lum, 24, 112))[..., None]
    rgb += highlight * np.array([4, 1, -8], np.float32)
    rgb += shadow * np.array([3, 1, -2], np.float32)
    # A broad smooth transition around each of seven value levels.
    band = np.floor(lum / 42.5)
    fraction = smoothstep(lum / 42.5 - band, 0.15, 0.85)
    soft_quantized = (band + fraction) * 42.5
    stepped = 0.55 * lum + 0.45 * soft_quantized
    rgb += (stepped - lum)[..., None]
    return np.clip(rgb, 0, 255)


def paper_grain(shape: tuple[int, int], paper: np.ndarray) -> np.ndarray:
    h, w = shape
    ph, pw = paper.shape
    tiled = paper[np.arange(h)[:, None] % ph, np.arange(w)[None, :] % pw]
    mean = float(paper.mean())
    return 1.0 + 0.06 * ((tiled - mean) / 128.0)


def ink_strength(rgb: np.ndarray, alpha: np.ndarray,
                 normal: np.ndarray | None, small_sprite: bool) -> np.ndarray:
    opaque = alpha > 128
    # Inner contour, approximately 1.5–2 pixels wide with a soft second ring.
    inner = opaque.copy()
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        inner &= shift(opaque, dy, dx)
    ring1 = opaque & ~inner
    ring2 = inner.copy()
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        ring2 &= shift(inner, dy, dx)
    ring2 = inner & ~ring2
    silhouette = np.where(ring1, 0.78, np.where(ring2, 0.42, 0.0))
    if small_sprite:
        silhouette = np.minimum(silhouette * 1.12, 0.86)

    lum = np.sum(rgb * np.array([0.2126, 0.7152, 0.0722], np.float32), axis=2)
    detail = 0.32 * smoothstep(gradients(lum), 9, 32)
    creases = np.zeros_like(detail)
    if normal is not None:
        n = normal[..., :3].astype(np.float32)
        creases = 0.58 * smoothstep(gradients(n), 10, 52)
    # Suppress false internal lines at transparency boundaries.
    detail[~inner] = 0
    creases[~inner] = 0
    return np.maximum.reduce((silhouette, detail, creases)).astype(np.float32)


def reskin_color(source: Image.Image, normal: Image.Image | None,
                 paper: np.ndarray, strength: float, small_sprite: bool) -> Image.Image:
    original_rgba = np.asarray(source, dtype=np.uint8).copy()
    alpha = original_rgba[..., 3]
    filled = filled_edges(original_rgba[..., :3].astype(np.float32), alpha)
    painted = edge_preserving(filled)
    painted = palette(painted)
    painted *= paper_grain(alpha.shape, paper)[..., None]
    nrm = np.asarray(normal, dtype=np.uint8) if normal is not None else None
    amount = ink_strength(painted, alpha, nrm, small_sprite)[..., None]
    painted = painted * (1 - amount) + INK * amount
    result = original_rgba.copy()
    visible = alpha > 0
    blended = original_rgba[..., :3].astype(np.float32) * (1 - strength) + painted * strength
    result[..., :3][visible] = np.clip(np.rint(blended[visible]), 0, 255).astype(np.uint8)
    return Image.fromarray(result, "RGBA")


def soften_normal(source: Image.Image, strength: float) -> Image.Image:
    rgba = np.asarray(source, dtype=np.uint8).copy()
    visible = rgba[..., 3] > 0
    factor = 0.55 * strength
    rgb = rgba[..., :3].astype(np.float32)
    rgb = rgb * (1 - factor) + NEUTRAL_NORMAL * factor
    rgba[..., :3][visible] = np.clip(np.rint(rgb[visible]), 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def save(image: Image.Image, relative: Path) -> None:
    target = ROOT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, format="PNG", optimize=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", required=True, choices=sorted(GROUPS))
    parser.add_argument("--strength", type=float, default=1.0)
    args = parser.parse_args()
    if not np.isfinite(args.strength) or not 0 <= args.strength <= 1:
        parser.error("--strength must be finite and between 0 and 1")

    started = time.perf_counter()
    with Image.open(ROOT / PAPER) as paper_image:
        paper = np.asarray(paper_image.convert("L"), dtype=np.float32)
    if paper.size == 0:
        raise RuntimeError(f"Empty paper texture: {PAPER}")
    count = 0
    normals = 0
    pixels = 0
    for path in GROUPS[args.group]:
        color = original(path)
        normal_path = path.with_name(path.stem + "_nrm.png")
        exists = subprocess.run(
            ["git", "cat-file", "-e", f"{TAG}:{normal_path.as_posix()}"],
            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=False,
        ).returncode == 0
        normal = original(normal_path) if exists else None
        if normal is not None and normal.size != color.size:
            raise ValueError(f"Normal size mismatch: {normal_path}")
        small_sprite = args.group in ("chars", "gaiden_chars")
        save(reskin_color(color, normal, paper, args.strength, small_sprite), path)
        count += 1
        pixels += color.width * color.height
        if normal is not None:
            save(soften_normal(normal, args.strength), normal_path)
            normals += 1
        print(f"{path.as_posix()} ({color.width}x{color.height})")
    elapsed = time.perf_counter() - started
    print(f"Done: {count} colors, {normals} normals, {pixels:,} pixels, {elapsed:.2f}s; "
          f"strength={args.strength:g}, cv2={'yes' if cv2 is not None else 'no'}")


if __name__ == "__main__":
    main()
