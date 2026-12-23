"""Apply an alpha-locked MOONTOWN watercolor pass to the port prop atlases."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from uv_render_bld08 import _paper_grain


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "web/assets/art/buildings"
INK = np.array((59, 46, 37), dtype=np.float32)  # #3B2E25
PARCHMENT = np.array((239, 227, 202), dtype=np.float32)  # #EFE3CA


def reskin(name: str, expected_size: tuple[int, int], saturation: float,
           glaze: float, contour_opacity: float) -> None:
    path = ART / name
    with Image.open(path) as image:
        if image.size != expected_size:
            raise ValueError(f"{name}: expected {expected_size}, got {image.size}")
        source = np.array(image.convert("RGBA"), dtype=np.uint8)

    alpha = source[..., 3].copy()
    hsv = cv2.cvtColor(source[..., :3], cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] *= saturation
    rgb = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8),
                       cv2.COLOR_HSV2RGB).astype(np.float32)

    if name == "port_props.png":
        green = ((rgb[..., 1] > rgb[..., 0] * 1.05) &
                 (rgb[..., 1] > rgb[..., 2] * 1.08))
        rgb[green] = rgb[green] * 0.88 + np.array((148, 152, 102)) * 0.12
    else:
        rgb = rgb * 0.80 + np.array((186, 126, 78)) * 0.20

    rgb = rgb * (1.0 - glaze) + PARCHMENT * glaze
    grain = _paper_grain(alpha.shape[0], alpha.shape[1])
    opaque = alpha > 0
    rgb[opaque] *= (1.0 + (grain[opaque] - 1.0) * 0.24)[:, None]

    solid = (alpha > 40).astype(np.uint8)
    eroded = cv2.erode(solid, np.ones((3, 3), dtype=np.uint8),
                       borderType=cv2.BORDER_CONSTANT, borderValue=0)
    edge = (solid != 0) & (eroded == 0)
    rgb[edge] = rgb[edge] * (1.0 - contour_opacity) + INK * contour_opacity

    result = source.copy()
    result[..., :3] = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    assert np.array_equal(result[..., 3], alpha)
    assert (result.shape[1], result.shape[0]) == expected_size

    output = Image.fromarray(result, "RGBA")
    output.save(path)

    backdrop = Image.new("RGBA", expected_size, tuple(PARCHMENT.astype(int)) + (255,))
    backdrop.alpha_composite(output)
    preview = ROOT / "tools" / f"out_{path.stem}_moontown_preview.png"
    backdrop.convert("RGB").save(preview)
    if not path.is_file() or not preview.is_file():
        raise RuntimeError(f"Missing output for {name}")


def main() -> None:
    reskin("port_props.png", (1024, 768), 0.76, 0.08, 0.70)
    reskin("door_arrows.png", (672, 96), 0.78, 0.06, 0.80)


if __name__ == "__main__":
    main()
