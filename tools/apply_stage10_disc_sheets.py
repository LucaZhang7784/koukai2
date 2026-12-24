"""Slice redrawn Stage 10 discovery sheets and make an output contact sheet."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
MANIFEST = TOOLS / "stage10_disc_manifest.json"
GRID_SIZE = 3
SLOTS = GRID_SIZE * GRID_SIZE
OUTPUT_SIZE = 256
PREVIEW_SIZE = 128
FILL = (0xEF, 0xE3, 0xCA)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=("disc", "gdisc"), required=True)
    parser.add_argument("--sheets", help="Comma-separated sheet numbers, e.g. 1,2,3")
    return parser.parse_args()


def requested_numbers(value: str | None) -> tuple[int, ...] | None:
    if value is None:
        return None
    try:
        numbers = tuple(int(part.strip()) for part in value.split(","))
    except ValueError as exc:
        raise ValueError("--sheets must contain comma-separated integers") from exc
    if not numbers or any(number < 1 or number > 10 for number in numbers):
        raise ValueError("--sheets must contain numbers from 1 through 10")
    return tuple(dict.fromkeys(numbers))


def slice_cell(source: Image.Image, slot: int) -> Image.Image:
    cell_width, cell_height = source.width // GRID_SIZE, source.height // GRID_SIZE
    left = (slot % GRID_SIZE) * cell_width
    top = (slot // GRID_SIZE) * cell_height
    square_size = min(cell_width, cell_height)
    left += (cell_width - square_size) // 2
    top += (cell_height - square_size) // 2
    margin = max(1, round(square_size * 0.01))
    if square_size <= 2 * margin:
        raise ValueError("Sheet cells are too small to trim")
    box = (left + margin, top + margin,
           left + square_size - margin, top + square_size - margin)
    return source.crop(box).convert("RGB").resize(
        (OUTPUT_SIZE, OUTPUT_SIZE), Image.Resampling.LANCZOS
    )


def make_preview(images: tuple[Image.Image, ...], group: str) -> None:
    if not images:
        return
    rows = (len(images) + SLOTS - 1) // SLOTS
    preview = Image.new("RGB", (SLOTS * PREVIEW_SIZE, rows * PREVIEW_SIZE), FILL)
    for index, image in enumerate(images):
        preview.paste(image.resize((PREVIEW_SIZE, PREVIEW_SIZE),
                                   Image.Resampling.LANCZOS),
                      ((index % SLOTS) * PREVIEW_SIZE,
                       (index // SLOTS) * PREVIEW_SIZE))
    preview.save(TOOLS / f"out_stage10_{group}_preview.png")


def apply(group: str, sheets: tuple[int, ...] | None) -> None:
    manifest: dict[str, list[str | None]] = json.loads(
        MANIFEST.read_text(encoding="utf-8")
    )
    numbers = sheets if sheets is not None else tuple(
        number for number in range(1, 11)
        if (TOOLS / f"out_stage10_{group}_{number:02d}_raw.png").is_file()
    )
    if not numbers:
        raise FileNotFoundError(f"No raw {group} sheets found")

    destination = ROOT / "web" / "assets" / "art"
    destination = destination / ("discoveries" if group == "disc"
                                 else "gaiden/discoveries")
    outputs: list[Image.Image] = []
    for number in numbers:
        raw = TOOLS / f"out_stage10_{group}_{number:02d}_raw.png"
        reference_name = f"ref_stage10_{group}_{number:02d}.png"
        names = manifest[reference_name]
        if len(names) != SLOTS:
            raise ValueError(f"Manifest sheet must have nine slots: {reference_name}")
        with Image.open(raw) as source:
            if source.width < GRID_SIZE or source.height < GRID_SIZE:
                raise ValueError(f"Raw sheet is too small: {raw}")
            for slot, name in enumerate(names):
                if name is None:
                    continue
                if Path(name).name != name or not name.lower().endswith(".png"):
                    raise ValueError(f"Invalid target filename: {name!r}")
                image = slice_cell(source, slot)
                image.save(destination / name)
                outputs.append(image)
    make_preview(tuple(outputs), group)


if __name__ == "__main__":
    arguments = parse_args()
    apply(arguments.group, requested_numbers(arguments.sheets))
