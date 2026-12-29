import os
import subprocess
import io
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"
ASSETS = os.path.join(REPO_ROOT, "web", "assets")
PAPER_PATH = os.path.join(ASSETS, "art", "ui", "title_paper_tex.png")
INK = np.array([59.0, 46.0, 37.0], dtype=np.float32)       # #3B2E25
CREAM = np.array([239.0, 227.0, 202.0], dtype=np.float32)  # #EFE3CA


def load_head_image(rel_path: str) -> Image.Image:
    """Always read original source from HEAD so re-runs are 100% idempotent."""
    git_path = "web/assets/" + rel_path.replace("\\", "/")
    raw = subprocess.check_output(["git", "show", f"HEAD:{git_path}"], cwd=REPO_ROOT)
    return Image.open(io.BytesIO(raw))


def load_paper_tile() -> np.ndarray:
    arr = np.array(Image.open(PAPER_PATH).convert("L"), dtype=np.float32)
    arr = (arr - arr.mean()) / max(1.0, arr.std())
    return np.clip(1.0 + arr * 0.022, 0.94, 1.06)


def tile_grain(paper: np.ndarray, h: int, w: int) -> np.ndarray:
    ph, pw = paper.shape
    return paper[np.ix_(np.arange(h) % ph, np.arange(w) % pw)]


def rgb_to_hsv(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r, g, b = rgb[:, :, 0] / 255.0, rgb[:, :, 1] / 255.0, rgb[:, :, 2] / 255.0
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin
    h = np.zeros_like(cmax)
    mask = delta > 1e-6
    rm = mask & (cmax == r)
    gm = mask & (cmax == g)
    bm = mask & (cmax == b)
    h[rm] = ((g[rm] - b[rm]) / delta[rm]) % 6.0
    h[gm] = ((b[gm] - r[gm]) / delta[gm]) + 2.0
    h[bm] = ((r[bm] - g[bm]) / delta[bm]) + 4.0
    h = h / 6.0  # [0, 1)
    s = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    return h, s, cmax


def hsv_to_rgb(h: np.ndarray, s: np.ndarray, v: np.ndarray) -> np.ndarray:
    h6 = (h % 1.0) * 6.0
    i = np.floor(h6).astype(np.int32) % 6
    f = h6 - np.floor(h6)
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=2) * 255.0


def moontown_palette_shift(rgb: np.ndarray, desat: float = 0.72, glaze: float = 0.08,
                           blue_to_teal: float = 0.55, sky_soften: float = 0.0) -> np.ndarray:
    """Shift loud RGB game palettes into muted 16th-century MOONTOWN watercolor pigments."""
    h, s, v = rgb_to_hsv(rgb.astype(np.float32))

    # Electric blues (0.50..0.72) -> muted slate-teal (~0.555)
    blue_w = np.clip(1.0 - np.abs(h - 0.59) / 0.14, 0.0, 1.0) * np.clip(s * 2.5, 0.0, 1.0)
    h = h * (1.0 - blue_w * blue_to_teal) + 0.555 * (blue_w * blue_to_teal)
    s = s * (1.0 - blue_w * 0.34)
    v = v * (1.0 - blue_w * 0.16)

    # Optional sky softening on bright high-value blues (for ship portrait backgrounds)
    if sky_soften > 0.0:
        sky_w = blue_w * np.clip((v - 0.58) / 0.25, 0.0, 1.0)
        s = s * (1.0 - sky_w * 0.48 * sky_soften)
        # Warm parchment tint in bright sky
        h = h * (1.0 - sky_w * 0.20 * sky_soften) + 0.12 * (sky_w * 0.20 * sky_soften)

    # Bright greens (0.22..0.44) -> muted olive-moss (~0.20)
    green_w = np.clip(1.0 - np.abs(h - 0.31) / 0.12, 0.0, 1.0) * np.clip(s * 2.2, 0.0, 1.0)
    h = h * (1.0 - green_w * 0.62) + 0.205 * (green_w * 0.62)
    s = s * (1.0 - green_w * 0.36)
    v = v * (1.0 - green_w * 0.08)

    # Loud orange/yellow timber & sand (0.06..0.15) -> warm muted cedar/walnut & ochre
    warm_w = np.clip(1.0 - np.abs(h - 0.095) / 0.055, 0.0, 1.0) * np.clip((s - 0.30) / 0.40, 0.0, 1.0)
    s = s * (1.0 - warm_w * 0.34)
    v = v * (1.0 - warm_w * 0.10)

    # Bright reds -> antique terracotta (~0.025)
    red_mask = ((h < 0.06) | (h > 0.93))
    red_w = np.where(red_mask, 1.0, 0.0) * np.clip((s - 0.35) / 0.35, 0.0, 1.0)
    s = s * (1.0 - red_w * 0.28)
    v = v * (1.0 - red_w * 0.14)

    # Gentle overall desaturation + warm cotton-paper glaze
    s = np.clip(s * desat, 0.0, 1.0)
    out = hsv_to_rgb(h, s, np.clip(v, 0.0, 1.0))
    out = out * (1.0 - glaze) + CREAM[None, None, :] * glaze
    return np.clip(out, 0.0, 255.0)


def sobel_edges(rgb: np.ndarray) -> np.ndarray:
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    p = np.pad(lum, 1, mode="edge")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    )
    gy = (
        -p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
    )
    return np.sqrt(gx * gx + gy * gy)


def add_alpha_contour(rgba: np.ndarray, ink_opacity: float = 0.88) -> np.ndarray:
    """Add crisp ~1px outer sepia contour directly inside the silhouette edge (no bleed outside alpha)."""
    out = rgba.copy()
    a = out[:, :, 3] > 28
    # Interior border pixels: opaque pixel adjacent to transparent pixel
    eroded = a.copy()
    eroded[0, :] = False
    eroded[-1, :] = False
    eroded[:, 0] = False
    eroded[:, -1] = False
    eroded[1:-1, 1:-1] &= a[:-2, 1:-1] & a[2:, 1:-1] & a[1:-1, :-2] & a[1:-1, 2:]
    border = a & (~eroded)
    out[border, :3] = out[border, :3] * (1.0 - ink_opacity) + INK[None, :] * ink_opacity
    return out


def apply_ink_creases(rgb: np.ndarray, thresh: float = 55.0, span: float = 110.0,
                      strength: float = 0.58, mask: np.ndarray | None = None) -> np.ndarray:
    mag = sobel_edges(rgb)
    w = np.clip((mag - thresh) / span, 0.0, 1.0) * strength
    if mask is not None:
        w = w * mask
    out = rgb * (1.0 - w[:, :, None]) + INK[None, None, :] * w[:, :, None]
    return np.clip(out, 0.0, 255.0)


def mild_sharpen(rgb: np.ndarray) -> np.ndarray:
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    im = im.filter(ImageFilter.UnsharpMask(radius=0.7, percent=125, threshold=3))
    return np.array(im, dtype=np.float32)


def process_sea_ships(paper: np.ndarray) -> None:
    rel = "art/sheets/sea_ships.png"
    im = load_head_image(rel).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    h, w = alpha.shape

    # Rich chestnut-walnut hulls, antique terracotta crosses/flags, sage-olive NPC flags (match moontown_world_sample.png)
    hv, sv, vv = rgb_to_hsv(rgb)

    # Wood hulls (warm orange/brown tones): deepen value & shift subtly richer toward chestnut/sienna
    warm_w = np.clip(1.0 - np.abs(hv - 0.088) / 0.055, 0.0, 1.0) * np.clip((sv - 0.30) / 0.35, 0.0, 1.0)
    hv = hv * (1.0 - warm_w * 0.14) + 0.068 * (warm_w * 0.14)
    sv = np.clip(sv * (1.0 - warm_w * 0.08), 0.0, 1.0)
    vv = vv * (1.0 - warm_w * 0.22)

    # Red crosses & flags -> rich antique terracotta (not dusty pink!)
    red_mask = ((hv < 0.055) | (hv > 0.93))
    red_w = np.where(red_mask, 1.0, 0.0) * np.clip((sv - 0.32) / 0.32, 0.0, 1.0)
    sv = np.clip(sv * (1.0 - red_w * 0.06), 0.0, 1.0)
    vv = vv * (1.0 - red_w * 0.22)

    # Green NPC flags -> deeper antique olive-forest
    green_w = np.clip(1.0 - np.abs(hv - 0.31) / 0.12, 0.0, 1.0) * np.clip(sv * 2.0, 0.0, 1.0)
    hv = hv * (1.0 - green_w * 0.55) + 0.215 * (green_w * 0.55)
    sv = np.clip(sv * (1.0 - green_w * 0.14), 0.0, 1.0)
    vv = vv * (1.0 - green_w * 0.22)

    # Gentle gamma deepening across sails/overall so ship reads rich and grounded against slate-teal harbor water
    vv = np.power(np.clip(vv, 0.0, 1.0), 1.09)
    sv = np.clip(sv * 0.94, 0.0, 1.0)
    rgb = hsv_to_rgb(hv, sv, vv)

    # Crisp subtle warm glaze only (no pale chalky wash)
    rgb = np.clip(rgb * 0.985 + CREAM[None, None, :] * 0.015, 0.0, 255.0)

    # Internal Sobel sepia ink lines for hull planks, sails, masts, stern windows
    opaque = (alpha > 40).astype(np.float32)
    rgb = apply_ink_creases(rgb, thresh=44.0, span=92.0, strength=0.70, mask=opaque)

    # Mild cotton paper grain
    g = tile_grain(paper, h, w)
    rgb = np.clip(rgb * g[:, :, None], 0.0, 255.0)
    rgb = mild_sharpen(rgb)

    out = np.dstack([rgb, alpha])
    out = add_alpha_contour(out, ink_opacity=0.92)
    # Force transparent pixels to pure 0 RGB
    out[alpha <= 4, :3] = 0
    out_im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGBA")
    out_im.save(os.path.join(ASSETS, rel))
    print(f"Saved {rel} ({out_im.size})")

    # Build quick preview of 8 representative frames (row 0 & row 2)
    prev = Image.new("RGBA", (4 * 256, 2 * 256), (48, 88, 112, 255))
    for i, c in enumerate([0, 2, 4, 6]):
        prev.alpha_composite(out_im.crop((c * 256, 0, (c + 1) * 256, 256)), (i * 256, 0))
        prev.alpha_composite(out_im.crop((c * 256, 512, (c + 1) * 256, 768)), (i * 256, 256))
    prev.convert("RGB").save(os.path.join(REPO_ROOT, "tools", "out_stage4_sea_ships_preview.png"))


def process_seachip(paper: np.ndarray) -> None:
    rel = "art/sheets/seachip.png"
    im = load_head_image(rel).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    h, w = alpha.shape

    # Match Stage 1C muted slate-teal ocean + olive-moss grass + warm ochre sand + linen snow
    rgb = moontown_palette_shift(rgb, desat=0.72, glaze=0.09, blue_to_teal=0.68)

    # Extra softening on bright harsh snow tiles so they sit nicely as antique linen snow
    hv, sv, vv = rgb_to_hsv(rgb)
    snow_w = np.clip((vv - 0.84) / 0.14, 0.0, 1.0) * np.clip(1.0 - sv / 0.16, 0.0, 1.0)
    rgb = rgb * (1.0 - snow_w[:, :, None] * 0.20) + CREAM[None, None, :] * (snow_w[:, :, None] * 0.20)

    # Tile-safe Sobel sepia ink: suppress edge ink on tile boundaries (64×64 tiles) to avoid grid seams
    mask = np.ones((h, w), dtype=np.float32)
    for y in range(0, h, 64):
        mask[max(0, y - 1):min(h, y + 2), :] = 0.0
    for x in range(0, w, 64):
        mask[:, max(0, x - 1):min(w, x + 2)] = 0.0
    # Stronger ink on bottom row mini port icons (y >= 448)
    strength_map = mask * 0.42
    strength_map[448:, :] = mask[448:, :] * 0.65
    rgb = apply_ink_creases(rgb, thresh=56.0, span=105.0, strength=1.0, mask=strength_map)

    g = tile_grain(paper, h, w)
    rgb = np.clip(rgb * g[:, :, None], 0.0, 255.0)

    out = np.dstack([rgb, alpha])
    out_im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGBA")
    out_im.save(os.path.join(ASSETS, rel))
    out_im.convert("RGB").save(os.path.join(REPO_ROOT, "tools", "out_stage4_seachip_preview.png"))
    print(f"Saved {rel} ({out_im.size})")


def process_worldmap(paper: np.ndarray) -> None:
    rel = "art/backgrounds/worldmap.png"
    im = load_head_image(rel).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    h, w = alpha.shape

    rgb = moontown_palette_shift(rgb, desat=0.68, glaze=0.10, blue_to_teal=0.72)
    rgb = apply_ink_creases(rgb, thresh=44.0, span=95.0, strength=0.52)
    g = tile_grain(paper, h, w)
    rgb = np.clip(rgb * g[:, :, None], 0.0, 255.0)
    rgb = mild_sharpen(rgb)

    out_im = Image.fromarray(np.clip(np.dstack([rgb, alpha]), 0, 255).astype(np.uint8), mode="RGBA")
    out_im.save(os.path.join(ASSETS, rel))
    out_im.convert("RGB").save(os.path.join(REPO_ROOT, "tools", "out_stage4_worldmap_preview.png"))
    print(f"Saved {rel} ({out_im.size})")


def process_ship_portraits(paper: np.ndarray) -> None:
    ships_dir = os.path.join(ASSETS, "art", "ships")
    gships_dir = os.path.join(ASSETS, "art", "gaiden", "ships")
    targets = [(f"art/ships/{f}", "RGB") for f in sorted(os.listdir(ships_dir)) if f.endswith(".png")]
    targets += [(f"art/gaiden/ships/{f}", "RGBA") for f in sorted(os.listdir(gships_dir)) if f.endswith(".png")]

    sample_imgs = []
    for rel, mode in targets:
        im = load_head_image(rel).convert("RGBA")
        arr = np.array(im, dtype=np.float32)
        rgb = arr[:, :, :3]
        alpha = arr[:, :, 3]
        h, w = alpha.shape

        rgb = moontown_palette_shift(rgb, desat=0.88, glaze=0.03, blue_to_teal=0.65, sky_soften=0.65)
        # Slightly deepen rich timber/sails so portraits match sea_ships.png
        hv, sv, vv = rgb_to_hsv(rgb)
        vv = np.power(np.clip(vv, 0.0, 1.0), 1.06)
        rgb = hsv_to_rgb(hv, sv, vv)
        rgb = apply_ink_creases(rgb, thresh=46.0, span=98.0, strength=0.54)
        g = tile_grain(paper, h, w)
        rgb = np.clip(rgb * g[:, :, None], 0.0, 255.0)
        rgb = mild_sharpen(rgb)

        out_path = os.path.join(ASSETS, rel)
        if mode == "RGBA":
            out_im = Image.fromarray(np.clip(np.dstack([rgb, alpha]), 0, 255).astype(np.uint8), mode="RGBA")
        else:
            out_im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
        out_im.save(out_path)
        if rel in ("art/ships/ship_00.png", "art/ships/ship_06.png", "art/ships/ship_10.png", "art/ships/ship_16.png", "art/ships/ship_22.png", "art/gaiden/ships/ship_25.png"):
            sample_imgs.append((os.path.basename(rel), out_im.convert("RGB")))

    # Contact sheet of 6 representative ship portraits
    cw, ch = 384, 288
    sheet = Image.new("RGB", (3 * cw + 20, 2 * ch + 40), (239, 227, 202))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 8), "Stage 4 MOONTOWN Ship Portraits Sample (6/26)", fill=(59, 46, 37))
    for i, (label, sim) in enumerate(sample_imgs):
        r, c = divmod(i, 3)
        x0 = 10 + c * cw
        y0 = 30 + r * ch
        thumb = sim.resize((cw - 12, ch - 24), Image.LANCZOS)
        sheet.paste(thumb, (x0 + 6, y0 + 2))
        draw.text((x0 + 8, y0 + ch - 20), label, fill=(59, 46, 37))
    sheet.save(os.path.join(REPO_ROOT, "tools", "out_stage4_ships_preview.png"))
    print(f"Saved {len(targets)} ship portraits + tools/out_stage4_ships_preview.png")


def main() -> None:
    paper = load_paper_tile()
    process_sea_ships(paper)
    process_seachip(paper)
    process_worldmap(paper)
    process_ship_portraits(paper)


if __name__ == "__main__":
    main()
