"""Pack all 8 hero/NPC v2 4-frame 4-dir walk cycles into chars.png (8x25, 1024x3200)."""
from collections import deque
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "web/assets/art/sheets"
MANIFEST = ROOT / "web/assets/art/manifest.json"
TOOLS = ROOT / "tools"

CELL = 128
COLS = 8
TOTAL_ROWS = 25
TARGET_H = 112
BASELINE_Y = 122  # exclusive bottom -> bottom pixel is y=121 (matches approved Joao rows 9-10)

# Row 0 (Joao) rows 9-10 are preserved directly from current chars.png.
NEW_CHARS = [
    (1, "out_3d_r1_catalina_fr4_v2_raw.png", "out_3d_r1_catalina_rr4_v2_raw.png"),
    (2, "out_3d_r2_admiral_fr4_v2_raw.png", "out_3d_r2_admiral_rr4_v2_raw.png"),
    (3, "out_3d_r3_blonde_fr4_v2_raw.png", "out_3d_r3_blonde_rr4_v2_raw.png"),
    (4, "out_3d_r4_boy_fr4_v2_raw.png", "out_3d_r4_boy_rr4_v2_raw.png"),
    (5, "out_3d_r5_turban_fr4_v2_raw.png", "out_3d_r5_turban_rr4_v2_raw.png"),
    (6, "out_3d_r6_bonnet_fr4_v2_raw.png", "out_3d_r6_bonnet_rr4_v2_raw.png"),
    (7, "out_3d_r7_sailor_fr4_v2_raw.png", "out_3d_r7_sailor_rr4_v2_raw.png"),
]


def remove_white_bg_floodfill(im: Image.Image, thresh: int = 238, soft: int = 22) -> Image.Image:
    """Remove only border-connected near-white background, preserving interior whites/creams."""
    rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
    rgb = rgba[:, :, :3].astype(np.int16)
    h, w, _ = rgb.shape
    # Distance from pure white (max channel diff)
    dist = np.max(255 - rgb, axis=2)
    is_bg_cand = (rgb[:, :, 0] >= thresh) & (rgb[:, :, 1] >= thresh) & (rgb[:, :, 2] >= thresh) & (dist <= 255 - thresh + 4)

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        if is_bg_cand[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg_cand[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg_cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg_cand[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        if cy > 0 and not visited[cy - 1, cx] and is_bg_cand[cy - 1, cx]:
            visited[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and not visited[cy + 1, cx] and is_bg_cand[cy + 1, cx]:
            visited[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and not visited[cy, cx - 1] and is_bg_cand[cy, cx - 1]:
            visited[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and not visited[cy, cx + 1] and is_bg_cand[cy, cx + 1]:
            visited[cy, cx + 1] = True
            q.append((cy, cx + 1))

    alpha = rgba[:, :, 3].astype(np.float32)
    alpha[visited] = 0.0

    # Gentle 1-pixel anti-alias fringe softening adjacent to background
    bg_f = visited.astype(np.float32)
    dilated = np.zeros_like(visited)
    dilated[1:, :] |= visited[:-1, :]
    dilated[:-1, :] |= visited[1:, :]
    dilated[:, 1:] |= visited[:, :-1]
    dilated[:, :-1] |= visited[:, 1:]
    fringe = dilated & (~visited)
    # Luminance-based alpha fade for very bright white fringe pixels
    lum = (rgb[:, :, 0] * 0.299 + rgb[:, :, 1] * 0.587 + rgb[:, :, 2] * 0.114)
    fade = np.clip((252.0 - lum) / float(soft), 0.0, 1.0)
    alpha[fringe] = np.minimum(alpha[fringe], fade[fringe] * 255.0)
    # Un-premultiply fringe slightly away from white
    out_rgb = rgb.astype(np.float32)
    mask = fringe & (alpha > 10.0) & (alpha < 250.0)
    a_norm = np.maximum(alpha[mask] / 255.0, 0.15)[:, None]
    out_rgb[mask] = np.clip((out_rgb[mask] - 255.0 * (1.0 - a_norm)) / a_norm, 0.0, 255.0)

    rgba[:, :, :3] = out_rgb.astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def extract_quadrants(path: Path) -> list[Image.Image]:
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    hw, hh = w // 2, h // 2
    boxes = [
        (0, 0, hw, hh),      # TL
        (hw, 0, w, hh),      # TR
        (0, hh, hw, h),      # BL
        (hw, hh, w, h),      # BR
    ]
    out = []
    for box in boxes:
        q = remove_white_bg_floodfill(im.crop(box))
        out.append(fit_cell(q))
    return out


def fit_cell(q: Image.Image) -> Image.Image:
    arr = np.array(q)
    ys, xs = np.where(arr[:, :, 3] > 24)
    if len(ys) == 0:
        raise RuntimeError("Empty quadrant after background removal!")
    crop = q.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    cw, ch = crop.size
    scale = TARGET_H / float(ch)
    nw = max(1, int(round(cw * scale)))
    nh = TARGET_H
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


def cell_normal(cell: Image.Image, strength: float = 1.6) -> Image.Image:
    arr = np.array(cell, dtype=np.float32)
    alpha = arr[:, :, 3] / 255.0
    lum = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114) / 255.0
    hmap = lum * 0.65 + alpha * 0.35
    gx = np.zeros_like(hmap)
    gy = np.zeros_like(hmap)
    gx[:, 1:-1] = (hmap[:, 2:] - hmap[:, :-2]) * 0.5
    gy[1:-1, :] = (hmap[2:, :] - hmap[:-2, :]) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx /= norm
    ny /= norm
    nz /= norm
    out = np.zeros((CELL, CELL, 4), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 3] = arr[:, :, 3].astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def main() -> None:
    orig_alb = Image.open(SHEETS / "chars.png").convert("RGBA")
    orig_nrm = Image.open(SHEETS / "chars_nrm.png").convert("RGBA")
    assert orig_alb.size[0] == COLS * CELL and orig_alb.size[1] >= 11 * CELL, f"Unexpected chars.png size: {orig_alb.size}"
    orig_alb = orig_alb.crop((0, 0, COLS * CELL, 11 * CELL))
    orig_nrm = orig_nrm.crop((0, 0, COLS * CELL, 11 * CELL))

    out_alb = Image.new("RGBA", (COLS * CELL, TOTAL_ROWS * CELL), (0, 0, 0, 0))
    out_nrm = Image.new("RGBA", (COLS * CELL, TOTAL_ROWS * CELL), (0, 0, 0, 0))
    # Keep rows 0..10 (original rows 0..8 + live-approved Joao v2 rows 9..10) intact.
    out_alb.paste(orig_alb, (0, 0))
    out_nrm.paste(orig_nrm, (0, 0))

    for char_row, fr_name, rr_name in NEW_CHARS:
        fr_cells = extract_quadrants(TOOLS / fr_name)
        rr_cells = extract_quadrants(TOOLS / rr_name)
        # hDir mapping: 0=up-right(↗), 1=down-right(↘), 2=down-left(↙ flip ↘), 3=up-left(↖ flip ↗)
        row_a = rr_cells + fr_cells
        row_b = [c.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for c in fr_cells] + [
            c.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for c in rr_cells
        ]
        base_y_row = 9 + char_row * 2
        for c_idx, cell in enumerate(row_a):
            out_alb.paste(cell, (c_idx * CELL, base_y_row * CELL))
            out_nrm.paste(cell_normal(cell), (c_idx * CELL, base_y_row * CELL))
        for c_idx, cell in enumerate(row_b):
            out_alb.paste(cell, (c_idx * CELL, (base_y_row + 1) * CELL))
            out_nrm.paste(cell_normal(cell), (c_idx * CELL, (base_y_row + 1) * CELL))
        print(f"Packed char row {char_row} -> atlas rows {base_y_row}..{base_y_row + 1}")

    out_alb.save(SHEETS / "chars.png")
    out_nrm.save(SHEETS / "chars_nrm.png")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["sheets"]["chars"] = {
        "path": "sheets/chars.png",
        "w": 256,
        "h": TOTAL_ROWS * 32,
        "tileW": 32,
        "tileH": 32,
        "cols": COLS,
        "rows": TOTAL_ROWS,
        "count": COLS * TOTAL_ROWS,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Visual QA strip for rows 9..24 (all 8 characters, 16 rows) on dark slate bg with red y=122 lines
    qa_w = COLS * CELL
    qa_h = 16 * CELL
    qa = Image.new("RGBA", (qa_w, qa_h), (48, 54, 62, 255))
    qa.alpha_composite(out_alb.crop((0, 9 * CELL, qa_w, TOTAL_ROWS * CELL)), (0, 0))
    draw = ImageDraw.Draw(qa)
    for r in range(16):
        by = r * CELL + BASELINE_Y
        draw.line((0, by, qa_w, by), fill=(255, 64, 64, 220), width=1)
    # Save at 1x -> wait, 1024x2048 is crisp and readable in read_file
    qa.convert("RGB").save(TOOLS / "check_chars_all8_v2_grounded.png")
    print(f"Saved chars.png {out_alb.size}, chars_nrm.png {out_nrm.size}, manifest updated, QA saved.")


if __name__ == "__main__":
    main()
