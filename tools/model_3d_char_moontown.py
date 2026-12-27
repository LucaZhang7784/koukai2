"""Deterministic 3D articulated chibi MOONTOWN character renderer (Joao pilot).

Uses the same Python 3D orthographic matte-gouache + delicate sepia-ink pipeline
as the 3D buildings and 3D ships — ZERO stiff 2D matchstick lines!

Features:
- Smooth rounded 3D head with painted UV friendly face texture & ears
- Layered sandy-gold hair cap with organic sculpted curved tufts
- Flowing dark slate-blue bow & trailing ribbon tails
- Draped terracotta shoulder cape & flared A-line slate-blue coat
- True articulated 3D arms (upper arm + elbow bend + forearm cuff + rounded hand)
- True articulated 3D legs (thigh + knee bend + cuffed leather boot + rounded toe/sole)

Usage:
  python tools/model_3d_char_moontown.py --pilot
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
SUN = np.array([-0.45, -0.55, 0.70], dtype=np.float64)
SUN /= np.linalg.norm(SUN)
INK = np.array([72, 54, 42], dtype=np.float32)

# Exact approved MOONTOWN Joao palette
SKIN = np.array([242, 196, 146], dtype=np.float32)
SKIN_BLUSH = np.array([232, 168, 128], dtype=np.float32)
HAIR_GOLD = np.array([224, 152, 76], dtype=np.float32)
HAIR_SHADE = np.array([196, 122, 56], dtype=np.float32)
RIBBON_BLUE = np.array([76, 82, 98], dtype=np.float32)
CAPE_TERRA = np.array([196, 98, 66], dtype=np.float32)
COAT_SLATE = np.array([86, 90, 104], dtype=np.float32)
PANTS_DARK = np.array([78, 64, 54], dtype=np.float32)
BOOT_BROWN = np.array([124, 86, 56], dtype=np.float32)
BOOT_CUFF = np.array([148, 106, 70], dtype=np.float32)
SOLE_DARK = np.array([78, 54, 36], dtype=np.float32)
EYE_INK = np.array([68, 48, 36], dtype=np.float32)


@dataclass
class Tri:
    v: np.ndarray      # (3, 3) world coords (+Y forward? No: +X right, +Y forward-toward-viewer, +Z up)
    color: np.ndarray  # (3,) RGB float
    group: int
    ink: bool = True
    is_head: bool = False
    uv: np.ndarray | None = None


class CharMesh:
    def __init__(self) -> None:
        self.tris: list[Tri] = []
        self._g = 0

    def next_group(self) -> int:
        self._g += 1
        return self._g

    def add_quad(self, p0, p1, p2, p3, color, group=None, ink=True, is_head=False, uvs=None):
        g = self.next_group() if group is None else group
        c = np.asarray(color, dtype=np.float32)
        q = [np.asarray(p, dtype=np.float64) for p in (p0, p1, p2, p3)]
        ua = np.asarray([uvs[0], uvs[1], uvs[2]], dtype=np.float32) if uvs else None
        ub = np.asarray([uvs[0], uvs[2], uvs[3]], dtype=np.float32) if uvs else None
        self.tris.append(Tri(np.array([q[0], q[1], q[2]]), c, g, ink, is_head, ua))
        self.tris.append(Tri(np.array([q[0], q[2], q[3]]), c, g, ink, is_head, ub))

    def add_tri(self, p0, p1, p2, color, group=None, ink=True):
        g = self.next_group() if group is None else group
        c = np.asarray(color, dtype=np.float32)
        self.tris.append(Tri(np.array([p0, p1, p2], dtype=np.float64), c, g, ink))

    def add_sphere(self, center, rx, ry, rz, color, segs=16, rings=12, group=None, ink=True, is_head=False):
        g = self.next_group() if group is None else group
        cx, cy, cz = center
        for i in range(rings):
            t0 = i / rings
            t1 = (i + 1) / rings
            phi0 = -math.pi * 0.5 + math.pi * t0
            phi1 = -math.pi * 0.5 + math.pi * t1
            for j in range(segs):
                u0 = j / segs
                u1 = (j + 1) / segs
                th0 = 2.0 * math.pi * u0
                th1 = 2.0 * math.pi * u1
                def pt(phi, th):
                    cp = math.cos(phi)
                    return np.array([
                        cx + rx * cp * math.cos(th),
                        cy + ry * cp * math.sin(th),
                        cz + rz * math.sin(phi),
                    ], dtype=np.float64)
                p00, p10 = pt(phi0, th0), pt(phi0, th1)
                p11, p01 = pt(phi1, th1), pt(phi1, th0)
                uvs = [(u0, t0), (u1, t0), (u1, t1), (u0, t1)] if is_head else None
                self.add_quad(p00, p10, p11, p01, color, group=g, ink=ink, is_head=is_head, uvs=uvs)

    def add_capsule(self, a, b, ra, rb, color, sides=10, group=None, ink=True):
        """Tapered smooth 3D limb segment with rounded joint caps."""
        g = self.next_group() if group is None else group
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
        ring0, ring1 = [], []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            n = math.cos(ang) * u + math.sin(ang) * v
            ring0.append(a + n * ra)
            ring1.append(b + n * rb)
        for i in range(sides):
            j = (i + 1) % sides
            self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], color, group=g, ink=ink)
        # rounded caps
        self.add_sphere(a, ra, ra, ra, color, segs=8, rings=5, group=g, ink=ink)
        self.add_sphere(b, rb, rb, rb, color, segs=8, rings=5, group=g, ink=ink)

    def add_cone_tuft(self, base, mid, tip, r_base, r_mid, color, sides=8, group=None, ink=True):
        """Curved sculpted hair tuft (3-point spline tapered cone)."""
        g = self.next_group() if group is None else group
        base = np.asarray(base, dtype=np.float64)
        mid = np.asarray(mid, dtype=np.float64)
        tip = np.asarray(tip, dtype=np.float64)
        def ring(p, fwd, r):
            ref = np.array([0.0, 0.0, 1.0]) if abs(fwd[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
            u = np.cross(fwd, ref); u /= np.linalg.norm(u)
            v = np.cross(fwd, u)
            return [p + (math.cos(2*math.pi*i/sides)*u + math.sin(2*math.pi*i/sides)*v)*r for i in range(sides)]
        f0 = mid - base; f0 /= max(1e-6, np.linalg.norm(f0))
        f1 = tip - mid; f1 /= max(1e-6, np.linalg.norm(f1))
        r0 = ring(base, f0, r_base)
        r1 = ring(mid, (f0 + f1) / max(1e-6, np.linalg.norm(f0 + f1)), r_mid)
        for i in range(sides):
            j = (i + 1) % sides
            self.add_quad(r0[i], r0[j], r1[j], r1[i], color, group=g, ink=ink)
            self.add_tri(r1[i], r1[j], tip, color, group=g, ink=ink)

    def add_lathe(self, z_r_list, cx, cy, color, sides=16, group=None, ink=True, sway_x=0.0):
        g = self.next_group() if group is None else group
        rings = []
        z_top = z_r_list[-1][0]
        z_bot = z_r_list[0][0]
        for z, rx, ry in z_r_list:
            t = (z_top - z) / max(1e-6, z_top - z_bot)
            ox = cx + sway_x * (t ** 1.4)
            rings.append([
                np.array([ox + rx * math.cos(2*math.pi*i/sides), cy + ry * math.sin(2*math.pi*i/sides), z])
                for i in range(sides)
            ])
        for k in range(len(rings) - 1):
            for i in range(sides):
                j = (i + 1) % sides
                self.add_quad(rings[k][i], rings[k][j], rings[k+1][j], rings[k+1][i], color, group=g, ink=ink)


def build_joao_3d(stride: float = 0.0) -> CharMesh:
    """Build articulated 3D chibi Joao.

    Local coords: +X = character RIGHT, +Y = character FORWARD (face), +Z = UP.
    stride in [-1.0, +1.0]:
      +1.0 = LEFT leg forward planted / RIGHT leg bent back, RIGHT arm forward bent / LEFT arm back
      -1.0 = exact OPPOSITE (RIGHT leg forward, LEFT leg bent back, LEFT arm forward, RIGHT arm back)
       0.0 = natural upright passing stance
    """
    m = CharMesh()
    abs_s = abs(stride)
    # Subtle natural vertical body dip at wide stride contact, upright at passing!
    bob = -0.048 * abs_s

    # --- 1. TORSO & FLARED COAT (smooth lathe!) ---
    g_coat = m.next_group()
    m.add_lathe([
        (0.32 + bob, 0.25, 0.21),
        (0.46 + bob, 0.21, 0.175),
        (0.68 + bob, 0.165, 0.145),
        (0.86 + bob, 0.145, 0.13),
    ], 0.0, 0.0, COAT_SLATE, sides=18, group=g_coat, ink=True, sway_x=0.015 * stride)

    # Bottom cap of coat so underside isn't hollow
    m.add_sphere((0, 0, 0.34 + bob), 0.23, 0.19, 0.04, PANTS_DARK * 0.85, segs=12, rings=4, group=g_coat, ink=False)

    # --- 2. DRAPED TERRACOTTA SHOULDER CAPE ---
    g_cape = m.next_group()
    m.add_lathe([
        (0.64 + bob, 0.28, 0.235),
        (0.75 + bob, 0.235, 0.20),
        (0.86 + bob, 0.175, 0.155),
        (0.93 + bob, 0.125, 0.115),
    ], 0.0, -0.01, CAPE_TERRA, sides=18, group=g_cape, ink=True, sway_x=-0.018 * stride)

    # Dark collar ring
    m.add_sphere((0, 0, 0.94 + bob), 0.125, 0.115, 0.045, COAT_SLATE * 0.92, segs=12, rings=5, ink=True)

    # --- 3. HEAD (smooth rounded sphere with painted friendly face UV!) ---
    head_z = 1.24 + bob
    g_head = m.next_group()
    m.add_sphere((0, 0.01, head_z), 0.295, 0.275, 0.265, SKIN, segs=24, rings=18,
                 group=g_head, ink=True, is_head=True)
    # Cute little ears
    m.add_sphere((-0.285, -0.02, head_z - 0.03), 0.058, 0.045, 0.072, SKIN, segs=8, rings=6, group=g_head, ink=True)
    m.add_sphere((0.285, -0.02, head_z - 0.03), 0.058, 0.045, 0.072, SKIN, segs=8, rings=6, group=g_head, ink=True)

    # --- 4. SCULPTED SANDY-GOLD HAIR CAP + SOFT CURVED BANGS & TUFTS ---
    g_hair = m.next_group()
    # Soft fuller hair crown pulled gently lower over forehead/temples to match portrait_000.png
    m.add_sphere((0, -0.04, head_z + 0.085), 0.325, 0.295, 0.255, HAIR_GOLD, segs=24, rings=16, group=g_hair, ink=True)
    m.add_sphere((0, 0.05, head_z + 0.16), 0.275, 0.245, 0.165, HAIR_GOLD, segs=20, rings=12, group=g_hair, ink=False)
    # Soft side & back layered hair volume tufts (higher sides=10 so curves look lush, not sharp origami)
    tufts = [
        # Front-side sweeping bangs (framing temples warmly)
        ((-0.14, 0.18, head_z + 0.17), (-0.23, 0.24, head_z + 0.09), (-0.28, 0.20, head_z + 0.01), 0.105, 0.065),
        ((0.14, 0.18, head_z + 0.17), (0.23, 0.24, head_z + 0.09), (0.28, 0.20, head_z + 0.01), 0.105, 0.065),
        ((0.02, 0.20, head_z + 0.21), (0.06, 0.28, head_z + 0.22), (0.12, 0.29, head_z + 0.16), 0.10, 0.06),
        # Crown & flared silhouette curls
        ((-0.14, 0.08, head_z + 0.23), (-0.27, 0.11, head_z + 0.29), (-0.36, 0.06, head_z + 0.24), 0.135, 0.078),
        ((0.18, 0.08, head_z + 0.22), (0.30, 0.12, head_z + 0.23), (0.37, 0.12, head_z + 0.15), 0.125, 0.072),
        ((-0.24, -0.05, head_z + 0.14), (-0.38, -0.09, head_z + 0.16), (-0.45, -0.11, head_z + 0.08), 0.125, 0.068),
        ((-0.21, -0.18, head_z + 0.05), (-0.34, -0.25, head_z + 0.02), (-0.40, -0.28, head_z - 0.06), 0.115, 0.060),
        ((0.23, -0.08, head_z + 0.12), (0.35, -0.14, head_z + 0.12), (0.40, -0.18, head_z + 0.04), 0.115, 0.060),
        ((0.0, -0.21, head_z + 0.16), (0.0, -0.34, head_z + 0.18), (0.0, -0.41, head_z + 0.10), 0.14, 0.075),
        ((-0.10, -0.23, head_z + 0.01), (-0.16, -0.34, head_z - 0.04), (-0.18, -0.39, head_z - 0.13), 0.115, 0.060),
        ((0.12, -0.23, head_z + 0.01), (0.18, -0.33, head_z - 0.04), (0.20, -0.38, head_z - 0.12), 0.115, 0.060),
    ]
    for b, md, tp, rb, rm in tufts:
        m.add_cone_tuft(b, md, tp, rb, rm, HAIR_GOLD, sides=10, group=g_hair, ink=False)

    # Flowing dark-blue hair ribbon bow + dynamic trailing tails (at back of head)
    g_rib = m.next_group()
    m.add_sphere((0, -0.29, head_z - 0.16), 0.055, 0.045, 0.048, RIBBON_BLUE, segs=8, rings=6, group=g_rib, ink=True)
    sway_r = 0.05 * stride
    m.add_cone_tuft((-0.02, -0.30, head_z - 0.17), (-0.10 + sway_r, -0.46, head_z - 0.24),
                    (-0.18 + sway_r * 1.4, -0.58, head_z - 0.34), 0.052, 0.036, RIBBON_BLUE, sides=6, group=g_rib, ink=True)
    m.add_cone_tuft((0.02, -0.30, head_z - 0.17), (0.08 + sway_r, -0.45, head_z - 0.26),
                    (0.14 + sway_r * 1.4, -0.56, head_z - 0.38), 0.048, 0.032, RIBBON_BLUE, sides=6, group=g_rib, ink=True)

    # --- 5. ARTICULATED 3D ARMS (true elbow bend + cuff + rounded hand!) ---
    def add_arm(side: float, swing: float):
        """side: -1 = left arm, +1 = right arm. swing > 0 swings FORWARD (+Y) with bent elbow."""
        sh = np.array([side * 0.205, 0.0, 0.80 + bob])
        # Natural forward elbow bend, relaxed backward sweep
        sh_ang = swing * 0.72
        el_bend = max(0.15, swing * 0.55 + 0.25)
        upper_len = 0.21
        fore_len = 0.20
        elbow = sh + np.array([side * 0.045, math.sin(sh_ang) * upper_len, -math.cos(sh_ang) * upper_len])
        hand = elbow + np.array([side * 0.012, math.sin(sh_ang + el_bend) * fore_len, -math.cos(sh_ang + el_bend) * fore_len])
        g_a = m.next_group()
        m.add_capsule(sh, elbow, 0.068, 0.058, COAT_SLATE, sides=10, group=g_a, ink=True)
        m.add_capsule(elbow, hand, 0.056, 0.052, COAT_SLATE, sides=10, group=g_a, ink=True)
        m.add_sphere(hand, 0.058, 0.056, 0.056, SKIN, segs=10, rings=8, group=m.next_group(), ink=True)

    # Contrapposto! Left leg (+stride) forward => Right arm (+stride) forward, Left arm (-stride) back
    add_arm(-1.0, -stride)
    add_arm(+1.0, +stride)

    # --- 6. ARTICULATED 3D LEGS (true bent knee + cuffed leather boot + rounded toe!) ---
    def add_leg(side: float, swing: float):
        """side: -1 = left leg, +1 = right leg. swing > 0 swings FORWARD (+Y), < 0 bends BACK with knee lift!"""
        hip = np.array([side * 0.115, 0.0, 0.36 + bob])
        thigh_len = 0.19
        shin_len = 0.19
        if swing >= 0:
            # Forward stride leg: reaches forward, very gentle knee bend
            hip_ang = swing * 0.68
            knee_bend = -0.10 * swing
        else:
            # Trailing push-off leg: thigh sweeps back, knee BENDS naturally backward lifting heel!
            hip_ang = swing * 0.56
            knee_bend = swing * 0.72  # bends backward!
        knee = hip + np.array([0.0, math.sin(hip_ang) * thigh_len, -math.cos(hip_ang) * thigh_len])
        ankle = knee + np.array([0.0, math.sin(hip_ang + knee_bend) * shin_len, -math.cos(hip_ang + knee_bend) * shin_len])
        g_l = m.next_group()
        # Thigh (dark trousers)
        m.add_capsule(hip, knee, 0.072, 0.062, PANTS_DARK, sides=10, group=g_l, ink=True)
        # Boot cuff at upper shin
        m.add_capsule(knee, ankle + np.array([0, 0, 0.04]), 0.074, 0.068, BOOT_CUFF, sides=10, group=g_l, ink=True)
        # Main leather boot shaft & rounded foot pointing forward (+Y)
        foot_tilt = 0.20 * swing if swing > 0 else -0.35 * abs(swing)
        toe = ankle + np.array([0.0, 0.125 * math.cos(foot_tilt), 0.125 * math.sin(foot_tilt) - 0.01])
        m.add_capsule(ankle, toe, 0.062, 0.056, BOOT_BROWN, sides=10, group=m.next_group(), ink=True)
        # Subtle dark boot sole
        sole_a = ankle + np.array([0, -0.02, -0.052])
        sole_b = toe + np.array([0, 0.01, -0.048])
        m.add_capsule(sole_a, sole_b, 0.048, 0.045, SOLE_DARK, sides=8, group=g_l, ink=False)

    add_leg(-1.0, +stride)   # Left leg
    add_leg(+1.0, -stride)   # Right leg
    return m


def shade_head_uv(u: float, v: float) -> np.ndarray | None:
    """Paint friendly MOONTOWN eyes, soft sandy brows, warm cheek blush & smile onto front (+Y => u=0.25) of head sphere!"""
    # In our sphere formula: +Y is sin(th)=1 => th=pi/2 => u = 0.25.
    du = ((u - 0.25 + 0.5) % 1.0) - 0.5
    if abs(du) > 0.20:
        return None
    # v=0.5 is equator (middle of head), v=0 bottom, v=1 top
    # Eyes (friendly warm dark-brown ovals)
    for ex in (-0.062, 0.062):
        # Eye
        if ((du - ex) / 0.018) ** 2 + ((v - 0.45) / 0.052) ** 2 <= 1.0:
            return EYE_INK
        # Soft sandy eyebrow
        if abs(du - ex) < 0.032 and abs((v - 0.56) + 0.12 * (abs(du - ex) - 0.016)) < 0.014:
            return HAIR_SHADE
        # Soft rosy blush cheek
        bx = ex * 1.45
        if ((du - bx) / 0.032) ** 2 + ((v - 0.37) / 0.022) ** 2 <= 1.0:
            return SKIN_BLUSH
    # Friendly curved smile
    if abs(du) < 0.042:
        smile_v = 0.32 + 12.0 * (du * du)
        if abs(v - smile_v) < 0.011:
            return EYE_INK * 1.25
    return None


# Cached matte gouache texture overlay (reuses real title_paper_tex.png!)
_CHAR_TEX: dict[str, np.ndarray] = {}


def _get_char_textures() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if "paper" not in _CHAR_TEX:
        paper_path = ROOT / "web/assets/art/ui/title_paper_tex.png"
        p = np.array(Image.open(paper_path).convert("RGB"), dtype=np.float32)
        p256 = cv2.resize(p, (256, 256), interpolation=cv2.INTER_AREA)
        _CHAR_TEX["paper"] = np.clip(p256 / max(1.0, float(p256.mean())), 0.88, 1.12)

        # Soft woven wool fabric texture for cape & coat
        yy, xx = np.mgrid[0:128, 0:128].astype(np.float32)
        rng = np.random.default_rng(19)
        n = cv2.GaussianBlur(rng.normal(0.0, 0.035, (128, 128)).astype(np.float32), (5, 5), 1.0)
        weave = (np.sin(xx * 1.4) * 0.025 + np.sin(yy * 1.4) * 0.025)
        _CHAR_TEX["fabric"] = np.clip(1.0 + weave + n, 0.86, 1.14)

        # Soft brushed hair-strand texture
        strand = cv2.GaussianBlur(rng.normal(0.0, 0.06, (128, 128)).astype(np.float32), (3, 11), 0.8)
        _CHAR_TEX["hair"] = np.clip(1.0 + strand + np.sin(xx * 0.9) * 0.035, 0.84, 1.16)
    return _CHAR_TEX["paper"], _CHAR_TEX["fabric"], _CHAR_TEX["hair"]


def rasterize_char(mesh: CharMesh, yaw_rad: float, out_sz: int = 128, ss: int = 2) -> Image.Image:
    """Render 3D character with slight top-down orthographic RPG camera (pitch 16 deg)."""
    W = out_sz * ss
    scale = W * 0.47
    pitch = math.radians(15.0)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)

    color_buf = np.zeros((W, W, 3), dtype=np.float32)
    alpha_buf = np.zeros((W, W), dtype=np.float32)
    depth_buf = np.full((W, W), -1e9, dtype=np.float32)
    grp_buf = np.zeros((W, W), dtype=np.int32)

    for t in mesh.tris:
        # Rotate by yaw around Z so yaw=0 faces straight toward viewer (-Y camera looking +Y? Wait: make yaw=0 face viewer +screen)
        x = t.v[:, 0] * cy - t.v[:, 1] * sy
        y = t.v[:, 0] * sy + t.v[:, 1] * cy
        z = t.v[:, 2]
        # Camera looks from +Y toward -Y with slight downward pitch:
        # screenX = x, screenY = -(z*cp - y*sp), depth = y*cp + z*sp
        sx = W * 0.5 + x * scale
        sy_2d = W * 0.89 - (z * cp - y * sp) * scale
        depth = y * cp + z * sp

        vr = np.stack([x, y, z], axis=-1)
        n = np.cross(vr[1] - vr[0], vr[2] - vr[0])
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        n /= ln
        ndotl = float(np.clip(np.dot(n, np.array([-0.42, 0.62, 0.66])), 0.0, 1.0))
        shade = 0.78 + 0.28 * ndotl

        x0 = max(0, int(math.floor(sx.min())))
        x1 = min(W - 1, int(math.ceil(sx.max())))
        y0 = max(0, int(math.floor(sy_2d.min())))
        y1 = min(W - 1, int(math.ceil(sy_2d.max())))
        if x1 < x0 or y1 < y0:
            continue

        ax, ay = sx[0], sy_2d[0]
        bx, by = sx[1], sy_2d[1]
        cx, cy_p = sx[2], sy_2d[2]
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

        zval = w0 * depth[0] + w1 * depth[1] + w2 * depth[2]
        sub_d = depth_buf[y0:y1+1, x0:x1+1]
        upd = inside & (zval > sub_d)
        if not upd.any():
            continue

        paper_tex, fabric_tex, hair_tex = _get_char_textures()
        xw = w0 * t.v[0, 0] + w1 * t.v[1, 0] + w2 * t.v[2, 0]
        yw = w0 * t.v[0, 1] + w1 * t.v[1, 1] + w2 * t.v[2, 1]
        zw = w0 * t.v[0, 2] + w1 * t.v[1, 2] + w2 * t.v[2, 2]
        tx = ((xw * 120.0 + yw * 120.0).astype(np.int32)) % 128
        ty = ((zw * 120.0).astype(np.int32)) % 128
        base_c = np.broadcast_to(t.color * shade, (y1 - y0 + 1, x1 - x0 + 1, 3)).copy()
        # Apply real material gouache grain based on part palette
        if not t.is_head:
            if abs(float(t.color[0]) - float(HAIR_GOLD[0])) < 10.0:
                base_c *= hair_tex[ty, tx][..., None]
            elif float(t.color[2]) < 130.0:
                base_c *= fabric_tex[ty, tx][..., None]
        if t.is_head and t.uv is not None:
            u = w0 * t.uv[0, 0] + w1 * t.uv[1, 0] + w2 * t.uv[2, 0]
            v = w0 * t.uv[0, 1] + w1 * t.uv[1, 1] + w2 * t.uv[2, 1]
            # Vectorized face painting (fast!)
            du = ((u - 0.25 + 0.5) % 1.0) - 0.5
            in_front = np.abs(du) <= 0.20
            for ex in (-0.062, 0.062):
                eye = in_front & ((((du - ex) / 0.017) ** 2 + ((v - 0.45) / 0.052) ** 2) <= 1.0)
                brow = in_front & (np.abs(du - ex) < 0.032) & (np.abs((v - 0.56) + 0.12 * (np.abs(du - ex) - 0.016)) < 0.013)
                bx = ex * 1.45
                blush = in_front & ((((du - bx) / 0.032) ** 2 + ((v - 0.37) / 0.022) ** 2) <= 1.0)
                base_c[blush] = SKIN_BLUSH * shade
                base_c[brow] = HAIR_SHADE * shade
                base_c[eye] = EYE_INK
            smile = in_front & (np.abs(du) < 0.042) & (np.abs(v - (0.32 + 12.0 * (du * du))) < 0.011)
            base_c[smile] = EYE_INK * 1.2

        sub_c = color_buf[y0:y1+1, x0:x1+1]
        sub_a = alpha_buf[y0:y1+1, x0:x1+1]
        sub_g = grp_buf[y0:y1+1, x0:x1+1]
        sub_c[upd] = base_c[upd]
        sub_a[upd] = 1.0
        sub_d[upd] = zval[upd]
        sub_g[upd] = t.group if t.ink else 0

    # Delicate warm sepia MOONTOWN outlines (silhouette + major body part seams)
    mask_u8 = (alpha_buf > 0.5).astype(np.uint8)
    edge_sil = cv2.morphologyEx(mask_u8, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    gx_diff = np.zeros_like(mask_u8, dtype=bool)
    gy_diff = np.zeros_like(mask_u8, dtype=bool)
    gx_diff[:, 1:] = (grp_buf[:, 1:] != grp_buf[:, :-1]) & (grp_buf[:, 1:] > 0) & (grp_buf[:, :-1] > 0)
    gy_diff[1:, :] = (grp_buf[1:, :] != grp_buf[:-1, :]) & (grp_buf[1:, :] > 0) & (grp_buf[:-1, :] > 0)
    edge_ink = (edge_sil & (mask_u8 > 0)) | gx_diff | gy_diff
    color_buf[edge_ink] = color_buf[edge_ink] * 0.35 + INK * 0.65

    # Real matte MOONTOWN paper fiber grain overlay (title_paper_tex.png)
    paper_tex, _, _ = _get_char_textures()
    paper_tile = cv2.resize(paper_tex, (W, W), interpolation=cv2.INTER_LINEAR)
    color_buf = np.clip(color_buf * (0.68 + 0.32 * paper_tile), 0, 255)

    rgba = np.zeros((W, W, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(color_buf, 0, 255).astype(np.uint8)
    rgba[..., 3] = (alpha_buf * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").resize((out_sz, out_sz), Image.LANCZOS)


def main() -> None:
    if "--pilot" in sys.argv:
        # Render 8-col chars.png Row 0 format: [rr_L, rr_R, fr_L, fr_R, fl_L, fl_R, rl_L, rl_R]
        # Note: in our yaw formula, yaw=0 faces straight right? Check: +Y is character front, yaw=0 -> sy=0, y=t.v[:,1] (TOWARD viewer +Y!).
        # So yaw=-pi/4 => front-right (↘), yaw=-3*pi/4 => rear-right (↗), yaw=+pi/4 => front-left (↙), yaw=+3*pi/4 => rear-left (↖)
        m_L = build_joao_3d(stride=+1.0)
        m_P = build_joao_3d(stride=0.0)
        m_R = build_joao_3d(stride=-1.0)

        cell = 128
        z = 2
        bg = (232, 224, 206, 255)

        # Row 0: [rr_L, rr_R, fr_L, fr_R, fl_L, fl_R, rl_L, rl_R]
        # Row 1: 4-step walk cycle for front-right [Contact L, Passing, Contact R, Passing] (shows real knee/elbow bends!)
        strip = Image.new("RGBA", (8 * cell * z, 2 * cell * z), bg)
        draw = ImageDraw.Draw(strip)
        slots = [
            (m_L, math.radians(-125), "↗ L"),
            (m_R, math.radians(-125), "↗ R"),
            (m_L, math.radians(-50),  "↘ L"),
            (m_R, math.radians(-50),  "↘ R"),
            (m_L, math.radians(+50),  "↙ L"),
            (m_R, math.radians(+50),  "↙ R"),
            (m_L, math.radians(+125), "↖ L"),
            (m_R, math.radians(+125), "↖ R"),
        ]
        for i, (mesh, yaw, lbl) in enumerate(slots):
            sp = rasterize_char(mesh, yaw, out_sz=cell, ss=2).resize((cell * z, cell * z), Image.NEAREST)
            strip.alpha_composite(sp, (i * cell * z, 0))
            draw.text((i * cell * z + 8, 8), lbl, fill=(78, 56, 42, 255))

        cycle = [
            (m_L, math.radians(-78), "Side Contact L"),
            (m_P, math.radians(-78), "Side Passing"),
            (m_R, math.radians(-78), "Side Contact R"),
            (m_P, math.radians(-78), "Side Passing"),
            (m_L, math.radians(0),   "Front Contact L"),
            (m_P, math.radians(0),   "Front Passing"),
            (m_R, math.radians(0),   "Front Contact R"),
            (m_P, math.radians(180), "Back Passing"),
        ]
        for i, (mesh, yaw, lbl) in enumerate(cycle):
            sp = rasterize_char(mesh, yaw, out_sz=cell, ss=2).resize((cell * z, cell * z), Image.NEAREST)
            strip.alpha_composite(sp, (i * cell * z, cell * z))
            draw.text((i * cell * z + 8, cell * z + 8), lbl, fill=(78, 56, 42, 255))

        out_path = ROOT / "tools/out_3d_joao_walk_pilot.png"
        strip.save(out_path)
        print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
