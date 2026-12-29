"""Apply an alpha-locked MOONTOWN watercolor pass to both character atlases."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from uv_render_bld08 import _paper_grain


ROOT = Path(__file__).resolve().parents[1]
SIZE = (1024, 1152)
INK = np.array((59, 46, 37), dtype=np.float32)  # #3B2E25
PARCHMENT = np.array((239, 227, 202), dtype=np.float32)  # #EFE3CA


def reskin(atlas: Path, preview: Path) -> None:
    path = ROOT / atlas
    with Image.open(path) as image:
        if image.size != SIZE:
            raise ValueError(f"{atlas}: expected {SIZE}, got {image.size}")
        source = np.array(image.convert("RGBA"), dtype=np.uint8)

    # Resize each frame independently so neither neighboring frames nor feet shift.
    slim = Image.new("RGBA", SIZE)
    source_image = Image.fromarray(source, "RGBA")
    for row in range(9):
        for col in range(8):
            x, y = col * 128, row * 128
            cell = source_image.crop((x, y, x + 128, y + 128))
            slim.paste(cell.resize((116, 128), Image.Resampling.LANCZOS),
                       (x + 6, y))
    source = np.array(slim, dtype=np.uint8)

    alpha = source[..., 3].copy()
    opaque = alpha > 0
    hsv = cv2.cvtColor(source[..., :3], cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] *= 0.78
    rgb = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8),
                       cv2.COLOR_HSV2RGB).astype(np.float32)

    rgb[opaque] = rgb[opaque] * 0.78 + np.rint(rgb[opaque] / 24.0) * 24.0 * 0.22
    rgb[opaque] = (rgb[opaque] - 128.0) * 1.10 + 128.0
    rgb[opaque] = rgb[opaque] * 0.92 + PARCHMENT * 0.08

    gray = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8),
                        cv2.COLOR_RGB2GRAY).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy * gy)
    ink_mask = np.clip((mag - 90.0) / 150.0, 0.0, 1.0) * 0.55
    ink_mask[alpha <= 40] = 0.0
    rgb[opaque] = rgb[opaque] * (1.0 - ink_mask[opaque, None]) + INK * ink_mask[opaque, None]

    sharpened = Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8),
                                "RGB").filter(ImageFilter.UnsharpMask(
                                    radius=0.8, percent=135, threshold=2))
    rgb[opaque] = np.asarray(sharpened, dtype=np.float32)[opaque]
    grain = _paper_grain(alpha.shape[0], alpha.shape[1])
    rgb[opaque] *= (1.0 + (grain[opaque] - 1.0) * 0.14)[:, None]

    solid = (alpha > 70).astype(np.uint8)
    eroded = cv2.erode(solid, np.ones((3, 3), dtype=np.uint8),
                       borderType=cv2.BORDER_CONSTANT, borderValue=0)
    edge = (solid != 0) & (eroded == 0)
    rgb[edge] = rgb[edge] * 0.08 + INK * 0.92

    result = source.copy()
    result[opaque, :3] = np.clip(np.rint(rgb[opaque]), 0, 255).astype(np.uint8)
    assert result.shape[1::-1] == SIZE
    assert np.array_equal(result[..., 3], alpha)

    output = Image.fromarray(result, "RGBA")
    output.save(path)
    backdrop = Image.new("RGBA", SIZE, tuple(PARCHMENT.astype(int)) + (255,))
    backdrop.alpha_composite(output)
    backdrop.convert("RGB").save(ROOT / preview)
    if not path.is_file() or not (ROOT / preview).is_file():
        raise RuntimeError(f"Missing output for {atlas}")


def main() -> None:
    reskin(Path("web/assets/art/sheets/chars.png"),
           Path("tools/out_chars_moontown_preview.png"))
    reskin(Path("web/assets/art/gaiden/sheets/chars.png"),
           Path("tools/out_gaiden_chars_moontown_preview.png"))


if __name__ == "__main__":
    main()
