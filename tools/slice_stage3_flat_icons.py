import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"
UI_DIR = os.path.join(REPO_ROOT, "web", "assets", "art", "ui")
ARTIFACT_DIR = r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d"

SHEETS = [
    (
        os.path.join(ARTIFACT_DIR, "koukai_facility_icons_sheet_1798019849071.jpg"),
        4,
        3,
        [
            "facility_00", "facility_01", "facility_02", "facility_03",
            "facility_04", "facility_05", "facility_06", "facility_07",
            "facility_08", "facility_09", "facility_10", "facility_11",
        ],
    ),
    (
        os.path.join(ARTIFACT_DIR, "koukai_ui_icons_sheet_1798019991660.jpg"),
        5,
        3,
        [
            "bt_bag", "bt_info", "bt_manage", "bt_map", "bt_survey",
            "tb_book", "tb_fleet", "tb_fullscreen", "tb_home", "tb_music",
            "tb_pause", "tb_save", "tb_settings", "tb_sfx", None,
        ],
    ),
    (
        os.path.join(ARTIFACT_DIR, "koukai_ui_action_icons_sheet_v3_1798019930294.jpg"),
        5,
        3,
        [
            "cmd_attack", "cmd_info", "cmd_items", "cmd_move", "cmd_retreat",
            "cmd_stop", "sea_battle", "sea_delegate", "sea_negotiate", "sea_scout",
            "sea_stop", "duel_crest", "duel_shield", "duel_sword", None,
        ],
    ),
]


# Icons whose enclosed pure-white (#FFFFFF) areas are transparent cutouts rather than painted fills
CLEAR_INTERIOR_WHITE_ICONS = {
    "bt_manage",
    "bt_survey",
    "cmd_move",
    "facility_00",
    "facility_02",
    "facility_07",
    "sea_delegate",
    "tb_settings",
    "cmd_attack",
    "cmd_stop",
    "sea_battle",
    "duel_crest",
}


def remove_outer_white_bg(rgb: np.ndarray, bg_thresh: int = 238, soft_thresh: int = 205, clear_interior: bool = False) -> np.ndarray:
    """Flood-fill near-white background from the cell border so interior cream/white fills stay opaque."""
    h, w, _ = rgb.shape
    lum = rgb.astype(np.float32).min(axis=2)
    sat = rgb.astype(np.float32).max(axis=2) - lum
    is_bg_candidate = (lum >= bg_thresh) & (sat <= 22)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg_candidate[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg_candidate[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg_candidate[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg_candidate[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_candidate[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    if clear_interior:
        # Clear pure neutral white pockets (cutouts inside gear, wheel spokes, abacus, scale, key, etc.)
        visited |= (lum >= 244) & (sat <= 12)

    alpha = np.where(visited, 0, 255).astype(np.uint8)

    # Anti-alias 1-2px fringe directly adjacent to background so white JPEG halos disappear cleanly
    rgba = np.dstack([rgb, alpha]).astype(np.float32)
    bg_dilated = visited.copy()
    bg_dilated[:-1, :] |= visited[1:, :]
    bg_dilated[1:, :] |= visited[:-1, :]
    bg_dilated[:, :-1] |= visited[:, 1:]
    bg_dilated[:, 1:] |= visited[:, :-1]
    fringe = bg_dilated & (~visited) & (lum >= soft_thresh) & (sat <= 35)
    t = np.clip((bg_thresh - lum[fringe]) / float(bg_thresh - soft_thresh), 0.0, 1.0)
    rgba[fringe, 3] = t * 255.0
    # Darken pale fringe RGB slightly toward sepia ink #3B2E25 so no bright white rim shows on dark UI
    ink = np.array([59.0, 46.0, 37.0], dtype=np.float32)
    rgba[fringe, :3] = rgba[fringe, :3] * t[:, None] + ink[None, :] * (1.0 - t[:, None])

    return np.clip(rgba, 0, 255).astype(np.uint8)


def crop_and_pad_rgba(rgba: np.ndarray, size: int = 128, inner_max: int = 112) -> Image.Image:
    im = Image.fromarray(rgba, mode="RGBA")
    arr = np.array(im)
    ys, xs = np.where(arr[:, :, 3] > 24)
    if len(xs) == 0:
        raise ValueError("Empty icon after background removal")
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    cropped = im.crop((x0, y0, x1, y1))

    cw, ch = cropped.size
    scale = min(inner_max / float(cw), inner_max / float(ch))
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.LANCZOS)

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(resized, ((size - nw) // 2, (size - nh) // 2))
    return canvas


def apply_moontown_shading(rgba: np.ndarray, paper_tile: np.ndarray) -> np.ndarray:
    """Add restrained MOONTOWN directional shading (upper-left warm light, lower-right sepia shade)
    and faint cotton-paper pigment variation inside the opaque fill — keeping silhouettes crisp and simple."""
    out = rgba.astype(np.float32).copy()
    h, w, _ = out.shape
    a = out[:, :, 3] > 24
    if not np.any(a):
        return rgba

    # Only shade painted fill interiors, NOT the dark #3B2E25 sepia ink outlines
    rgb = out[:, :, :3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    fill_mask = a & (lum > 78.0)

    # Bounding box of icon in cell coordinates for consistent upper-left -> lower-right light angle
    ys, xs = np.where(a)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    span_y = max(1.0, float(y1 - y0))
    span_x = max(1.0, float(x1 - x0))

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = (yy - y0) / span_y  # 0 top -> 1 bottom
    nx = (xx - x0) / span_x  # 0 left -> 1 right
    # Directional light coordinate: 0 upper-left, 1 lower-right
    diag = np.clip(0.55 * nx + 0.45 * ny, 0.0, 1.0)

    # Compute local interior shading near the right/bottom silhouette edges (resembles cast/form shadow)
    # Shift the alpha mask slightly up-left to detect pixels on the lower-right side of any shape
    shift_px = max(2, int(round(min(span_x, span_y) * 0.055)))
    # If a pixel's right/bottom neighbor (shifted +dx, +dy) is transparent OR dark outline, it sits in lower-right shade
    padded_bg = np.pad(~fill_mask, shift_px, mode="constant", constant_values=True)
    # Distance-like soft edge check over 2 offsets along lower-right vector
    edge_shade = np.zeros((h, w), dtype=np.float32)
    for frac, wt in ((0.5, 0.45), (1.0, 0.55)):
        d = max(1, int(round(shift_px * frac)))
        nb_br = padded_bg[shift_px + d : shift_px + d + h, shift_px + d : shift_px + d + w]
        nb_b = padded_bg[shift_px + d : shift_px + d + h, shift_px : shift_px + w]
        nb_r = padded_bg[shift_px : shift_px + h, shift_px + d : shift_px + d + w]
        edge_shade += wt * (0.45 * nb_br + 0.30 * nb_b + 0.25 * nb_r)

    # Combine soft directional gradient + crisp lower-right form shadow band (2-tone watercolor feel)
    shade_amount = np.clip(
        0.22 * np.clip((diag - 0.32) / 0.68, 0.0, 1.0)
        + 0.24 * edge_shade * (0.45 + 0.55 * diag),
        0.0,
        0.38,
    )

    # Subtle upper-left warm highlight (keeps icons from looking muddy)
    hi_amount = np.clip(0.08 * np.clip((0.40 - diag) / 0.40, 0.0, 1.0), 0.0, 0.08)

    # Warm sepia shadow multiply target (aligned with moontown_world_sample.png)
    shadow_tint = np.array([0.62, 0.51, 0.41], dtype=np.float32)
    warm_cream = np.array([250.0, 240.0, 218.0], dtype=np.float32)

    # Subtle cotton paper grain tiled inside fills
    ph, pw = paper_tile.shape[:2]
    py = np.arange(h) % ph
    px = np.arange(w) % pw
    grain = paper_tile[np.ix_(py, px)]  # centered around 1.0, small amplitude

    shaded_rgb = rgb.copy()
    m = fill_mask
    s = shade_amount[m, None]
    hl = hi_amount[m, None]
    g = grain[m, None]

    c = shaded_rgb[m]
    c = c * (1.0 - hl) + warm_cream[None, :] * hl
    c = c * (1.0 - s) + (c * shadow_tint[None, :]) * s
    c = c * g
    shaded_rgb[m] = np.clip(c, 0.0, 255.0)

    out[:, :, :3] = shaded_rgb
    return np.clip(out, 0, 255).astype(np.uint8)


def load_paper_grain() -> np.ndarray:
    p = os.path.join(UI_DIR, "title_paper_tex.png")
    if os.path.exists(p):
        arr = np.array(Image.open(p).convert("L"), dtype=np.float32)
        arr = (arr - arr.mean()) / max(1.0, arr.std())
        return np.clip(1.0 + arr * 0.025, 0.94, 1.06)
    return np.ones((64, 64), dtype=np.float32)


def main() -> None:
    paper_grain = load_paper_grain()
    saved = []
    for path, cols, rows, names in SHEETS:
        sheet = Image.open(path).convert("RGB")
        sw, sh = sheet.size
        cell_w = sw / float(cols)
        cell_h = sh / float(rows)
        for idx, name in enumerate(names):
            if name is None:
                continue
            r, c = divmod(idx, cols)
            x0 = int(round(c * cell_w))
            x1 = int(round((c + 1) * cell_w))
            y0 = int(round(r * cell_h))
            y1 = int(round((r + 1) * cell_h))
            cell = np.array(sheet.crop((x0, y0, x1, y1)))
            rgba = remove_outer_white_bg(cell, clear_interior=(name in CLEAR_INTERIOR_WHITE_ICONS))
            rgba = apply_moontown_shading(rgba, paper_grain)
            out = crop_and_pad_rgba(rgba, size=128, inner_max=112)
            out_path = os.path.join(UI_DIR, f"{name}.png")
            out.save(out_path)
            saved.append(name)
            print(f"Saved {name}.png (from cell r={r}, c={c})")

    # Build combined contact sheet of all 53 non-title UI icons (64px + 22px real-size preview)
    all_names = sorted(
        f[:-4] for f in os.listdir(UI_DIR)
        if f.endswith(".png") and not f.startswith("title_")
    )
    grid_cols = 9
    grid_rows = (len(all_names) + grid_cols - 1) // grid_cols
    cw, ch = 112, 132
    preview = Image.new("RGBA", (grid_cols * cw + 20, grid_rows * ch + 40), (239, 227, 202, 255))
    draw = ImageDraw.Draw(preview)
    draw.text((12, 8), f"Stage 3 Flat MOONTOWN UI Icons ({len(all_names)} total, 64px + 22px check)", fill=(59, 46, 37, 255))
    for i, name in enumerate(all_names):
        r, c = divmod(i, grid_cols)
        ox = 10 + c * cw
        oy = 30 + r * ch
        draw.rectangle([ox + 4, oy + 4, ox + cw - 4, oy + ch - 4], outline=(196, 178, 148, 255))
        im = Image.open(os.path.join(UI_DIR, f"{name}.png")).convert("RGBA")
        big = im.copy()
        big.thumbnail((68, 68), Image.LANCZOS)
        preview.alpha_composite(big, (ox + (cw - big.width) // 2, oy + 10 + (68 - big.height) // 2))
        sml = im.copy()
        sml.thumbnail((22, 22), Image.LANCZOS)
        preview.alpha_composite(sml, (ox + (cw - sml.width) // 2, oy + 82 + (22 - sml.height) // 2))
        draw.text((ox + 8, oy + 108), name[:15], fill=(59, 46, 37, 255))

    preview_path = os.path.join(REPO_ROOT, "tools", "out_stage3_hud_icons_preview.png")
    preview.convert("RGB").save(preview_path)
    print(f"Total sliced: {len(saved)}. Preview saved to {preview_path}")


if __name__ == "__main__":
    main()
