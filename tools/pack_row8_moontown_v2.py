"""Pack Row 8 (4 same-direction NPC pairs) in MOONTOWN v2 into chars.png & chars_nrm.png."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from pack_all8_chars_v2 import remove_white_bg_floodfill, cell_normal, CELL, BASELINE_Y

SHEETS = ROOT / "web/assets/art/sheets"
TOOLS = ROOT / "tools"
SRC = TOOLS / "out_3d_r8_npcs_moontown_v2_4x2_raw.png"

# (target_h per column so guard's tall spear doesn't shrink his body, dog stays shorter, sage compact)
COL_TARGET_H = [112, 86, 118, 102]


def fit_to_height(q: Image.Image, target_h: int) -> Image.Image:
    arr = np.array(q)
    ys, xs = np.where(arr[:, :, 3] > 24)
    if len(ys) == 0:
        raise RuntimeError("Empty cell!")
    crop = q.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    cw, ch = crop.size
    scale = target_h / float(ch)
    nw = max(1, int(round(cw * scale)))
    nh = target_h
    if nw > CELL - 4:
        scale = (CELL - 4) / float(cw)
        nw = CELL - 4
        nh = max(1, int(round(ch * scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    cell = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    px = (CELL - nw) // 2
    py = BASELINE_Y - nh
    cell.alpha_composite(resized, (px, py))
    return cell


def main() -> None:
    src = Image.open(SRC).convert("RGBA")
    w, h = src.size
    cw, ch = w / 4.0, h / 2.0

    alb = Image.open(SHEETS / "chars.png").convert("RGBA")
    nrm = Image.open(SHEETS / "chars_nrm.png").convert("RGBA")

    row8_cells = []
    for col in range(4):
        for row in range(2):
            box = (int(round(col * cw)), int(round(row * ch)), int(round((col + 1) * cw)), int(round((row + 1) * ch)))
            q = remove_white_bg_floodfill(src.crop(box))
            cell = fit_to_height(q, COL_TARGET_H[col])
            atlas_col = col * 2 + row
            alb.paste(cell, (atlas_col * CELL, 8 * CELL))
            nrm.paste(cell_normal(cell), (atlas_col * CELL, 8 * CELL))
            row8_cells.append(cell)
            print(f"Packed Row 8 col {atlas_col} (src c={col}, r={row}, h={COL_TARGET_H[col]})")

    alb.save(SHEETS / "chars.png")
    nrm.save(SHEETS / "chars_nrm.png")

    # Side-by-side cohesion check: Joao (r9 c4), Bonnet (r21 c4), Sailor (r23 c4), + all 8 Row 8 cells
    strip = Image.new("RGBA", (11 * CELL, CELL + 16), (48, 54, 62, 255))
    samples = [
        alb.crop((4 * CELL, 9 * CELL, 5 * CELL, 10 * CELL)),
        alb.crop((4 * CELL, 21 * CELL, 5 * CELL, 22 * CELL)),
        alb.crop((4 * CELL, 23 * CELL, 5 * CELL, 24 * CELL)),
        *row8_cells,
    ]
    for i, c in enumerate(samples):
        strip.alpha_composite(c, (i * CELL, 8))
    draw = ImageDraw.Draw(strip)
    draw.line((0, 8 + BASELINE_Y, strip.width, 8 + BASELINE_Y), fill=(255, 64, 64, 220), width=1)
    strip.convert("RGB").save(TOOLS / "check_row8_v2_vs_heroes.png")
    print("Saved chars.png, chars_nrm.png, and tools/check_row8_v2_vs_heroes.png")


if __name__ == "__main__":
    main()
