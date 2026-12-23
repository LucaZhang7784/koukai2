"""Apply an alpha-locked MOONTOWN watercolor pass to both character atlases."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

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

    alpha = source[..., 3].copy()
    opaque = alpha > 0
    hsv = cv2.cvtColor(source[..., :3], cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] *= 0.78
    rgb = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8),
                       cv2.COLOR_HSV2RGB).astype(np.float32)

    shadow_lift = np.clip((96.0 - rgb) / 96.0, 0.0, 1.0) * 10.0
    rgb[opaque] += shadow_lift[opaque]
    rgb[opaque] = rgb[opaque] * 0.91 + PARCHMENT * 0.09
    grain = _paper_grain(alpha.shape[0], alpha.shape[1])
    rgb[opaque] *= (1.0 + (grain[opaque] - 1.0) * 0.18)[:, None]

    solid = (alpha > 60).astype(np.uint8)
    eroded = cv2.erode(solid, np.ones((3, 3), dtype=np.uint8),
                       borderType=cv2.BORDER_CONSTANT, borderValue=0)
    edge = (solid != 0) & (eroded == 0)
    rgb[edge] = rgb[edge] * 0.22 + INK * 0.78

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
