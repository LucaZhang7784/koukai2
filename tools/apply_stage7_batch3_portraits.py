"""Slice Stage 7 Batch 3 portraits 084–127 and build a labeled contact sheet."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"

ROOT = Path(REPO_ROOT)
SOURCE_SHEETS = tuple(
    ROOT / f"tools/out_stage7_p{start:03d}_{start + 5:03d}_raw.png"
    for start in range(84, 126, 6)
)
FINAL_SHEET = ROOT / "tools/out_stage7_p126_127_raw.png"
PORTRAIT_DIR = ROOT / "web/assets/art/portraits/named"
PREVIEW_PATH = ROOT / "tools/out_stage7_p084_127_preview.png"

SHEET_SIZE = (1536, 1024)
CELL_SIZE = 512
INSET = 4
PORTRAIT_SIZE = (256, 320)
THUMBNAIL_SIZE = (160, 200)


def load_sheets() -> list[Image.Image]:
    """Validate all source sheets before writing any output."""
    sheets = []
    for path in (*SOURCE_SHEETS, FINAL_SHEET):
        with Image.open(path) as source:
            if source.size != SHEET_SIZE or source.mode != "RGB":
                raise ValueError(
                    f"{path}: expected RGB {SHEET_SIZE}, got {source.mode} {source.size}"
                )
            sheets.append(source.copy())
    return sheets


def slice_portrait(sheet: Image.Image, cell_index: int) -> Image.Image:
    """Crop one inset 3x2 cell to a centered 4:5 portrait."""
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
    return inset.resize(
        PORTRAIT_SIZE,
        Image.Resampling.LANCZOS,
        box=(crop_left, 0, crop_left + crop_width, inset_height),
    )


def slice_final_portrait(sheet: Image.Image, half_index: int) -> Image.Image:
    """Crop one inset half of the final 2x1 sheet to a centered 4:5 portrait."""
    half_width = SHEET_SIZE[0] // 2
    left = half_index * half_width + INSET
    right = (half_index + 1) * half_width - INSET
    inset = sheet.crop((left, INSET, right, SHEET_SIZE[1] - INSET))

    crop_width = inset.width
    crop_height = crop_width * PORTRAIT_SIZE[1] / PORTRAIT_SIZE[0]
    crop_top = (inset.height - crop_height) / 2
    return inset.resize(
        PORTRAIT_SIZE,
        Image.Resampling.LANCZOS,
        box=(0, crop_top, crop_width, crop_top + crop_height),
    )


def make_preview(portraits: list[Image.Image]) -> Image.Image:
    columns = 6
    rows = 8
    margin = 20
    gutter = 16
    label_height = 24
    tile_width = THUMBNAIL_SIZE[0]
    tile_height = THUMBNAIL_SIZE[1] + label_height
    width = margin * 2 + columns * tile_width + (columns - 1) * gutter
    height = margin * 2 + rows * tile_height + (rows - 1) * gutter
    preview = Image.new("RGB", (width, height), "#EFE3CA")
    draw = ImageDraw.Draw(preview)
    font = ImageFont.load_default()

    for offset, portrait in enumerate(portraits):
        column = offset % columns
        row = offset // columns
        x = margin + column * (tile_width + gutter)
        y = margin + row * (tile_height + gutter)
        thumbnail = portrait.resize(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
        preview.paste(thumbnail, (x, y))
        draw.text(
            (x, y + THUMBNAIL_SIZE[1] + 5),
            f"portrait_{offset + 84:03d}.png",
            fill="#332B21",
            font=font,
        )

    return preview


def main() -> None:
    sheets = load_sheets()
    portraits = [
        slice_portrait(sheet, cell_index)
        for sheet in sheets[:-1]
        for cell_index in range(6)
    ]
    portraits.extend(slice_final_portrait(sheets[-1], index) for index in range(2))

    PORTRAIT_DIR.mkdir(parents=True, exist_ok=True)
    for index, portrait in enumerate(portraits, start=84):
        portrait.save(PORTRAIT_DIR / f"portrait_{index:03d}.png")

    preview = make_preview(portraits)
    preview.save(PREVIEW_PATH)
    print(f"Saved {len(portraits)} portraits ({PORTRAIT_SIZE[0]}x{PORTRAIT_SIZE[1]} RGB)")
    print(f"Preview: {PREVIEW_PATH} ({preview.width}x{preview.height} RGB)")


if __name__ == "__main__":
    main()
