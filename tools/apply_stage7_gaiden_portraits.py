"""Slice 30 Stage 7 Gaiden portraits and build a labeled contact sheet."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
SHEET_IDS = (
    ("122", "128", "129", "130", "131", "132"),
    ("133", "134", "135", "136", "137", "138"),
    ("139", "140", "141", "142", "143", "144"),
    ("145", "146", "147", "148", "149", "150"),
    ("151", "152", "153", "154", "155", "156"),
)
SOURCE_SHEETS = tuple(
    ROOT / f"tools/out_stage7_gaiden_{number:02d}_raw.png"
    for number in range(1, len(SHEET_IDS) + 1)
)
PORTRAIT_DIR = ROOT / "web/assets/art/gaiden/portraits"
PREVIEW_PATH = ROOT / "tools/out_stage7_gaiden_preview.png"

SHEET_SIZE = (1536, 1024)
CELL_SIZE = 512
INSET = 4
PORTRAIT_SIZE = (256, 320)
THUMBNAIL_SIZE = (160, 200)


def load_sheets() -> list[Image.Image]:
    """Validate all source sheets before writing any output."""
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
    """Crop the inset cell to a centered 4:5 portrait."""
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


def make_preview(portraits: list[Image.Image], ids: list[str]) -> Image.Image:
    columns = 6
    rows = 5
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

    for offset, (portrait, portrait_id) in enumerate(zip(portraits, ids, strict=True)):
        column = offset % columns
        row = offset // columns
        x = margin + column * (tile_width + gutter)
        y = margin + row * (tile_height + gutter)
        thumbnail = portrait.resize(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
        preview.paste(thumbnail, (x, y))
        draw.text(
            (x, y + THUMBNAIL_SIZE[1] + 5),
            f"portrait_{portrait_id}.png",
            fill="#332B21",
            font=font,
        )

    return preview


def main() -> None:
    sheets = load_sheets()
    portraits = [
        slice_portrait(sheet, cell_index)
        for sheet in sheets
        for cell_index in range(6)
    ]
    ids = [portrait_id for group in SHEET_IDS for portrait_id in group]

    PORTRAIT_DIR.mkdir(parents=True, exist_ok=True)
    for portrait_id, portrait in zip(ids, portraits, strict=True):
        portrait.save(PORTRAIT_DIR / f"portrait_{portrait_id}.png")

    preview = make_preview(portraits, ids)
    preview.save(PREVIEW_PATH)
    print(f"Saved {len(portraits)} portraits ({PORTRAIT_SIZE[0]}x{PORTRAIT_SIZE[1]} RGB)")
    print(f"Preview: {PREVIEW_PATH} ({preview.width}x{preview.height} RGB)")


if __name__ == "__main__":
    main()
