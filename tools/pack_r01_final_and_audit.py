"""Repack R01-unified Rows 1-7 + new 2x2 R8 into chars.png and render honest 4x3 parchment audit."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import pack_all8_chars_v2 as p8

SHEETS = ROOT / "web/assets/art/sheets"
TOOLS = ROOT / "tools"
CELL = p8.CELL
BASELINE_Y = p8.BASELINE_Y


def fit_to_h(q: Image.Image, target_h: int) -> Image.Image:
    arr = np.array(q)
    ys, xs = np.where(arr[:, :, 3] > 24)
    if len(ys) == 0:
        raise RuntimeError("Empty quadrant!")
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


def clear_guard_spear_white(q: Image.Image) -> Image.Image:
    arr = np.array(q, dtype=np.uint8)
    rgb = arr[:, :, :3].astype(np.int16)
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    h, w, _ = rgb.shape
    # Pure white enclosed pocket between spear shaft and cheek/hat (left side of head)
    mask = (arr[:, :, 3] > 0) & (rgb[:, :, 0] >= 244) & (rgb[:, :, 1] >= 244) & (rgb[:, :, 2] >= 244) & (chroma <= 8)
    reg = np.zeros_like(mask)
    reg[int(h * 0.22):int(h * 0.56), int(w * 0.20):int(w * 0.48)] = True
    arr[mask & reg, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def main() -> None:
    # 1. Repack Rows 1..7 (keeps R0 Joao rows 9..10 untouched)
    p8.main()

    # 2. Pack new 2x2 R8 Pair A (Greeter, Dog) and Pair B (Guard, Sage)
    alb = Image.open(SHEETS / "chars.png").convert("RGBA")
    nrm = Image.open(SHEETS / "chars_nrm.png").convert("RGBA")

    pair_a = Image.open(TOOLS / "out_3d_r8_pairA_r01_2x2_raw.png").convert("RGBA")
    wa, ha = pair_a.size
    hwa, hha = wa // 2, ha // 2
    specs_a = [
        (0, (0, 0, hwa, hha), 112),
        (1, (hwa, 0, wa, hha), 112),
        (2, (0, hha, hwa, ha), 86),
        (3, (hwa, hha, wa, ha), 86),
    ]
    for col_idx, box, th in specs_a:
        q = p8.remove_white_bg_floodfill(pair_a.crop(box))
        cell = fit_to_h(q, th)
        alb.paste(cell, (col_idx * CELL, 8 * CELL))
        nrm.paste(p8.cell_normal(cell), (col_idx * CELL, 8 * CELL))

    pair_b = Image.open(TOOLS / "out_3d_r8_pairB_r01_2x2_raw.png").convert("RGBA")
    wb, hb = pair_b.size
    hwb, hhb = wb // 2, hb // 2
    specs_b = [
        (4, (0, 0, hwb, hhb), 120, True),
        (5, (hwb, 0, wb, hhb), 120, True),
        (6, (0, hhb, hwb, hb), 106, False),
        (7, (hwb, hhb, wb, hb), 106, False),
    ]
    for col_idx, box, th, is_guard in specs_b:
        q = p8.remove_white_bg_floodfill(pair_b.crop(box))
        if is_guard:
            q = clear_guard_spear_white(q)
        cell = fit_to_h(q, th)
        alb.paste(cell, (col_idx * CELL, 8 * CELL))
        nrm.paste(p8.cell_normal(cell), (col_idx * CELL, 8 * CELL))

    alb.save(SHEETS / "chars.png")
    nrm.save(SHEETS / "chars_nrm.png")

    # 3. Honest 4x3 parchment audit of ALL 12 characters
    items = [
        ("R0 Joao (r9c4)", 4, 9),
        ("R1 Catalina (r11c4)", 4, 11),
        ("R2 Admiral (r13c4)", 4, 13),
        ("R3 Blonde (r15c4)", 4, 15),
        ("R4 Boy (r17c4)", 4, 17),
        ("R5 Turban (r19c4)", 4, 19),
        ("R6 Bonnet (r21c4)", 4, 21),
        ("R7 Sailor (r23c4)", 4, 23),
        ("R8 Greeter (r8c1)", 1, 8),
        ("R8 Dog (r8c2)", 2, 8),
        ("R8 Guard (r8c4)", 4, 8),
        ("R8 Sage (r8c6)", 6, 8),
    ]
    COLS, ROWS = 4, 3
    pad = 18
    W, H = COLS * (CELL + pad) + pad, ROWS * (CELL + pad + 18) + pad
    canvas = Image.new("RGBA", (W, H), (235, 228, 212, 255))
    draw = ImageDraw.Draw(canvas)
    for idx, (label, c, r) in enumerate(items):
        gx, gy = idx % COLS, idx // COLS
        x = pad + gx * (CELL + pad)
        y = pad + gy * (CELL + pad + 18)
        cell = alb.crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL))
        draw.rectangle((x, y, x + CELL, y + CELL), outline=(180, 168, 148, 255))
        canvas.alpha_composite(cell, (x, y))
        draw.text((x + 4, y + CELL + 2), label, fill=(50, 40, 30, 255))
    canvas.convert("RGB").save(TOOLS / "audit_all12_chars_parchment_r01.png")
    print("Done! Saved chars.png, chars_nrm.png, and tools/audit_all12_chars_parchment_r01.png")


if __name__ == "__main__":
    main()
