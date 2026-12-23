"""Apply the stage 5 part 2 battle prop and duel captain art sheets."""

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"
ROOT = Path(REPO_ROOT)
INK = np.array((59, 46, 37), dtype=np.float32)


def open_rgb(relative_path: str, expected_size: tuple[int, int]) -> Image.Image:
    path = ROOT / relative_path
    with Image.open(path) as source:
        if source.size != expected_size:
            raise ValueError(f"{path}: expected {expected_size}, got {source.size}")
        return source.convert("RGB")


def remove_background(cell: Image.Image, clear_white_gaps: bool = False) -> Image.Image:
    rgb = np.asarray(cell.convert("RGB"), dtype=np.uint8).copy()
    height, width = rgb.shape[:2]
    minimum = rgb.min(axis=2).astype(np.int16)
    maximum = rgb.max(axis=2).astype(np.int16)
    neutral = (minimum >= 238) & (maximum - minimum <= 20)
    outside = np.zeros((height, width), dtype=bool)
    queue = deque()

    def seed(y: int, x: int) -> None:
        if neutral[y, x] and not outside[y, x]:
            outside[y, x] = True
            queue.append((y, x))

    for x in range(width):
        seed(0, x)
        seed(height - 1, x)
    for y in range(height):
        seed(y, 0)
        seed(y, width - 1)

    while queue:
        y, x = queue.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < height and 0 <= nx < width and neutral[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True
                queue.append((ny, nx))

    transparent = outside
    if clear_white_gaps:
        transparent = outside | ((minimum >= 247) & (maximum - minimum <= 6))
    alpha = np.where(transparent, 0, 255).astype(np.uint8)

    # Soften only the one-pixel neutral rim that touches removed background.
    adjacent = np.zeros_like(transparent)
    adjacent[1:, :] |= transparent[:-1, :]
    adjacent[:-1, :] |= transparent[1:, :]
    adjacent[:, 1:] |= transparent[:, :-1]
    adjacent[:, :-1] |= transparent[:, 1:]
    fringe = adjacent & ~transparent & (minimum >= 190) & (maximum - minimum <= 20)
    whiteness = np.clip((minimum.astype(np.float32) - 190) / 65, 0, 1)
    strength = 0.28 * whiteness
    rgb[fringe] = np.clip(
        rgb[fringe].astype(np.float32) * (1 - strength[fringe, None])
        + INK * strength[fringe, None], 0, 255
    ).astype(np.uint8)
    rgba = np.dstack((rgb, alpha))
    rgba[rgba[:, :, 3] <= 4] = (0, 0, 0, 0)
    return Image.fromarray(rgba, "RGBA")


def keep_largest_component(image: Image.Image) -> Image.Image:
    pixels = np.asarray(image.convert("RGBA"), dtype=np.uint8).copy()
    alpha = pixels[:, :, 3]
    opaque = alpha > 20
    visited = np.zeros_like(opaque)
    height, width = opaque.shape
    largest = []

    for start_y, start_x in zip(*np.nonzero(opaque)):
        if visited[start_y, start_x]:
            continue
        visited[start_y, start_x] = True
        queue = deque([(start_y, start_x)])
        component = []
        while queue:
            y, x = queue.popleft()
            component.append((y, x))
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < height and 0 <= nx < width and opaque[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    queue.append((ny, nx))
        if len(component) > len(largest):
            largest = component

    keep = np.zeros_like(opaque)
    if largest:
        ys, xs = zip(*largest)
        keep[ys, xs] = True
        adjacent = keep.copy()
        adjacent[1:, :] |= keep[:-1, :]
        adjacent[:-1, :] |= keep[1:, :]
        adjacent[:, 1:] |= keep[:, :-1]
        adjacent[:, :-1] |= keep[:, 1:]
        keep |= adjacent & (alpha > 0) & ~opaque
    pixels[~keep] = (0, 0, 0, 0)
    return Image.fromarray(pixels, "RGBA")


def tight_crop(image: Image.Image) -> Image.Image:
    bounds = image.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("A source cell contains no foreground after background removal")
    return image.crop(bounds)


def fit(image: Image.Image, max_width: int, max_height: int) -> Image.Image:
    ratio = min(max_width / image.width, max_height / image.height)
    size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
    return image.resize(size, Image.Resampling.LANCZOS)


def clean_alpha(image: Image.Image) -> Image.Image:
    pixels = np.asarray(image, dtype=np.uint8).copy()
    pixels[pixels[:, :, 3] <= 4] = (0, 0, 0, 0)
    return Image.fromarray(pixels, "RGBA")


def save(image: Image.Image, relative_path: str) -> None:
    path = ROOT / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    if not path.is_file():
        raise RuntimeError(f"Output was not written: {path}")
    with Image.open(path) as check:
        if check.size != image.size:
            raise RuntimeError(f"Output dimensions changed: {path}")
    print(f"{path} {image.width}x{image.height}")


def make_props() -> Image.Image:
    sheet = open_rgb("tools/out_stage5_battle_props_raw.png", (2172, 724))
    result = Image.new("RGBA", (512, 128))
    for index in range(4):
        cell = sheet.crop((index * 543, 0, (index + 1) * 543, 724))
        island = fit(tight_crop(remove_background(cell)), 120, 120)
        x = index * 128 + (128 - island.width) // 2
        y = (128 - island.height) // 2
        result.alpha_composite(island, (x, y))
    result = clean_alpha(result)
    save(result, "web/assets/art/sheets/battle_terrain_props.png")
    return result


def make_captains() -> list[Image.Image]:
    sources = (
        "tools/out_stage5_captains_0_5_v4_raw.png",
        "tools/out_stage5_captains_6_11_v4_raw.png",
    )
    captains = []
    for sheet_index, source in enumerate(sources):
        sheet = open_rgb(source, (1536, 1024))
        split_captains = None
        if sheet_index == 0:
            combined = remove_background(sheet.crop((0, 0, 1000, 512)), clear_white_gaps=True)
            pixels = np.asarray(combined, dtype=np.uint8)
            opaque = pixels[:, :, 3] > 20
            visited = np.zeros_like(opaque)
            components = []
            height, width = opaque.shape
            for start_y, start_x in zip(*np.nonzero(opaque)):
                if visited[start_y, start_x]:
                    continue
                visited[start_y, start_x] = True
                queue = deque([(start_y, start_x)])
                component = []
                min_x = start_x
                while queue:
                    y, x = queue.popleft()
                    component.append((y, x))
                    min_x = min(min_x, x)
                    for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                        if 0 <= ny < height and 0 <= nx < width and opaque[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            queue.append((ny, nx))
                components.append((len(component), min_x, component))
            if len(components) < 2:
                raise ValueError("Expected two captain components in the first sheet")
            largest = sorted(components, key=lambda item: item[0], reverse=True)[:2]
            split_captains = []
            for _, _, component in sorted(largest, key=lambda item: item[1]):
                mask = np.zeros_like(opaque)
                ys, xs = zip(*component)
                mask[ys, xs] = True
                adjacent = mask.copy()
                adjacent[1:, :] |= mask[:-1, :]
                adjacent[:-1, :] |= mask[1:, :]
                adjacent[:, 1:] |= mask[:, :-1]
                adjacent[:, :-1] |= mask[:, 1:]
                isolated = pixels.copy()
                isolated[~(mask | (adjacent & (pixels[:, :, 3] > 0) & ~opaque))] = (0, 0, 0, 0)
                split_captains.append(Image.fromarray(isolated, "RGBA"))
        for cell_index in range(6):
            index = sheet_index * 6 + cell_index
            column, row = cell_index % 3, cell_index // 3
            if split_captains is not None and cell_index in (0, 1):
                foreground = tight_crop(split_captains[cell_index])
            else:
                cell = sheet.crop((column * 512, row * 512, (column + 1) * 512, (row + 1) * 512))
                foreground = tight_crop(keep_largest_component(remove_background(cell, clear_white_gaps=True)))
            canvas_size = (1086, 1448) if index == 0 else (1024, 1536)
            fitted = fit(foreground, int(canvas_size[0] * 0.92), int(canvas_size[1] * 0.94))
            canvas = Image.new("RGBA", canvas_size)
            x = (canvas_size[0] - fitted.width) // 2
            y = canvas_size[1] - round(canvas_size[1] * 0.03) - fitted.height
            canvas.alpha_composite(fitted, (x, y))
            canvas = clean_alpha(canvas)
            save(canvas, f"web/assets/art/duel/captain_{index:03d}.png")
            captains.append(canvas)
    return captains


def make_preview(props: Image.Image, captains: list[Image.Image]) -> None:
    sea_path = ROOT / "web/assets/art/battle/sea_tex.png"
    with Image.open(sea_path) as source:
        tile = source.convert("RGBA")
    if tile.width == 0 or tile.height == 0:
        raise ValueError(f"Empty sea texture: {sea_path}")
    sea = Image.new("RGBA", (512, 128))
    for y in range(0, 128, tile.height):
        for x in range(0, 512, tile.width):
            piece = tile.crop((0, 0, min(tile.width, 512 - x), min(tile.height, 128 - y)))
            sea.alpha_composite(piece, (x, y))
    sea.alpha_composite(props)
    top = sea.resize((1024, 256), Image.Resampling.NEAREST).convert("RGB")

    card_width, card_height = 170, 230
    gap, margin = 8, 12
    grid_width = 6 * card_width + 5 * gap
    width = max(top.width, grid_width + 2 * margin)
    grid_y = 256 + 24
    height = grid_y + 2 * card_height + gap + margin
    preview = Image.new("RGB", (width, height), "#EFE3CA")
    preview.paste(top, ((width - top.width) // 2, 0))
    draw = ImageDraw.Draw(preview)
    font = ImageFont.load_default()
    grid_x = (width - grid_width) // 2
    for index, captain in enumerate(captains):
        col, row = index % 6, index // 6
        x = grid_x + col * (card_width + gap)
        y = grid_y + row * (card_height + gap)
        thumbnail = fit(captain, card_width - 8, card_height - 28)
        base = Image.new("RGBA", (card_width, card_height - 22), "#EFE3CA")
        base.alpha_composite(thumbnail, ((card_width - thumbnail.width) // 2, base.height - thumbnail.height))
        preview.paste(base.convert("RGB"), (x, y))
        draw.text((x + 4, y + card_height - 18), f"captain_{index:03d}.png", fill="#3B2E25", font=font)
    save(preview, "tools/out_stage5_part2_preview.png")


def main() -> None:
    props = make_props()
    captains = make_captains()
    make_preview(props, captains)


if __name__ == "__main__":
    main()
