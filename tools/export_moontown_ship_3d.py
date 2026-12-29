"""Export the approved MOONTOWN 3D ship meshes & real textures from model_3d_ship_moontown.py
for direct rendering inside Three.js (web/src/renderer/stage_3d/).

Outputs into web/assets/art/3d/:
  - ship_oak.png         (real oak plank quadrant from tex_v5_bld0_moontown_2x2.png)
  - ship_sail_linen.png  (exact woven sail-linen gouache texture)
  - ship_sail_cross.png  (sail linen + Order-of-Christ red cross)
  - ship_caravel.json    (exact triangles, RGB, mat, double_sided, ink, sail_uv)
  - ship_carrack.json    (large carrack variant)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import model_3d_ship_moontown as m3d  # noqa: E402

OUT_DIR = ROOT / "web" / "assets" / "art" / "3d"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def export_textures() -> None:
    oak, sail, _paper = m3d._get_textures()
    Image.fromarray(np.clip(oak, 0, 255).astype(np.uint8), "RGB").save(OUT_DIR / "ship_oak.png")
    Image.fromarray(np.clip(sail, 0, 255).astype(np.uint8), "RGB").save(OUT_DIR / "ship_sail_linen.png")

    # Build matching mainsail texture with red Order-of-Christ cross
    cross_img = Image.fromarray(np.clip(sail, 0, 255).astype(np.uint8), "RGB").copy()
    d = ImageDraw.Draw(cross_img)
    col = (176, 82, 66)
    ink = (68, 52, 41)
    # Flared Maltese/Christ cross centered on sail
    poly = [
        (106, 42), (150, 42), (140, 108),
        (206, 98), (206, 150), (140, 140),
        (150, 214), (106, 214), (116, 140),
        (50, 150), (50, 98), (116, 108),
    ]
    d.polygon(poly, fill=col, outline=ink, width=4)
    cross_img.save(OUT_DIR / "ship_sail_cross.png")
    print("Exported ship_oak.png, ship_sail_linen.png, ship_sail_cross.png")


def export_mesh(filename: str, is_large: bool, is_hero: bool) -> None:
    mesh = m3d.build_ship_mesh(is_large=is_large, is_hero=is_hero)
    # Model coordinates: Z-up, bow along +X or -Y? Check bbox to normalize cleanly.
    all_v = np.concatenate([t.v for t in mesh.tris], axis=0)
    vmin = all_v.min(axis=0)
    vmax = all_v.max(axis=0)
    print(f"{filename}: {len(mesh.tris)} tris | raw bbox min={np.round(vmin,2)} max={np.round(vmax,2)}")

    # Map model Z-up (x, y, z) -> Three.js Y-up (x, z, -y)
    # Then scale so length ~ 2.4 units in Three.js
    raw_len = float(max(vmax[0] - vmin[0], vmax[1] - vmin[1], 1e-3))
    scale = (3.0 if is_large else 2.55) / raw_len

    # Separate buckets by material: wood, sail, sail_cross, flat
    buckets: dict[str, dict[str, list]] = {
        "wood": {"pos": [], "col": [], "uv": []},
        "sail": {"pos": [], "col": [], "uv": []},
        "sail_cross": {"pos": [], "col": [], "uv": []},
        "flat": {"pos": [], "col": [], "uv": []},
    }
    for tri in mesh.tris:
        mat = tri.mat
        cr_i, cg_i, cb_i = float(tri.color[0]), float(tri.color[1]), float(tri.color[2])
        looks_like_sail = (cr_i > 192 and cg_i > 178 and cb_i > 145)
        if tri.is_sail and tri.sail_uv is not None:
            mat = "sail_cross"
        elif tri.is_sail or mat == "sail" or looks_like_sail:
            mat = "sail"
        elif mat not in ("wood", "sail", "flat"):
            mat = "flat"

        b = buckets[mat]
        cr, cg, cb = float(tri.color[0]) / 255.0, float(tri.color[1]) / 255.0, float(tri.color[2]) / 255.0
        for vi in range(3):
            x, y, z = float(tri.v[vi, 0]), float(tri.v[vi, 1]), float(tri.v[vi, 2])
            # Convert Z-up -> Y-up, scale nicely
            tx, ty, tz = x * scale, z * scale, -y * scale
            b["pos"].extend([round(tx, 4), round(ty, 4), round(tz, 4)])
            b["col"].extend([round(cr, 3), round(cg, 3), round(cb, 3)])
            if tri.sail_uv is not None:
                u, v = float(tri.sail_uv[vi, 0]), 1.0 - float(tri.sail_uv[vi, 1])
                b["uv"].extend([round(u, 4), round(v, 4)])
            else:
                # World-box triplanar-ish UV for real oak texture
                u = (tx * 0.55 + tz * 0.35) % 1.0
                v = (ty * 0.85 + tz * 0.45) % 1.0
                b["uv"].extend([round(u, 4), round(v, 4)])

    out = {"scale": round(scale, 5), "buckets": buckets}
    out_path = OUT_DIR / filename
    out_path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    export_textures()
    export_mesh("ship_caravel.json", is_large=False, is_hero=True)
    export_mesh("ship_carrack.json", is_large=True, is_hero=False)
