"""Clean the Stage 5 battle ship sheet and make a sea-background preview."""

from collections import deque
from pathlib import Path

from PIL import Image


REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"
ROOT = Path(REPO_ROOT)
SOURCE = ROOT / "tools/out_stage5_battle_ships_raw.png"
OUTPUT = ROOT / "web/assets/art/sheets/battle_ships.png"
SEA = ROOT / "web/assets/art/battle/sea_tex.png"
PREVIEW = ROOT / "tools/out_stage5_battle_ships_preview.png"
CELL = 256
COLS, ROWS = 6, 4
INK = (59, 46, 37)


def clean_cell(cell: Image.Image) -> Image.Image:
    """Remove border-connected white and only strictly neutral enclosed white."""
    rgb = cell.convert("RGB")
    pixels = rgb.load()
    width, height = rgb.size
    clear = bytearray(width * height)
    queue = deque()

    def outer_white(x: int, y: int) -> bool:
        color = pixels[x, y]
        return min(color) >= 240 and max(color) - min(color) <= 18

    def enqueue(x: int, y: int) -> None:
        index = y * width + x
        if not clear[index] and outer_white(x, y):
            clear[index] = 1
            queue.append((x, y))

    for x in range(width):
        enqueue(x, 0)
        enqueue(x, height - 1)
    for y in range(height):
        enqueue(0, y)
        enqueue(width - 1, y)

    while queue:
        x, y = queue.popleft()
        if x:
            enqueue(x - 1, y)
        if x + 1 < width:
            enqueue(x + 1, y)
        if y:
            enqueue(x, y - 1)
        if y + 1 < height:
            enqueue(x, y + 1)

    # The interior test is deliberately stricter than the border flood fill.
    # Warm cream sails (notably their blue deficit) remain opaque.
    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            if min(r, g, b) >= 246 and max(r, g, b) - min(r, g, b) <= 8:
                clear[y * width + x] = 1

    result = Image.new("RGBA", (width, height))
    output = result.load()
    for y in range(height):
        for x in range(width):
            if clear[y * width + x]:
                continue
            r, g, b = pixels[x, y]
            adjacent = (
                (x > 0 and clear[y * width + x - 1])
                or (x + 1 < width and clear[y * width + x + 1])
                or (y > 0 and clear[(y - 1) * width + x])
                or (y + 1 < height and clear[(y + 1) * width + x])
            )
            saturation = max(r, g, b) - min(r, g, b)
            luminance = (299 * r + 587 * g + 114 * b) / 1000
            if adjacent and luminance >= 210 and saturation <= 24:
                # Fade the neutral white fringe and tint its residual color so
                # resampling cannot carry a bright RGB halo into transparent sea.
                strength = min(1.0, max(0.0, (luminance - 210) / 45))
                alpha = max(8, round(255 * (1 - 0.88 * strength)))
                blend = 0.35 + 0.55 * strength
                r = round(r * (1 - blend) + INK[0] * blend)
                g = round(g * (1 - blend) + INK[1] * blend)
                b = round(b * (1 - blend) + INK[2] * blend)
                output[x, y] = (r, g, b, alpha)
            else:
                output[x, y] = (r, g, b, 255)
    return result


def main() -> None:
    with Image.open(SOURCE) as raw:
        if raw.size != (1536, 1024) or raw.mode != "RGB":
            raise ValueError(f"Expected 1536x1024 RGB source, got {raw.size} {raw.mode}")
        sheet = Image.new("RGBA", raw.size)
        for row in range(ROWS):
            for col in range(COLS):
                x, y = col * CELL, row * CELL
                sheet.paste(clean_cell(raw.crop((x, y, x + CELL, y + CELL))), (x, y))

    sheet = sheet.resize((768, 512), Image.Resampling.LANCZOS)
    data = list(sheet.getdata())
    sheet.putdata([(0, 0, 0, 0) if a <= 4 else (r, g, b, a)
                   for r, g, b, a in data])
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUTPUT)

    with Image.open(SEA) as sea_source:
        tile = sea_source.convert("RGBA")
    preview = Image.new("RGBA", sheet.size)
    for y in range(0, preview.height, tile.height):
        for x in range(0, preview.width, tile.width):
            preview.paste(tile, (x, y))
    preview.alpha_composite(sheet)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    preview.save(PREVIEW)

    for path, expected in ((OUTPUT, (768, 512)), (PREVIEW, (768, 512))):
        with Image.open(path) as saved:
            if saved.size != expected or saved.mode != "RGBA":
                raise RuntimeError(f"Unexpected saved image: {path}: {saved.size} {saved.mode}")
            print(f"{path} — {saved.width}x{saved.height} {saved.mode}")


if __name__ == "__main__":
    main()
