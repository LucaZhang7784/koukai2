"""Prepare the Stage 5 duel background and battle textures."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw
import math


REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"
ROOT = Path(REPO_ROOT)
LANCZOS = Image.Resampling.LANCZOS


def open_rgb(path: Path, expected_size: tuple[int, int]) -> Image.Image:
    with Image.open(path) as source:
        if source.size != expected_size or source.mode != "RGB":
            raise ValueError(
                f"{path}: expected RGB {expected_size}, got {source.mode} {source.size}"
            )
        return source.copy()


def save_rgb(image: Image.Image, path: Path, size: tuple[int, int]) -> None:
    if image.mode != "RGB" or image.size != size:
        raise ValueError(f"{path}: unexpected output {image.mode} {image.size}")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    print(f"{path} | RGB {image.width}x{image.height}")


def seamless_wrap(source: Image.Image, band: int = 64) -> Image.Image:
    """Blend the offset image's center cross, then restore its original phase.

    Pixels paired across each center line get identical values at the line and
    progressively less blending toward the band edge. After the inverse offset,
    these paired pixels form matching opposite tile borders.
    """
    width, height = source.size
    if width % 2 or height % 2 or not 0 < band < min(width, height) // 2:
        raise ValueError("The seamless blend needs even dimensions and a smaller band")

    shifted = ImageChops.offset(source, width // 2, height // 2)
    pixels = shifted.load()
    for distance in range(band):
        weight = (1 + math.cos(math.pi * distance / band)) / 2
        left, right = width // 2 - 1 - distance, width // 2 + distance
        for y in range(height):
            a, b = pixels[left, y], pixels[right, y]
            average = tuple((a[c] + b[c]) / 2 for c in range(3))
            pixels[left, y] = tuple(round(a[c] * (1 - weight) + average[c] * weight) for c in range(3))
            pixels[right, y] = tuple(round(b[c] * (1 - weight) + average[c] * weight) for c in range(3))

    for distance in range(band):
        weight = (1 + math.cos(math.pi * distance / band)) / 2
        top, bottom = height // 2 - 1 - distance, height // 2 + distance
        for x in range(width):
            a, b = pixels[x, top], pixels[x, bottom]
            average = tuple((a[c] + b[c]) / 2 for c in range(3))
            pixels[x, top] = tuple(round(a[c] * (1 - weight) + average[c] * weight) for c in range(3))
            pixels[x, bottom] = tuple(round(b[c] * (1 - weight) + average[c] * weight) for c in range(3))

    return ImageChops.offset(shifted, width // 2, height // 2)


def make_preview(duel: Image.Image, textures: dict[str, Image.Image]) -> Image.Image:
    margin, gap, label_height = 24, 24, 30
    panel = 1024
    canvas_width = margin * 2 + panel * 2 + gap
    first_row = margin + label_height + duel.height + gap
    canvas_height = first_row + 2 * (label_height + panel) + gap + margin
    sheet = Image.new("RGB", (canvas_width, canvas_height), (27, 30, 38))
    draw = ImageDraw.Draw(sheet)
    duel_x = (canvas_width - duel.width) // 2
    draw.text((duel_x, margin), "duel_sea.png  |  1440 x 528", fill="white")
    sheet.paste(duel, (duel_x, margin + label_height))

    for index, name in enumerate(("sea_tex", "land_tex", "coast_tex", "minimap_bg")):
        x = margin + (index % 2) * (panel + gap)
        y = first_row + (index // 2) * (label_height + panel)
        tile = textures[name]
        draw.text((x, y), f"{name}.png  |  {'single' if name == 'minimap_bg' else '2 x 2 tile'}", fill="white")
        image_y = y + label_height
        if name == "minimap_bg":
            sheet.paste(tile, (x + (panel - tile.width) // 2, image_y + (panel - tile.height) // 2))
        else:
            for row in range(2):
                for col in range(2):
                    sheet.paste(tile, (x + col * tile.width, image_y + row * tile.height))
    return sheet


def main() -> None:
    duel_source = open_rgb(ROOT / "tools/out_stage5_duel_sea_raw.png", (2172, 724))
    crop_width = 724 * 1440 / 528
    left = (duel_source.width - crop_width) / 2
    duel = duel_source.resize(
        (1440, 528), LANCZOS, box=(left, 0, left + crop_width, 724)
    )
    save_rgb(duel, ROOT / "web/assets/art/backgrounds/duel_sea.png", (1440, 528))

    atlas = open_rgb(ROOT / "tools/out_stage5_battle_tex_2x2.png", (1254, 1254))
    half = 627
    inset = 6
    quadrants = {
        "sea_tex": (0, 0),
        "land_tex": (half, 0),
        "coast_tex": (0, half),
        "minimap_bg": (half, half),
    }
    textures: dict[str, Image.Image] = {}
    for name, (x, y) in quadrants.items():
        # Leave six pixels on every side of each quadrant, especially the shared edges.
        crop = atlas.crop((x + inset, y + inset, x + half - inset, y + half - inset))
        tile = crop.resize((512, 512), LANCZOS)
        if name != "minimap_bg":
            tile = seamless_wrap(tile)
        textures[name] = tile
        save_rgb(tile, ROOT / f"web/assets/art/battle/{name}.png", (512, 512))

    preview = make_preview(duel, textures)
    save_rgb(preview, ROOT / "tools/out_stage5_part1_preview.png", preview.size)


if __name__ == "__main__":
    main()
