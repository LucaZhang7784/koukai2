import os
from PIL import Image, ImageDraw

REPO_ROOT = r"D:\ProcessCenter\REA\.REA_Projects\KouKai\koukai2-remaster"
ASSETS = os.path.join(REPO_ROOT, "web", "assets")

SHEETS = [
    (os.path.join(REPO_ROOT, "tools", "out_moontown_ships_sheet_a.png"), list(range(0, 9))),
    (os.path.join(REPO_ROOT, "tools", "out_moontown_ships_sheet_b.png"), list(range(9, 18))),
    (os.path.join(REPO_ROOT, "tools", "out_moontown_ships_sheet_c.png"), list(range(18, 26))),
]


def main() -> None:
    thumbs = []
    for path, indices in SHEETS:
        sheet = Image.open(path).convert("RGB")
        sw, sh = sheet.size
        cw = sw / 3.0
        ch = sh / 3.0
        for slot, ship_idx in enumerate(indices):
            r, c = divmod(slot, 3)
            x0 = int(round(c * cw))
            x1 = int(round((c + 1) * cw))
            y0 = int(round(r * ch))
            y1 = int(round((r + 1) * ch))
            tile = sheet.crop((x0, y0, x1, y1)).resize((512, 384), Image.LANCZOS)

            # Remove tiny neighbor pennant tips peeking at the very bottom edge of Sheet B row 1 (ship_12, 13, 14)
            if ship_idx in (12, 13, 14):
                bg = tile.getpixel((8, 376))
                draw_t = ImageDraw.Draw(tile)
                draw_t.rectangle([0, 372, 512, 384], fill=bg)
            # Remove matching tiny sliver at top edge of ship_15, 16, 17 if any
            if ship_idx in (15, 16, 17):
                bg = tile.getpixel((8, 12))
                draw_t = ImageDraw.Draw(tile)
                draw_t.rectangle([0, 0, 512, 10], fill=bg)

            if ship_idx == 25:
                out_path = os.path.join(ASSETS, "art", "gaiden", "ships", "ship_25.png")
                tile.convert("RGBA").save(out_path)
            else:
                out_path = os.path.join(ASSETS, "art", "ships", f"ship_{ship_idx:02d}.png")
                tile.save(out_path)
            thumbs.append((f"ship_{ship_idx:02d}.png", tile))
            print(f"Saved {out_path} ({tile.size})")

    # Build 6x5 overview contact sheet
    cols, tw, th = 6, 224, 186
    rows = (len(thumbs) + cols - 1) // cols
    prev = Image.new("RGB", (cols * tw + 16, rows * th + 36), (239, 227, 202))
    draw = ImageDraw.Draw(prev)
    draw.text((12, 8), "Stage 4 v2 — All 26 MOONTOWN Ship Portraits (CODEX imagegen)", fill=(59, 46, 37))
    for i, (label, im) in enumerate(thumbs):
        r, c = divmod(i, cols)
        ox = 8 + c * tw
        oy = 28 + r * th
        prev.paste(im.resize((tw - 10, th - 26), Image.LANCZOS), (ox + 5, oy + 2))
        draw.text((ox + 6, oy + th - 20), label, fill=(59, 46, 37))
    prev_path = os.path.join(REPO_ROOT, "tools", "out_stage4_ships_moontown_v2_preview.png")
    prev.save(prev_path)
    print(f"Saved overview: {prev_path}")


if __name__ == "__main__":
    main()
