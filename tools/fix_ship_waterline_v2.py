"""Replace opaque crusty white bottom foam ribbon in sea_ships.png with a natural 16th-century wet-timber submerged waterline."""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "web/assets/art/sheets"
TOOLS = ROOT / "tools"
CELL = 256


def process_cell(cell_rgba: np.ndarray) -> np.ndarray:
    out = cell_rgba.copy()
    h, w, _ = out.shape
    a = out[:, :, 3]
    ys, xs = np.where(a > 24)
    if len(ys) == 0:
        return out

    y_max = int(ys.max())
    rgb = out[:, :, :3].astype(np.float32)
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    lum = rgb.mean(axis=2)

    # 1. Strip the bright crusty cream-white foam noodle sitting along the lower edge of the hull.
    # For each column, scan UP from the bottom opaque pixel to detect the contiguous bright low-chroma foam band.
    foam_mask = np.zeros((h, w), dtype=bool)
    for x in range(w):
        col_ys = np.where(a[:, x] > 20)[0]
        if len(col_ys) == 0:
            continue
        bot = int(col_ys[-1])
        # Walk up at most 26px from the bottom of this column
        top_scan = max(0, bot - 26)
        started = False
        for y in range(bot, top_scan - 1, -1):
            if a[y, x] <= 20:
                if started:
                    break
                continue
            r, g, b = rgb[y, x]
            ch = max(r, g, b) - min(r, g, b)
            lm = (r + g + b) / 3.0
            # Foam noodle is pale/whitish-cream (high lum, low chroma) — darker wood planks have higher chroma (warm brown) and lower lum
            if lm >= 132.0 and ch <= 58.0:
                foam_mask[y, x] = True
                started = True
            elif lm >= 165.0 and ch <= 75.0:
                foam_mask[y, x] = True
                started = True
            elif started and lm >= 115.0 and ch <= 42.0:
                foam_mask[y, x] = True
            else:
                # Reached solid dark wooden hull contour
                break

    out[foam_mask, 3] = 0

    # 2. Apply realistic 16th-century wet-timber waterline darkening & gentle feathered fade into the water
    # for the lowest ~14px of the remaining wooden hull per column!
    a2 = out[:, :, 3]
    rgb2 = out[:, :, :3].astype(np.float32)
    new_a = a2.astype(np.float32)
    wet_tint = np.array([34.0, 48.0, 50.0], dtype=np.float32)  # cool wet tarred oak / sea-algae tone
    for x in range(w):
        col_ys = np.where(a2[:, x] > 20)[0]
        if len(col_ys) == 0:
            continue
        bot = int(col_ys[-1])
        # Skip columns whose bottom is still high up (e.g., bowsprit tip)
        if bot < y_max - 62:
            continue
        for dy in range(0, 16):
            y = bot - dy
            if y < 0 or a2[y, x] <= 20:
                continue
            # Darken smoothly toward wet waterline over 15px
            wet_t = max(0.0, 1.0 - dy / 15.0) ** 1.65 * 0.62
            rgb2[y, x] = rgb2[y, x] * (1.0 - wet_t) + wet_tint * wet_t
            # Softly feather lowest 5px alpha so hull sinks naturally into water
            if dy < 5:
                fade = (dy + 0.6) / 5.6
                new_a[y, x] *= fade

    out[:, :, :3] = np.clip(rgb2, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(new_a, 0, 255).astype(np.uint8)
    return out


def main() -> None:
    alb = Image.open(SHEETS / "sea_ships.png").convert("RGBA")
    nrm = Image.open(SHEETS / "sea_ships_nrm.png").convert("RGBA")
    arr = np.array(alb, dtype=np.uint8)
    narr = np.array(nrm, dtype=np.uint8)

    # Save before preview of r1c1
    before_c1 = Image.new("RGBA", (CELL, CELL), (46, 82, 108, 255))
    before_c1.alpha_composite(Image.fromarray(arr[CELL:2*CELL, CELL:2*CELL], "RGBA"))

    out_arr = np.zeros_like(arr)
    for r in range(4):
        for c in range(16):
            sl = (slice(r * CELL, (r + 1) * CELL), slice(c * CELL, (c + 1) * CELL))
            fixed = process_cell(arr[sl])
            out_arr[sl] = fixed
            # Sync normal map alpha to cleaned albedo alpha
            narr[sl[0], sl[1], 3] = fixed[:, :, 3]

    Image.fromarray(out_arr, "RGBA").save(SHEETS / "sea_ships.png")
    Image.fromarray(narr, "RGBA").save(SHEETS / "sea_ships_nrm.png")

    after_c1 = Image.new("RGBA", (CELL, CELL), (46, 82, 108, 255))
    after_c1.alpha_composite(Image.fromarray(out_arr[CELL:2*CELL, CELL:2*CELL], "RGBA"))

    cmp_img = Image.new("RGB", (CELL * 2 + 12, CELL), (20, 24, 28))
    cmp_img.paste(before_c1.convert("RGB"), (0, 0))
    cmp_img.paste(after_c1.convert("RGB"), (CELL + 12, 0))
    cmp_img.save(TOOLS / "check_ship_waterline_v2_cmp.png")
    print("Saved cleaned sea_ships.png, sea_ships_nrm.png, and tools/check_ship_waterline_v2_cmp.png")


if __name__ == "__main__":
    main()
