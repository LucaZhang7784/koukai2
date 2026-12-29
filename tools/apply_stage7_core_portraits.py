"""Slice the approved Stage 7 portrait sheets and build a review sheet."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"

ROOT = Path(REPO_ROOT)
SOURCE_SHEETS = (
    ROOT / "tools/out_stage7_preview_protagonists_v3_raw.png",
    ROOT / "tools/out_stage7_preview_frequent_v3_raw.png",
)
PORTRAIT_DIR = ROOT / "web/assets/art/portraits/named"
PREVIEW_PATH = ROOT / "tools/out_stage7_core_12_preview.png"

SHEET_SIZE = (1536, 1024)
CELL_SIZE = 512
INSET = 4
PORTRAIT_SIZE = (256, 320)
THUMBNAIL_SIZE = (64, 80)


def load_sheets() -> list[Image.Image]:
    """Validate both inputs before writing any output."""
    sheets = []
    for path in SOURCE_SHEETS:
        with Image.open(path) as source:
            if source.size != SHEET_SIZE or source.mode != "RGB":
                raise ValueError(
                    f"{path}: expected RGB {SHEET_SIZE}, got {source.mode} {source.size}"
                )
            sheets.append(source.copy())
    return sheets


def slice_portrait(sheet: Image.Image, cell_index: int) -> Image.Image:
    column = cell_index % 3
    row = cell_index // 3
    left = column * CELL_SIZE + INSET
    top = row * CELL_SIZE + INSET
    right = (column + 1) * CELL_SIZE - INSET
    bottom = (row + 1) * CELL_SIZE - INSET

    inset_width = right - left
    inset_height = bottom - top
    crop_width = inset_height * PORTRAIT_SIZE[0] / PORTRAIT_SIZE[1]
    crop_left = (inset_width - crop_width) / 2
    inset = sheet.crop((left, top, right, bottom))
    # Pillow's fractional resize box preserves the full 504px inset height
    # and the exact 4:5 crop (403.2px wide).
    return inset.resize(
        PORTRAIT_SIZE,
        Image.Resampling.LANCZOS,
        box=(crop_left, 0, crop_left + crop_width, inset_height),
    )


def make_preview(portraits: list[Image.Image]) -> Image.Image:
    columns, rows = 6, 2
    gutter = 16
    margin = 20
    label_height = 24
    thumbnail_gap = 7
    footer = label_height + thumbnail_gap + THUMBNAIL_SIZE[1]
    tile_width = PORTRAIT_SIZE[0]
    tile_height = PORTRAIT_SIZE[1] + footer
    width = margin * 2 + columns * tile_width + (columns - 1) * gutter
    height = margin * 2 + rows * tile_height + (rows - 1) * gutter
    preview = Image.new("RGB", (width, height), "#EFE3CA")
    draw = ImageDraw.Draw(preview)
    font = ImageFont.load_default()

    for index, portrait in enumerate(portraits):
        column = index % columns
        row = index // columns
        x = margin + column * (tile_width + gutter)
        y = margin + row * (tile_height + gutter)
        preview.paste(portrait, (x, y))
        label = f"portrait_{index:03d}.png"
        draw.text((x, y + PORTRAIT_SIZE[1] + 5), label, fill="#332B21", font=font)
        thumbnail = portrait.resize(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
        preview.paste(thumbnail, (x, y + PORTRAIT_SIZE[1] + label_height + thumbnail_gap))

    return preview


def main() -> None:
    sheets = load_sheets()
    portraits = [
        slice_portrait(sheet, cell_index)
        for sheet in sheets
        for cell_index in range(6)
    ]

    PORTRAIT_DIR.mkdir(parents=True, exist_ok=True)
    for index, portrait in enumerate(portraits):
        path = PORTRAIT_DIR / f"portrait_{index:03d}.png"
        portrait.save(path)
        print(f"{path} {portrait.width}x{portrait.height} RGB")

    preview = make_preview(portraits)
    preview.save(PREVIEW_PATH)
    print(f"{PREVIEW_PATH} {preview.width}x{preview.height} RGB")


if __name__ == "__main__":
    main()
