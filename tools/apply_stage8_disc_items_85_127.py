"""Slice Stage 8 discovery items 85–127 and make a labeled contact sheet."""

from __future__ import annotations

from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
ART = ROOT / "web" / "assets" / "art" / "discoveries"
INSET = 4
SIZE = 256
THUMB = 104
TILE = 128
BACKGROUND = "#EFE3CA"
LABEL_COLOR = "#332B21"

# Sheet order is also the required preview order.
SHEETS = (
    ("out_stage8_items_01_raw.png", 4, 2, 85),
    ("out_stage8_items_02_raw.png", 4, 2, 93),
    ("out_stage8_items_03_raw.png", 4, 2, 101),
    ("out_stage8_items_04_raw.png", 4, 2, 109),
    ("out_stage8_items_05_raw.png", 4, 2, 117),
    ("out_stage8_items_06_raw.png", 3, 1, 125),
)
EXPECTED_SIZES = {
    **{f"out_stage8_items_{n:02d}_raw.png": (1774, 887) for n in range(1, 6)},
    "out_stage8_items_06_raw.png": (2172, 724),
}


def border_median(image: Image.Image) -> tuple[int, int, int]:
    """Use the inset cell's outer pixels as its parchment fill color."""
    width, height = image.size
    pixels = image.load()
    border = (
        [pixels[x, 0] for x in range(width)]
        + [pixels[x, height - 1] for x in range(width)]
        + [pixels[0, y] for y in range(1, height - 1)]
        + [pixels[width - 1, y] for y in range(1, height - 1)]
    )
    return tuple(round(median(pixel[channel] for pixel in border)) for channel in range(3))


def slice_cell(sheet: Image.Image, col: int, row: int, cols: int, rows: int) -> Image.Image:
    """Inset a grid cell, then fit its full contents within a square canvas."""
    left = round(col * sheet.width / cols) + INSET
    top = round(row * sheet.height / rows) + INSET
    right = round((col + 1) * sheet.width / cols) - INSET
    bottom = round((row + 1) * sheet.height / rows) - INSET
    if right <= left or bottom <= top:
        raise ValueError(f"Empty cell at column {col}, row {row}")
    crop = sheet.crop((left, top, right, bottom))
    fill = border_median(crop)
    scale = min(SIZE / crop.width, SIZE / crop.height)
    width = min(SIZE, max(1, round(crop.width * scale)))
    height = min(SIZE, max(1, round(crop.height * scale)))
    fitted = crop.resize((width, height), Image.Resampling.LANCZOS)
    output = Image.new("RGB", (SIZE, SIZE), fill)
    output.paste(fitted, ((SIZE - width) // 2, (SIZE - height) // 2))
    return output


def label_font(draw: ImageDraw.ImageDraw, filename: str) -> ImageFont.ImageFont:
    """Select a small font that keeps the entire filename within its tile."""
    for size in range(12, 5, -1):
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", size)
        except OSError:
            break
        if draw.textbbox((0, 0), filename, font=font)[2] <= TILE - 4:
            return font
    return ImageFont.load_default()


def main() -> None:
    missing = [str(TOOLS / name) for name, *_ in SHEETS if not (TOOLS / name).is_file()]
    if missing:
        raise FileNotFoundError("Missing Stage 8 source sheets: " + ", ".join(missing))

    preview = Image.new("RGB", (TILE * 8, TILE * 6), BACKGROUND)
    draw = ImageDraw.Draw(preview)
    count = 0

    ART.mkdir(parents=True, exist_ok=True)
    for source, cols, rows, first in SHEETS:
        with Image.open(TOOLS / source) as loaded:
            if loaded.size != EXPECTED_SIZES[source]:
                raise ValueError(f"{source}: expected {EXPECTED_SIZES[source]}, got {loaded.size}")
            sheet = loaded.convert("RGB")

        for row in range(rows):
            for col in range(cols):
                number = first + row * cols + col
                filename = f"disc_{number:03d}.png"
                item = slice_cell(sheet, col, row, cols, rows)
                item.save(ART / filename)

                tile_x = (count % 8) * TILE
                tile_y = (count // 8) * TILE
                thumb = item.resize((THUMB, THUMB), Image.Resampling.LANCZOS)
                preview.paste(thumb, (tile_x + (TILE - THUMB) // 2, tile_y + 2))
                font = label_font(draw, filename)
                bounds = draw.textbbox((0, 0), filename, font=font)
                label_width = bounds[2] - bounds[0]
                draw.text(
                    (tile_x + (TILE - label_width) // 2, tile_y + 109 - bounds[1]),
                    filename,
                    fill=LABEL_COLOR,
                    font=font,
                )
                count += 1

    if count != 43:
        raise AssertionError(f"Expected 43 items, produced {count}")
    preview.save(TOOLS / "out_stage8_disc_items_preview.png")


if __name__ == "__main__":
    main()
