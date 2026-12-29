"""Apply the Stage 9 MOONTOWN storybook finish to the remaining art.

Requires Pillow and numpy. Run from any directory; source images are backed up
under tools/backup_stage9_<timestamp> before the first image is replaced.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "web/assets/art"
TOOLS = ROOT / "tools"
PARCHMENT = (239, 227, 202)  # #EFE3CA
INK = np.array((59, 46, 37), dtype=np.float32)  # #3B2E25

GROUPS = (
    ("discoveries", "discoveries", 85),
    ("gaiden_discoveries", "gaiden/discoveries", 90),
    ("events", "events", 32),
    ("gaiden_events", "gaiden/events", 12),
    ("ending", "ending", 19),
    ("graph", "graph", 11),
    ("backgrounds", "backgrounds", 2),
    ("gaiden_backgrounds", "gaiden/backgrounds", 3),
)


def targets() -> dict[str, list[Path]]:
    """Resolve only the requested images, checking counts before any writes."""
    result = {}
    for name, folder, count in GROUPS:
        directory = ART / folder
        if name == "discoveries":
            files = [directory / f"disc_{number:03d}.png" for number in range(85)]
            missing = [path.name for path in files if not path.is_file()]
            if missing:
                raise RuntimeError(f"Missing {folder} images: {', '.join(missing)}")
        else:
            files = sorted(directory.glob("*.png"))
        if len(files) != count:
            raise RuntimeError(f"Expected {count} PNGs in {folder}, found {len(files)}")
        result[name] = files
    return result


def _sobel_magnitude(luma: np.ndarray) -> np.ndarray:
    """Normalized 3x3 Sobel magnitude with replicated border pixels."""
    p = np.pad(luma, 1, mode="edge")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2 * p[1:-1, :-2] + 2 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    ) / 4.0
    gy = (
        -p[:-2, :-2] - 2 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]
    ) / 4.0
    return np.hypot(gx, gy) / np.sqrt(2.0)


def polish(image: Image.Image, relative_name: str) -> Image.Image:
    """Return a same-size, same-mode image with an untouched alpha plane."""
    if image.mode not in ("RGB", "RGBA"):
        raise ValueError(f"Unsupported mode {image.mode}: {relative_name}")

    source = np.asarray(image).copy()
    alpha = source[:, :, 3].copy() if image.mode == "RGBA" else None
    original = source[:, :, :3].astype(np.float32)
    blurred = np.asarray(image.convert("RGB").filter(
        ImageFilter.GaussianBlur(radius=0.8)
    ), dtype=np.float32)

    # Matte gouache softening, then a gentle warmth limited to midtones/lights.
    color = original * 0.82 + blurred * 0.18
    luma = np.sum(color * np.array((0.2126, 0.7152, 0.0722)), axis=2) / 255.0
    warm_weight = np.clip((luma - 0.18) / 0.42, 0.0, 1.0)[..., None] * 0.10
    color = color * (1.0 - warm_weight) + np.asarray(PARCHMENT) * warm_weight
    gray = np.sum(color * np.array((0.2126, 0.7152, 0.0722)), axis=2, keepdims=True)
    color = gray * 0.20 + color * 0.80

    # Draw only fine, meaningful contours; never ink translucent pixels.
    edge_luma = np.sum(color * np.array((0.2126, 0.7152, 0.0722)), axis=2) / 255.0
    edges = _sobel_magnitude(edge_luma)
    ink_opacity = np.clip((edges - 0.16) * 1.8, 0.0, 0.36)
    if alpha is not None:
        ink_opacity *= alpha > 128
    color = color * (1.0 - ink_opacity[..., None]) + INK * ink_opacity[..., None]

    # Stable, low-amplitude monochrome paper texture per source file.
    seed = int.from_bytes(hashlib.sha256(relative_name.encode("utf-8")).digest()[:8], "big")
    rng = np.random.default_rng(seed)
    grain = np.clip(rng.normal(0.0, 2.2, color.shape[:2]), -6.6, 6.6)
    color = np.clip(np.rint(color + grain[..., None]), 0, 255).astype(np.uint8)
    if alpha is not None:
        output = np.dstack((color, alpha))
    else:
        output = color
    return Image.fromarray(output, mode=image.mode)


def _sample(files: list[Path], count: int) -> list[Path]:
    indices = np.linspace(0, len(files) - 1, count, dtype=int)
    return [files[int(index)] for index in indices]


def _contact_sheet(files: list[Path], columns: int, rows: int,
                   thumb_size: tuple[int, int], destination: Path) -> None:
    tw, th = thumb_size
    sheet = Image.new("RGB", (columns * tw, rows * th), PARCHMENT)
    for index, path in enumerate(files):
        with Image.open(path) as image:
            thumb = image.copy()
        thumb.thumbnail(thumb_size, Image.Resampling.LANCZOS)
        x = (index % columns) * tw + (tw - thumb.width) // 2
        y = (index // columns) * th + (th - thumb.height) // 2
        if thumb.mode == "RGBA":
            sheet.paste(thumb, (x, y), thumb.getchannel("A"))
        else:
            sheet.paste(thumb.convert("RGB"), (x, y))
    sheet.save(destination)
    if not destination.is_file():
        raise RuntimeError(f"Preview was not written: {destination}")


def main() -> None:
    groups = targets()
    all_files = [path for files in groups.values() for path in files]
    # Preflight every file so unsupported modes cannot cause a partial run.
    metadata = {}
    for path in all_files:
        with Image.open(path) as image:
            if image.mode not in ("RGB", "RGBA"):
                raise ValueError(f"Unsupported mode {image.mode}: {path}")
            metadata[path] = (image.size, image.mode)

    backup = TOOLS / f"backup_stage9_{datetime.now():%Y%m%d_%H%M%S}"
    if backup.exists():
        raise FileExistsError(backup)
    for path in all_files:
        copy = backup / path.relative_to(ART)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, copy)

    failures = []
    for index, path in enumerate(all_files, 1):
        temporary = None
        try:
            with Image.open(path) as image:
                original_alpha = image.getchannel("A").tobytes() if image.mode == "RGBA" else None
                result = polish(image, path.relative_to(ART).as_posix())
            if (result.size, result.mode) != metadata[path]:
                raise RuntimeError("Dimensions or color mode changed")
            if original_alpha is not None and result.getchannel("A").tobytes() != original_alpha:
                raise RuntimeError("Alpha channel changed")
            with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".png", delete=False) as handle:
                temporary = Path(handle.name)
            result.save(temporary, format="PNG")
            os.replace(temporary, path)
            temporary = None
        except Exception as exc:
            failures.append(f"{path.relative_to(ART)}: {exc}")
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        if index % 100 == 0:
            print(f"Processed {index}/{len(all_files)}; failures: {len(failures)}")

    if not failures:
        _contact_sheet(_sample(groups["discoveries"], 24), 6, 4, (128, 128),
                       TOOLS / "out_stage9_discoveries_preview.png")
        scenes = (
            _sample(groups["events"], 6)
            + _sample(groups["gaiden_events"], 3)
            + _sample(groups["ending"], 4)
            + _sample(groups["graph"], 3)
        )
        _contact_sheet(scenes, 4, 4, (200, 150),
                       TOOLS / "out_stage9_scenes_preview.png")

    print(f"Success: {len(all_files) - len(failures)}; failed: {len(failures)}; total: {len(all_files)}")
    print(f"Backup: {backup}")
    if failures:
        failure_log = TOOLS / "out_stage9_failures.txt"
        failure_log.write_text("\n".join(failures) + "\n", encoding="utf-8")
        raise RuntimeError(f"See {failure_log} for failures")
    print("Previews: tools/out_stage9_discoveries_preview.png, tools/out_stage9_scenes_preview.png")


if __name__ == "__main__":
    main()
