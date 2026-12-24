"""Extract and preview the four MOONTOWN compass layers from a 2x2 sheet."""

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "tools/out_moontown_compass_raw.png"
ART = ROOT / "web/assets/art/ui"
PREVIEW = ROOT / "tools/out_moontown_compass_preview.png"
SIZE = 256


def remove_border_white(image: Image.Image) -> Image.Image:
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    low = rgb.min(axis=2)
    high = rgb.max(axis=2)
    eligible = (low >= 242) & ((high.astype(np.int16) - low) <= 14)
    height, width = eligible.shape
    outside = np.zeros((height, width), dtype=bool)
    queue = deque()

    def add(y: int, x: int) -> None:
        if eligible[y, x] and not outside[y, x]:
            outside[y, x] = True
            queue.append((y, x))

    for x in range(width):
        add(0, x)
        add(height - 1, x)
    for y in range(height):
        add(y, 0)
        add(y, width - 1)
    while queue:
        y, x = queue.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < height and 0 <= nx < width:
                add(ny, nx)

    # Feather just the one-pixel object edge next to the removed exterior.
    edge = np.zeros_like(outside)
    edge[1:] |= outside[:-1]
    edge[:-1] |= outside[1:]
    edge[:, 1:] |= outside[:, :-1]
    edge[:, :-1] |= outside[:, 1:]
    edge &= ~outside
    alpha = np.full((height, width), 255, dtype=np.uint8)
    alpha[outside] = 0
    alpha[edge] = 224
    rgba = np.dstack((rgb, alpha))
    # Remove the white matte from semi-transparent edge pixels.
    if edge.any():
        a = alpha[edge].astype(np.float32)[:, None] / 255.0
        rgba[edge, :3] = np.clip(
            (rgb[edge].astype(np.float32) - (1.0 - a) * 255.0) / a,
            0,
            255,
        ).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def trimmed(image: Image.Image) -> Image.Image:
    box = image.getchannel("A").getbbox()
    if box is None:
        raise ValueError("Quadrant contains no visible art")
    return image.crop(box)


def make_face(image: Image.Image) -> Image.Image:
    image = trimmed(image)
    scale = min(248 / image.width, 248 / image.height)
    image = image.resize(
        (round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS
    )
    canvas = Image.new("RGBA", (SIZE, SIZE))
    canvas.alpha_composite(image, ((SIZE - image.width) // 2, (SIZE - image.height) // 2))
    return canvas


def make_needle(image: Image.Image) -> Image.Image:
    image = trimmed(image)
    scale = min(190 / image.height, 248 / image.width)
    image = image.resize(
        (round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS
    )
    alpha = np.asarray(image.getchannel("A"))
    widths = np.count_nonzero(alpha > 127, axis=1)
    # The brass diamond equator is near the needle's middle, not its tips.
    middle = image.height // 2
    radius = max(1, image.height // 4)
    candidates = np.arange(max(0, middle - radius), min(image.height, middle + radius + 1))
    pivot_y = int(candidates[np.argmax(widths[candidates])])
    x = round((SIZE - image.width) / 2)
    y = round(SIZE / 2 - (pivot_y + 0.5))
    canvas = Image.new("RGBA", (SIZE, SIZE))
    canvas.alpha_composite(image, (x, y))
    return canvas


def main() -> None:
    with Image.open(SOURCE) as source:
        if source.size != (1254, 1254):
            raise ValueError(f"Expected 1254x1254 source, got {source.size}")
        half = 627
        quadrants = [
            source.crop((0, 0, half, half)),
            source.crop((half, 0, 1254, half)),
            source.crop((0, half, half, 1254)),
            source.crop((half, half, 1254, 1254)),
        ]

    layers = [remove_border_white(quadrant) for quadrant in quadrants]
    face = make_face(layers[0])
    needles = [make_needle(layer) for layer in layers[1:]]
    ART.mkdir(parents=True, exist_ok=True)
    for name, layer in zip(
        ("compass_face.png", "compass_needle_heading.png", "compass_needle_wind.png", "compass_needle_current.png"),
        (face, *needles),
    ):
        layer.save(ART / name)

    preview = Image.new("RGBA", (SIZE * 3, SIZE), (230, 225, 215, 255))
    for index, (needle, angle) in enumerate(zip(needles, (0, 45, 135))):
        composite = face.copy()
        composite.alpha_composite(needle.rotate(-angle, Image.Resampling.BICUBIC))
        preview.alpha_composite(composite, (index * SIZE, 0))
    preview.convert("RGB").save(PREVIEW)


if __name__ == "__main__":
    main()
