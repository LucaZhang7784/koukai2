"""Deterministic 3D MOONTOWN Caravel & Carrack model and 2:1 isometric renderer.

Matches web/src/platform/iso.ts exact projection:
  screenX = (x - y) * SQRT1_2
  screenY = (x + y) * SQRT1_2 * ISO_Y_SCALE - z * Z_SCALE

Logical heading angles (dir8):
  0=N (0, -1), 1=NE (+1, -1), 2=E (+1, 0), 3=SE (+1, +1),
  4=S (0, +1), 5=SW (-1, +1), 6=W (-1, 0), 7=NW (-1, -1)

Renders genuine 3D planked hulls, keel, stem/stern castles, deck rails,
masts, yards, billowed square & lateen sails, red cross emblem, flags,
and brass stern lantern — with matte MOONTOWN gouache shading, subtle paper
grain, and delicate thin dark-brown pen outlines (NO heavy black cartoon lines).

Usage:
  python tools/model_3d_ship_moontown.py --pilot
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ISO_INV_SQRT2 = math.sqrt(0.5)
ISO_Y_SCALE = 0.50
Z_SCALE = 0.866  # foreshortening for upright masts/hulls in 2:1 iso

SUN = np.array([-0.52, -0.42, 0.74], dtype=np.float64)
SUN /= np.linalg.norm(SUN)
INK = np.array([68, 52, 41], dtype=np.float32)  # delicate warm sepia ink

# Muted Behance MOONTOWN gouache palette
HULL_OAK = np.array([152, 114, 78], dtype=np.float32)
HULL_DARK = np.array([112, 82, 56], dtype=np.float32)
DECK_WOOD = np.array([184, 152, 114], dtype=np.float32)
TRIM_WOOD = np.array([128, 92, 62], dtype=np.float32)
MAST_WOOD = np.array([138, 102, 68], dtype=np.float32)
SAIL_CREAM = np.array([232, 218, 188], dtype=np.float32)
SAIL_SHADE = np.array([204, 188, 158], dtype=np.float32)
CROSS_RED = np.array([176, 82, 66], dtype=np.float32)
FLAG_RED = np.array([180, 88, 68], dtype=np.float32)
FLAG_OLIVE = np.array([134, 144, 106], dtype=np.float32)
LANTERN_GOLD = np.array([216, 178, 96], dtype=np.float32)
FOAM_CREAM = np.array([220, 224, 218], dtype=np.float32)


# Cached real MOONTOWN texture maps (loaded lazily once)
_TEX_CACHE: dict[str, np.ndarray] = {}


def _get_textures() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Load real oak plank atlas quadrant, woven sail linen, and matte paper grain."""
    if "oak" not in _TEX_CACHE:
        atlas_path = ROOT / "tools/tex_v5_bld0_moontown_2x2.png"
        atlas = np.array(Image.open(atlas_path).convert("RGB"), dtype=np.float32)
        ah, aw, _ = atlas.shape
        # Bottom-left quadrant = oak wood planks (matches render_v5_bld0_pilot.py!)
        oak_raw = atlas[ah // 2 :, : aw // 2]
        # Warm oak tint & resize for fast world-UV sampling
        oak_tex = cv2.resize(oak_raw, (256, 256), interpolation=cv2.INTER_AREA)
        # Add subtle horizontal plank seam darkening
        for py in range(0, 256, 32):
            oak_tex[py : py + 2, :, :] *= 0.80
        _TEX_CACHE["oak"] = np.clip(oak_tex, 0, 255)

        # Build crisp woven sail-linen gouache texture (256x256)
        yy, xx = np.mgrid[0:256, 0:256].astype(np.float32)
        rng = np.random.default_rng(7)
        noise = cv2.GaussianBlur(rng.normal(0.0, 5.5, (256, 256)).astype(np.float32), (5, 5), 1.0)
        weave = (np.sin(xx * 1.1) * 2.2 + np.sin(yy * 1.35) * 2.8)
        sail_tex = np.empty((256, 256, 3), dtype=np.float32)
        sail_tex[..., 0] = 232.0 + weave + noise
        sail_tex[..., 1] = 219.0 + weave + noise * 0.9
        sail_tex[..., 2] = 190.0 + weave * 0.8 + noise * 0.7
        # Vertical stitched sailcloth seams
        for sx in (42, 85, 128, 171, 214):
            sail_tex[:, sx - 1 : sx + 1, :] *= 0.90
        # Soft sun-bleached vertical gradient (brighter top, warmer bottom)
        grad = np.linspace(1.04, 0.92, 256, dtype=np.float32)[:, None, None]
        _TEX_CACHE["sail"] = np.clip(sail_tex * grad, 0, 255)

        # Real title_paper_tex.png fiber overlay
        paper_path = ROOT / "web/assets/art/ui/title_paper_tex.png"
        paper = np.array(Image.open(paper_path).convert("RGB"), dtype=np.float32)
        paper_256 = cv2.resize(paper, (256, 256), interpolation=cv2.INTER_AREA)
        paper_mean = max(1.0, float(paper_256.mean()))
        _TEX_CACHE["paper"] = np.clip(paper_256 / paper_mean, 0.86, 1.12)
    return _TEX_CACHE["oak"], _TEX_CACHE["sail"], _TEX_CACHE["paper"]


@dataclass
class Tri:
    v: np.ndarray        # (3, 3) world coords
    color: np.ndarray    # (3,) RGB float 0..255
    group: int
    ink: bool = True
    double_sided: bool = False
    is_sail: bool = False
    sail_uv: np.ndarray | None = None  # optional (3, 2) for red cross decal
    mat: str = "wood"                  # "wood" | "sail" | "flat"


class Mesh3D:
    def __init__(self) -> None:
        self.tris: list[Tri] = []
        self._g = 0

    def next_group(self) -> int:
        self._g += 1
        return self._g

    def add_quad(self, p0, p1, p2, p3, color, group=None, ink=True, double_sided=False,
                 is_sail=False, uvs=None):
        g = self.next_group() if group is None else group
        c = np.asarray(color, dtype=np.float32)
        q = [np.asarray(p, dtype=np.float64) for p in (p0, p1, p2, p3)]
        if uvs is not None:
            uv_a = np.asarray([uvs[0], uvs[1], uvs[2]], dtype=np.float32)
            uv_b = np.asarray([uvs[0], uvs[2], uvs[3]], dtype=np.float32)
        else:
            uv_a = uv_b = None
        self.tris.append(Tri(np.array([q[0], q[1], q[2]]), c, g, ink, double_sided, is_sail, uv_a))
        self.tris.append(Tri(np.array([q[0], q[2], q[3]]), c, g, ink, double_sided, is_sail, uv_b))

    def add_tri(self, p0, p1, p2, color, group=None, ink=True, double_sided=False):
        g = self.next_group() if group is None else group
        c = np.asarray(color, dtype=np.float32)
        self.tris.append(Tri(np.array([p0, p1, p2], dtype=np.float64), c, g, ink, double_sided))

    def add_cylinder(self, a, b, r0, r1, color, sides=8, ink=True):
        a = np.asarray(a, dtype=np.float64)
        b = np.asarray(b, dtype=np.float64)
        axis = b - a
        ln = np.linalg.norm(axis)
        if ln < 1e-6:
            return
        d = axis / ln
        ref = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(d, ref); u /= np.linalg.norm(u)
        v = np.cross(d, u)
        g = self.next_group()
        ring0, ring1 = [], []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            n = math.cos(ang) * u + math.sin(ang) * v
            ring0.append(a + n * r0)
            ring1.append(b + n * r1)
        for i in range(sides):
            j = (i + 1) % sides
            self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], color, group=g, ink=ink)

    def add_box(self, x0, x1, y0, y1, z0, z1, color, ink=True):
        g_top = self.next_group()
        p000, p100, p110, p010 = (x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)
        p001, p101, p111, p011 = (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)
        self.add_quad(p001, p101, p111, p011, color, group=g_top, ink=ink)
        self.add_quad(p000, p010, p110, p100, color, ink=ink)
        self.add_quad(p000, p100, p101, p001, color, ink=ink)
        self.add_quad(p100, p110, p111, p101, color, ink=ink)
        self.add_quad(p110, p010, p011, p111, color, ink=ink)
        self.add_quad(p010, p000, p001, p011, color, ink=ink)


def build_ship_mesh(is_large: bool = False, is_hero: bool = True) -> Mesh3D:
    """Build a genuine 3D caravel (small) or carrack (large) facing +X (bow at +X, stern at -X)."""
    m = Mesh3D()
    L = 1.18 if is_large else 1.00   # half-length ~1.0-1.18
    B = 0.42 if is_large else 0.36   # half-beam
    H = 0.38 if is_large else 0.32   # gunwale height midship
    flag_col = FLAG_RED if is_hero else FLAG_OLIVE

    # --- 1. LOFTED CURVED 3D HULL ---
    # u in [-1 (stern), +1 (bow)]
    us = [-1.00, -0.82, -0.58, -0.28, 0.0, 0.28, 0.56, 0.80, 1.00]
    # v in [0 (keel), 0.35 (lower bilge), 0.72 (upper hull), 1.0 (gunwale)]
    vs = [0.0, 0.35, 0.72, 1.0]

    def hull_pt(u: float, v: float, side: float):
        x = u * L
        # Beam taper: plump midship, narrower transom stern, pointed bow
        if u >= 0:
            beam_f = (1.0 - (u ** 1.75)) ** 0.78
        else:
            beam_f = 0.58 + 0.42 * (1.0 - ((-u) ** 1.55))
        # Vertical cross-section curve (rounded belly)
        y_f = math.sin(v * math.pi * 0.52)
        if v == 1.0:
            y_f = 0.96
        y = side * B * beam_f * y_f
        # Sheer curve (higher at stern castle and forecastle) + natural slight aft trim (stern settles deeper)
        aft_trim = -0.025 * (1.0 - u) * 0.5
        sheer = H + 0.14 * (u ** 2) + (0.20 * ((-u - 0.35) / 0.65) ** 1.1 if u < -0.35 else 0.0)
        if is_large and u > 0.48:
            sheer += 0.12 * ((u - 0.48) / 0.52)
        z = -0.11 + (sheer + 0.11) * v + aft_trim
        return np.array([x, y, z], dtype=np.float64)

    g_hull_p = m.next_group()
    g_hull_s = m.next_group()
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            u0, u1 = us[i], us[i + 1]
            v0, v1 = vs[j], vs[j + 1]
            col = HULL_DARK if j == 0 else (HULL_OAK if j == 1 else HULL_OAK * 1.05)
            # Starboard (+Y)
            p00 = hull_pt(u0, v0, 1); p10 = hull_pt(u1, v0, 1)
            p11 = hull_pt(u1, v1, 1); p01 = hull_pt(u0, v1, 1)
            m.add_quad(p00, p10, p11, p01, col, group=g_hull_s, ink=(j == 2))
            # Port (-Y)
            q00 = hull_pt(u0, v0, -1); q10 = hull_pt(u1, v0, -1)
            q11 = hull_pt(u1, v1, -1); q01 = hull_pt(u0, v1, -1)
            m.add_quad(q00, q01, q11, q10, col, group=g_hull_p, ink=(j == 2))

    # Flat transom stern cap (u = -1.0) + raised oak stern cabin with warm stern windows
    g_transom = m.next_group()
    for j in range(len(vs) - 1):
        v0, v1 = vs[j], vs[j + 1]
        m.add_quad(
            hull_pt(-1.0, v0, -1), hull_pt(-1.0, v0, 1),
            hull_pt(-1.0, v1, 1), hull_pt(-1.0, v1, -1),
            HULL_DARK if j == 0 else HULL_OAK, group=g_transom, ink=(j == len(vs)-2)
        )
    # Raised stern castle / poop deck cabin (makes rear view NW unmistakably the stern!)
    cabin_x0, cabin_x1 = -L * 1.02, -L * 0.56
    cabin_y = B * 0.58
    cabin_z0, cabin_z1 = H + 0.08, H + 0.36
    m.add_box(cabin_x0, cabin_x1, -cabin_y, cabin_y, cabin_z0, cabin_z1, HULL_DARK * 1.08, ink=True)
    # 3 small warm lantern-lit stern windows across transom
    for wy in (-0.11, 0.0, 0.11):
        m.add_box(cabin_x0 - 0.015, cabin_x0 + 0.005, wy - 0.032, wy + 0.032,
                  cabin_z0 + 0.09, cabin_z0 + 0.21, LANTERN_GOLD * 0.92, ink=True)

    # Wooden deck planks following gunwale
    g_deck = m.next_group()
    for i in range(len(us) - 1):
        u0, u1 = us[i], us[i + 1]
        m.add_quad(
            hull_pt(u0, 0.94, -1), hull_pt(u1, 0.94, -1),
            hull_pt(u1, 0.94, 1), hull_pt(u0, 0.94, 1),
            DECK_WOOD, group=g_deck, ink=False
        )

    # Raised bulwark / trim rail along both gunwales
    for side in (-1, 1):
        g_rail = m.next_group()
        for i in range(len(us) - 1):
            p0 = hull_pt(us[i], 1.0, side)
            p1 = hull_pt(us[i + 1], 1.0, side)
            m.add_cylinder(p0, p1, 0.022, 0.022, TRIM_WOOD, sides=5, ink=False)

    # Stern lantern (warm brass glow)
    stern_top = hull_pt(-1.02, 1.0, 0.0)
    m.add_box(stern_top[0]-0.05, stern_top[0]+0.03, -0.045, 0.045, stern_top[2]+0.02, stern_top[2]+0.16, LANTERN_GOLD, ink=True)

    # Bowsprit spar protruding forward (+X)
    bow_base = np.array([L * 0.80, 0.0, H + 0.08])
    bow_tip = np.array([L * 1.48, 0.0, H + 0.42])
    m.add_cylinder(bow_base, bow_tip, 0.036, 0.018, MAST_WOOD, sides=6, ink=True)

    # --- 2. REMOVE HARD POLYGON FOAM COLLAR (we paint soft organic meniscus in rasterizer!) ---

    # --- 3. HELPER: BILLOWED 3D SQUARE SAIL (angled slightly so broadside views look full!) ---
    def add_square_sail(mx: float, z_bot: float, z_top: float, half_w: float, billow: float,
                        has_cross: bool, yard_yaw: float = 0.48):
        ny, nz = 6, 5
        g_s = m.next_group()
        cy, sy = math.cos(yard_yaw), math.sin(yard_yaw)
        def rot_yard(dx: float, dy: float, z: float):
            return np.array([mx + dx * cy - dy * sy, dx * sy + dy * cy, z], dtype=np.float64)
        # Top wooden yard spar
        m.add_cylinder(rot_yard(0.03, -half_w - 0.06, z_top), rot_yard(0.03, half_w + 0.06, z_top),
                       0.022, 0.018, MAST_WOOD, sides=5, ink=False)
        for iy in range(ny):
            for iz in range(nz):
                ty0, ty1 = iy / ny, (iy + 1) / ny
                tz0, tz1 = iz / nz, (iz + 1) / nz
                def pt(ty, tz):
                    y = (ty * 2.0 - 1.0) * half_w
                    z = z_bot + tz * (z_top - z_bot)
                    curve = math.sin(ty * math.pi) * math.sin(tz * math.pi)
                    dx = 0.05 + billow * curve
                    return rot_yard(dx, y, z)
                p00, p10, p11, p01 = pt(ty0, tz0), pt(ty1, tz0), pt(ty1, tz1), pt(ty0, tz1)
                uvs = [(ty0, tz0), (ty1, tz0), (ty1, tz1), (ty0, tz1)] if has_cross else None
                m.add_quad(p00, p10, p11, p01, SAIL_CREAM, group=g_s,
                           ink=(iy in (0, ny-1) or iz in (0, nz-1)),
                           double_sided=True, is_sail=has_cross, uvs=uvs)

    # --- 4. HELPER: BILLOWED PENNANT FLAG (trails backward -X from mast tip) ---
    def add_flag(mx: float, mz: float, length: float, height: float):
        segs = 4
        g_f = m.next_group()
        for i in range(segs):
            t0, t1 = i / segs, (i + 1) / segs
            x0, x1 = mx - t0 * length, mx - t1 * length
            y0 = 0.045 * math.sin(t0 * math.pi * 1.6)
            y1 = 0.045 * math.sin(t1 * math.pi * 1.6)
            h0 = height * (1.0 - t0 * 0.65)
            h1 = height * (1.0 - t1 * 0.65)
            m.add_quad([x0, y0, mz - h0 * 0.5], [x1, y1, mz - h1 * 0.5],
                       [x1, y1, mz + h1 * 0.5], [x0, y0, mz + h0 * 0.5],
                       flag_col, group=g_f, ink=True, double_sided=True)

    # --- 5. MASTS & SAILS ---
    # Main mast
    main_x = 0.04
    main_h = 1.92 if is_large else 1.72
    m.add_cylinder([main_x, 0, H * 0.8], [main_x, 0, main_h], 0.045, 0.025, MAST_WOOD, sides=7, ink=True)
    # Crow's nest
    m.add_cylinder([main_x, 0, main_h - 0.36], [main_x, 0, main_h - 0.25], 0.085, 0.105, TRIM_WOOD, sides=8, ink=True)
    # Main square sail (with red cross for hero!)
    add_square_sail(main_x, H + 0.30, main_h - 0.38, 0.54 if is_large else 0.48, 0.22, has_cross=is_hero)
    add_flag(main_x, main_h - 0.03, 0.42, 0.12)

    # Fore mast
    fore_x = 0.62 if is_large else 0.54
    fore_h = 1.56 if is_large else 1.38
    m.add_cylinder([fore_x, 0, H * 0.8], [fore_x, 0, fore_h], 0.036, 0.020, MAST_WOOD, sides=6, ink=True)
    add_square_sail(fore_x, H + 0.28, fore_h - 0.24, 0.38 if is_large else 0.34, 0.16, has_cross=False)
    add_flag(fore_x, fore_h - 0.03, 0.32, 0.095)

    # Mizzen mast (aft lateen sail)
    miz_x = -0.66 if is_large else -0.56
    miz_h = 1.48 if is_large else 1.28
    m.add_cylinder([miz_x, 0, H * 0.9], [miz_x, 0, miz_h], 0.032, 0.018, MAST_WOOD, sides=6, ink=True)
    add_square_sail(miz_x, H + 0.42, miz_h - 0.22, 0.30 if is_large else 0.26, 0.12, has_cross=False)
    add_flag(miz_x, miz_h - 0.03, 0.28, 0.09)

    # Bowsprit jib triangular sail
    jib_top = np.array([fore_x, 0.0, fore_h - 0.26])
    jib_front = bow_tip * 0.96
    jib_aft = np.array([bow_base[0] + 0.08, 0.03, bow_base[2] + 0.08])
    m.add_tri(jib_top, jib_front, jib_aft, SAIL_SHADE, ink=True, double_sided=True)

    return m


def project_iso(v: np.ndarray, yaw_rad: float, size: int, scale: float) -> tuple[np.ndarray, np.ndarray]:
    """Rotate world mesh by logical yaw_rad (0=N(0,-1), pi/2=E(+1,0)), then project via exact logicalToIso!"""
    # Model forward is +X. Logical direction vector for yaw_rad:
    #   dir8=0 (N): (0, -1), dir8=2 (E): (+1, 0), dir8=4 (S): (0, +1), dir8=6 (W): (-1, 0)
    # Rotation angle in logical (lx, ly) plane:
    #   fwd = (sin(yaw), -cos(yaw)), right = (cos(yaw), sin(yaw))
    sy, cy = math.sin(yaw_rad), math.cos(yaw_rad)
    # World (x, y, z) -> logical (lx, ly, lz)
    lx = v[..., 0] * sy + v[..., 1] * cy
    ly = v[..., 0] * (-cy) + v[..., 1] * sy
    lz = v[..., 2]

    # Exact web/src/platform/iso.ts logicalToIso formula!
    sx = (lx - ly) * ISO_INV_SQRT2
    sy_iso = (lx + ly) * ISO_INV_SQRT2 * ISO_Y_SCALE
    # Depth: larger (lx + ly) is CLOSER to viewer (drawn on top)
    depth = (lx + ly) * ISO_INV_SQRT2 + lz * 0.45

    px = size * 0.5 + sx * scale
    py = size * 0.72 + sy_iso * scale - lz * Z_SCALE * scale
    return np.stack([px, py], axis=-1), depth


def rasterize_ship(mesh: Mesh3D, yaw_rad: float, out_sz: int = 256, ss: int = 2) -> Image.Image:
    W = out_sz * ss
    scale = W * 0.255
    color_buf = np.zeros((W, W, 3), dtype=np.float32)
    alpha_buf = np.zeros((W, W), dtype=np.float32)
    depth_buf = np.full((W, W), -1e9, dtype=np.float32)
    grp_buf = np.zeros((W, W), dtype=np.int32)

    # Pre-rotate vertices for shading in screen-friendly world coords
    sy, cy = math.sin(yaw_rad), math.cos(yaw_rad)

    for t in mesh.tris:
        pts_2d, z_vals = project_iso(t.v, yaw_rad, W, scale)
        # Rotate normals to logical space for consistent top-left sun lighting
        lx = t.v[:, 0] * sy + t.v[:, 1] * cy
        ly = t.v[:, 0] * (-cy) + t.v[:, 1] * sy
        vr = np.stack([lx, ly, t.v[:, 2]], axis=-1)
        n = np.cross(vr[1] - vr[0], vr[2] - vr[0])
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        n /= ln
        if t.double_sided and n[2] < 0 and (n[0] + n[1]) < 0:
            n = -n
        # Lambert matte gouache lighting (warm sunlight + soft ambient fill)
        ndotl = float(np.clip(abs(np.dot(n, SUN)) if t.double_sided else np.dot(n, SUN), 0.0, 1.0))
        shade = 0.72 + 0.34 * ndotl

        # Bounding box
        x0 = max(0, int(math.floor(pts_2d[:, 0].min())))
        x1 = min(W - 1, int(math.ceil(pts_2d[:, 0].max())))
        y0 = max(0, int(math.floor(pts_2d[:, 1].min())))
        y1 = min(W - 1, int(math.ceil(pts_2d[:, 1].max())))
        if x1 < x0 or y1 < y0:
            continue

        # Barycentric rasterization
        ax, ay = pts_2d[0]
        bx, by = pts_2d[1]
        cx, cy_p = pts_2d[2]
        denom = (by - cy_p) * (ax - cx) + (cx - bx) * (ay - cy_p)
        if abs(denom) < 1e-5:
            continue

        xs = np.arange(x0, x1 + 1, dtype=np.float32) + 0.5
        ys = np.arange(y0, y1 + 1, dtype=np.float32) + 0.5
        gx, gy = np.meshgrid(xs, ys)
        w0 = ((by - cy_p) * (gx - cx) + (cx - bx) * (gy - cy_p)) / denom
        w1 = ((cy_p - ay) * (gx - cx) + (ax - cx) * (gy - cy_p)) / denom
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not inside.any():
            continue

        z_world = w0 * t.v[0, 2] + w1 * t.v[1, 2] + w2 * t.v[2, 2]
        # True waterline clipping: hull submerged below z=0.0 is naturally hidden under the ocean!
        z = w0 * z_vals[0] + w1 * z_vals[1] + w2 * z_vals[2]
        sub_d = depth_buf[y0:y1+1, x0:x1+1]
        upd = inside & (z_world >= 0.0) & (z > sub_d)
        if not upd.any():
            continue

        # Compute base color with REAL MOONTOWN UV-mapped textures!
        oak_tex, sail_tex, paper_tex = _get_textures()
        x_w = w0 * t.v[0, 0] + w1 * t.v[1, 0] + w2 * t.v[2, 0]
        y_w = w0 * t.v[0, 1] + w1 * t.v[1, 1] + w2 * t.v[2, 1]

        if t.is_sail and t.sail_uv is not None:
            u_s = w0 * t.sail_uv[0, 0] + w1 * t.sail_uv[1, 0] + w2 * t.sail_uv[2, 0]
            v_s = w0 * t.sail_uv[0, 1] + w1 * t.sail_uv[1, 1] + w2 * t.sail_uv[2, 1]
            tx = (np.clip(u_s, 0.0, 0.999) * 255).astype(np.int32)
            ty = (np.clip(1.0 - v_s, 0.0, 0.999) * 255).astype(np.int32)
            base_c = sail_tex[ty, tx] * shade
            # Order of Christ flared cross centered at (0.5, 0.5)
            du = np.abs(u_s - 0.5)
            dv = np.abs(v_s - 0.5)
            cross_h = (du < 0.23) & (dv < (0.048 + du * 0.16))
            cross_v = (dv < 0.25) & (du < (0.048 + dv * 0.15))
            in_cross = cross_h | cross_v
            base_c[in_cross] = (CROSS_RED * (0.85 + 0.15 * (sail_tex[ty, tx].mean(axis=-1, keepdims=True) / 220.0))[..., 0])[in_cross] if False else (CROSS_RED * shade * (0.88 + 0.12 * (sail_tex[ty[in_cross], tx[in_cross]].mean(axis=-1, keepdims=True) / 215.0)))
        elif t.color[0] > 195 and t.color[1] > 180 and t.color[2] > 150:
            # Un-crossed sails (fore/mizzen/jib): woven linen texture!
            tx = ((x_w * 140.0 + y_w * 140.0).astype(np.int32)) % 256
            ty = ((z_world * 160.0).astype(np.int32)) % 256
            base_c = sail_tex[ty, tx] * (t.color / SAIL_CREAM) * shade
        else:
            # Hull, deck, stern cabin, masts: real MOONTOWN oak plank texture from tex_v5_bld0_moontown_2x2.png!
            tx = ((x_w * 115.0 + y_w * 115.0).astype(np.int32)) % 256
            ty = ((z_world * 210.0 + y_w * 60.0).astype(np.int32)) % 256
            oak_lum = oak_tex[ty, tx] / np.array([156.0, 122.0, 88.0], dtype=np.float32)
            base_c = np.clip(t.color * np.clip(oak_lum, 0.72, 1.24) * shade, 0, 255)

        # Natural wet dampened lower-hull band right above the waterline (z in 0.0..0.095)
        wet_t = np.clip(z_world / 0.095, 0.0, 1.0)
        wet_dark = 0.72 + 0.28 * wet_t
        sea_tint = np.array([108.0, 134.0, 146.0], dtype=np.float32)
        base_c = base_c * wet_dark[..., None] * (0.78 + 0.22 * wet_t[..., None]) + sea_tint * (0.22 * (1.0 - wet_t[..., None]))

        sub_c = color_buf[y0:y1+1, x0:x1+1]
        sub_a = alpha_buf[y0:y1+1, x0:x1+1]
        sub_g = grp_buf[y0:y1+1, x0:x1+1]
        sub_c[upd] = base_c[upd]
        sub_a[upd] = 1.0
        sub_d[upd] = z[upd]
        sub_g[upd] = t.group if t.ink else 0

    # Delicate MOONTOWN sepia ink silhouette & crease outlines (1px at supersampled res!)
    mask_u8 = (alpha_buf > 0.5).astype(np.uint8)
    # Soft organic feathered waterline meniscus: track lowest opaque pixel of the submerged hull
    # and blend a gentle broken sea-foam edge right into the water (zero hard straight line!)
    ys_idx, xs_idx = np.where(mask_u8 > 0)
    foam_mask = np.zeros((W, W), dtype=np.float32)
    if len(xs_idx) > 0:
        for x_col in np.unique(xs_idx):
            col_ys = np.where(mask_u8[:, x_col] > 0)[0]
            if len(col_ys) == 0:
                continue
            y_bot = int(col_ys.max())
            if y_bot > int(W * 0.52):
                # Subtle wavy modulation so the waterline ripple looks organic, never straight
                wave = math.sin(x_col * 0.14 + yaw_rad * 2.0) * 1.4
                r_band = 3 + (1 if wave > 0.4 else 0)
                y_start = max(0, y_bot - 1)
                y_end = min(W, y_bot + r_band + 2)
                foam_mask[y_start:y_end, x_col] = np.linspace(0.62, 0.0, y_end - y_start, dtype=np.float32)
    foam_mask = cv2.GaussianBlur(foam_mask, (7, 5), 1.6)

    edge_sil = cv2.morphologyEx(mask_u8, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    # Internal group crease edges
    gx_diff = np.zeros_like(mask_u8, dtype=bool)
    gy_diff = np.zeros_like(mask_u8, dtype=bool)
    gx_diff[:, 1:] = (grp_buf[:, 1:] != grp_buf[:, :-1]) & (grp_buf[:, 1:] > 0) & (grp_buf[:, :-1] > 0)
    gy_diff[1:, :] = (grp_buf[1:, :] != grp_buf[:-1, :]) & (grp_buf[1:, :] > 0) & (grp_buf[:-1, :] > 0)
    edge_ink = (edge_sil & (mask_u8 > 0)) | gx_diff | gy_diff
    color_buf[edge_ink] = color_buf[edge_ink] * 0.35 + INK * 0.65
    # Suppress heavy dark ink along the submerged waterline bottom so hull melts softly into sea!
    water_fade = np.clip(foam_mask * 1.35, 0.0, 1.0)
    color_buf = color_buf * (1.0 - water_fade[..., None] * 0.72) + FOAM_CREAM * (water_fade[..., None] * 0.72)
    alpha_buf = np.clip(alpha_buf + foam_mask * 0.85, 0.0, 1.0)

    # Real matte MOONTOWN paper fiber grain wash (title_paper_tex.png)
    _, _, paper_tex = _get_textures()
    paper_tile = cv2.resize(paper_tex, (W, W), interpolation=cv2.INTER_LINEAR)
    color_buf = np.clip(color_buf * (0.65 + 0.35 * paper_tile), 0, 255)

    rgba = np.zeros((W, W, 4), dtype=np.uint8)
    rgba[..., :3] = color_buf.astype(np.uint8)
    rgba[..., 3] = (alpha_buf * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").resize((out_sz, out_sz), Image.LANCZOS)


def make_normal_from_rgba(img: Image.Image) -> Image.Image:
    """Compute gentle 3D-friendly tangent normal map from RGBA luminance + alpha."""
    arr = np.array(img.convert("RGBA"), dtype=np.float32)
    alpha = arr[..., 3].astype(np.uint8)
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) / 255.0
    dx = np.zeros_like(lum)
    dy = np.zeros_like(lum)
    dx[:, 1:-1] = (lum[:, 2:] - lum[:, :-2]) * 1.4
    dy[1:-1, :] = (lum[2:, :] - lum[:-2, :]) * 1.4
    dz = np.ones_like(lum)
    ln = np.sqrt(dx * dx + dy * dy + dz * dz)
    nx = ((-dx / ln) * 0.5 + 0.5) * 255.0
    ny = ((-dy / ln) * 0.5 + 0.5) * 255.0
    nz = ((dz / ln) * 0.5 + 0.5) * 255.0
    out = np.stack([nx, ny, nz, alpha], axis=-1)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def build_16x4_sheet() -> None:
    """Render full 16-angle x 4-row sea_ships.png (4096x1024) + normal map + manifest update."""
    import json
    cols, rows = 16, 4
    cell = 256
    configs = [
        ("hero_small", False, True),
        ("hero_large", True, True),
        ("npc_small", False, False),
        ("npc_large", True, False),
    ]
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (0, 0, 0, 0))
    nrm_sheet = Image.new("RGBA", (cols * cell, rows * cell), (128, 128, 255, 0))

    for r_idx, (name, is_large, is_hero) in enumerate(configs):
        mesh = build_ship_mesh(is_large=is_large, is_hero=is_hero)
        for c_idx in range(cols):
            # Exact logical yaw in [0, 2*pi): col 0=N, 2=NE, 4=E, 6=SE, 8=S, 10=SW, 12=W, 14=NW
            yaw = c_idx * (2.0 * math.pi / cols)
            sp = rasterize_ship(mesh, yaw, out_sz=cell, ss=2)
            sheet.paste(sp, (c_idx * cell, r_idx * cell))
            nrm_sheet.paste(make_normal_from_rgba(sp), (c_idx * cell, r_idx * cell))
        print(f"Rendered row {r_idx}: {name} (16 angles)")

    out_alb = ROOT / "web/assets/art/sheets/sea_ships.png"
    out_nrm = ROOT / "web/assets/art/sheets/sea_ships_nrm.png"
    sheet.save(out_alb)
    nrm_sheet.save(out_nrm)

    # Save compact preview on muted MOONTOWN ocean blue
    prev_bg = Image.new("RGBA", (cols * 128, rows * 128), (138, 162, 174, 255))
    prev_fg = sheet.resize((cols * 128, rows * 128), Image.LANCZOS)
    prev_bg.alpha_composite(prev_fg)
    prev_path = ROOT / "tools/preview_3d_sea_ships_16x4.png"
    prev_bg.save(prev_path)

    # Update manifest.json sheet metadata cleanly
    manifest_path = ROOT / "web/assets/art/manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    if "sheets" in manifest and "sea_ships" in manifest["sheets"]:
        manifest["sheets"]["sea_ships"]["cols"] = 16
        manifest["sheets"]["sea_ships"]["rows"] = 4
        manifest["sheets"]["sea_ships"]["count"] = 64
        manifest["sheets"]["sea_ships"]["w"] = 512
        manifest["sheets"]["sea_ships"]["h"] = 128
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Saved {out_alb} ({sheet.size}), {out_nrm}, {prev_path} & updated manifest.json")


def main() -> None:
    if "--build" in sys.argv:
        build_16x4_sheet()
        return
    if "--pilot" in sys.argv:
        # Render 8-heading turntable matching exact web/src/platform/iso.ts screen motion vectors!
        mesh_caravel = build_ship_mesh(is_large=False, is_hero=True)
        labels = ["N (0)", "NE (1)", "E (2)", "SE (3)", "S (4)", "SW (5)", "W (6)", "NW (7)"]
        cell = 256
        cols, rows = 4, 2
        bg = (142, 166, 178, 255)  # muted MOONTOWN slate-blue ocean
        sheet = Image.new("RGBA", (cols * cell, rows * cell), bg)
        draw = ImageDraw.Draw(sheet)

        for d in range(8):
            yaw = d * (math.pi / 4.0)
            sp = rasterize_ship(mesh_caravel, yaw, out_sz=cell, ss=2)
            cx = (d % cols) * cell
            cy = (d // cols) * cell
            sheet.alpha_composite(sp, (cx, cy))
            # Draw exact logicalToIso motion arrow in corner to visually prove alignment!
            lx, ly = math.sin(yaw), -math.cos(yaw)
            ax = (lx - ly) * ISO_INV_SQRT2
            ay = (lx + ly) * ISO_INV_SQRT2 * ISO_Y_SCALE
            aln = max(1e-6, math.hypot(ax, ay))
            ux, uy = ax / aln, ay / aln
            ox, oy = cx + 42, cy + 42
            ex, ey = ox + ux * 24, oy + uy * 24
            draw.line([(ox, oy), (ex, ey)], fill=(242, 232, 208, 255), width=3)
            draw.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(180, 82, 66, 255))
            draw.text((cx + 8, cy + 8), labels[d], fill=(245, 238, 220, 255))

        out_path = ROOT / "tools/out_3d_ship_pilot_turntable.png"
        sheet.save(out_path)
        print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
