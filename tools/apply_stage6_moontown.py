"""Build the Stage 6 interiors and polish port landmarks from pristine sources."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"
ROOT = Path(REPO_ROOT)
ART = ROOT / "web" / "assets" / "art"
TOOLS = ROOT / "tools"
PAPER = (239, 227, 202)
INK = np.array((59, 46, 37), dtype=np.float32)
INTERIOR_SIZE = (816, 672)
LANDMARK_SIZE = (256, 256)


def save_interiors() -> list[Path]:
    output_dir = ART / "interiors"
    output_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for first in (0, 4, 8, 12):
        source = TOOLS / f"out_stage6_interiors_{first}_{first + 3}_raw.png"
        with Image.open(source) as sheet:
            if sheet.size != (1448, 1086) or sheet.mode != "RGB":
                raise ValueError(f"Unexpected source sheet: {source}: {sheet.size} {sheet.mode}")
            for offset in range(4):
                x = (offset % 2) * 724
                y = (offset // 2) * 543
                tile = sheet.crop((x + 4, y + 4, x + 724 - 4, y + 543 - 4))
                width, height = tile.size
                crop_width = height * INTERIOR_SIZE[0] / INTERIOR_SIZE[1]
                left = (width - crop_width) / 2
                tile = tile.crop((left, 0, left + crop_width, height))
                tile = tile.resize(INTERIOR_SIZE, Image.Resampling.LANCZOS).convert("RGBA")
                path = output_dir / f"building_{first + offset:02d}.png"
                tile.save(path)
                saved.append(path)
    return saved


def sobel_magnitude(rgb: np.ndarray) -> np.ndarray:
    gray = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114)
    p = np.pad(gray, ((1, 1), (1, 1)), mode="edge")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2 * p[1:-1, :-2] + 2 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    )
    gy = (
        -p[:-2, :-2] - 2 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]
    )
    return np.hypot(gx, gy)


def outer_boundary(opaque: np.ndarray) -> np.ndarray:
    p = np.pad(opaque, ((1, 1), (1, 1)), constant_values=False)
    all_neighbors = np.ones_like(opaque, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            all_neighbors &= p[dy:dy + opaque.shape[0], dx:dx + opaque.shape[1]]
    return opaque & ~all_neighbors


def paper_grain() -> np.ndarray:
    path = ART / "ui" / "title_paper_tex.png"
    with Image.open(path) as source:
        texture = np.asarray(source.convert("L"), dtype=np.float32)
    if not texture.size:
        raise ValueError(f"Empty paper texture: {path}")
    reps = ((256 + texture.shape[0] - 1) // texture.shape[0],
            (256 + texture.shape[1] - 1) // texture.shape[1])
    tiled = np.tile(texture, reps)[:256, :256]
    return 1.0 + ((tiled / 255.0) - 0.5) * 0.04


def polish_landmark(original: Image.Image, grain: np.ndarray) -> Image.Image:
    if original.size != LANDMARK_SIZE:
        raise ValueError(f"Unexpected landmark size: {original.size}")
    rgba = np.asarray(original.convert("RGBA"), dtype=np.uint8).copy()
    alpha = rgba[..., 3].copy()
    opaque = alpha > 20
    rgb = rgba[..., :3].astype(np.float32)

    # Color work is alpha locked; edge detection uses the original image so
    # transparency RGB values cannot introduce false interior creases.
    luminosity = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = rgb * 0.90 + luminosity[..., None] * 0.10
    rgb = rgb * 0.95 + np.asarray(PAPER, dtype=np.float32) * 0.05
    magnitude = sobel_magnitude(rgb)
    crease = np.clip((magnitude - 38.0) / 85.0, 0.0, 1.0) * 0.52
    crease *= opaque
    rgb = rgb * (1.0 - crease[..., None]) + INK * crease[..., None]

    outline = outer_boundary(opaque).astype(np.float32) * 0.78
    rgb = rgb * (1.0 - outline[..., None]) + INK * outline[..., None]
    rgb = np.clip(rgb * grain[..., None], 0, 255)

    # Sharpen only RGB, then restore the original alpha exactly.
    sharpened = Image.fromarray(rgb.astype(np.uint8), "RGB").filter(
        ImageFilter.UnsharpMask(radius=0.6, percent=115, threshold=3)
    )
    final_rgb = np.asarray(sharpened, dtype=np.uint8).copy()
    final_rgb[~opaque] = rgba[..., :3][~opaque]
    result = np.dstack((final_rgb, alpha))
    result[alpha <= 4] = (0, 0, 0, 0)
    return Image.fromarray(result, "RGBA")


def save_landmarks() -> list[Path]:
    output_dir = ART / "port_landmarks"
    output_dir.mkdir(parents=True, exist_ok=True)
    grain = paper_grain()
    saved: list[Path] = []
    for index in range(130):
        name = f"port_{index:03d}.png"
        git_path = f"web/assets/art/port_landmarks/{name}"
        original_bytes = subprocess.check_output(
            ["git", "show", f"HEAD:{git_path}"], cwd=ROOT
        )
        with Image.open(BytesIO(original_bytes)) as original:
            polished = polish_landmark(original, grain)
        path = output_dir / name
        polished.save(path)
        saved.append(path)
    return saved


def preview(paths: list[Path], columns: int, rows: int, thumb: tuple[int, int],
            output: Path) -> None:
    margin, gap, label_h = 16, 12, 24
    cell_w, cell_h = thumb[0], thumb[1] + label_h
    canvas = Image.new(
        "RGB",
        (margin * 2 + columns * cell_w + (columns - 1) * gap,
         margin * 2 + rows * cell_h + (rows - 1) * gap),
        PAPER,
    )
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    for position, path in enumerate(paths):
        col, row = position % columns, position // columns
        x = margin + col * (cell_w + gap)
        y = margin + row * (cell_h + gap)
        with Image.open(path) as source:
            image = source.convert("RGBA")
            image.thumbnail(thumb, Image.Resampling.LANCZOS)
        backdrop = Image.new("RGBA", thumb, PAPER + (255,))
        backdrop.alpha_composite(image, ((thumb[0] - image.width) // 2,
                                         (thumb[1] - image.height) // 2))
        canvas.paste(backdrop.convert("RGB"), (x, y))
        draw.text((x, y + thumb[1] + 5), path.stem, fill=(59, 46, 37), font=font)
    canvas.save(output)


def main() -> None:
    interiors = save_interiors()
    landmarks = save_landmarks()
    interiors_preview = TOOLS / "out_stage6_interiors_preview.png"
    landmarks_preview = TOOLS / "out_stage6_landmarks_preview.png"
    preview(interiors, 4, 4, (204, 168), interiors_preview)
    preview(landmarks[0:120:5], 6, 4, (128, 128), landmarks_preview)
    print(f"Saved interiors: {len(interiors)}; dimensions: {INTERIOR_SIZE}; mode: RGBA")
    print(f"Saved landmarks: {len(landmarks)}; dimensions: {LANDMARK_SIZE}; mode: RGBA")
    for path in (interiors_preview, landmarks_preview):
        with Image.open(path) as image:
            print(f"Preview: {path}; dimensions: {image.size}")


if __name__ == "__main__":
    main()
