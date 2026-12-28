"""Color-coded 3D forward-kinematic 4-frame walk cycle mannequin for Joao.

Purpose: Verify true human biomechanics BEFORE any MOONTOWN paint-over!
- LEFT limbs  (leg_L, arm_L): TEAL  (#2B8FA8)
- RIGHT limbs (leg_R, arm_R): CORAL (#D97A3E)
- Neutral torso/head/cape so limb alternation is 100% unmistakable.

Ground-plane locking:
- For every frame, the lowest point of the supporting foot is mathematically
  translated to z = 0.0 (zero floating, zero vertical hop bugs).

Usage:
  python tools/model_3d_joao_kinematic_walk.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import model_3d_char_moontown as base3d

# Unmistakable color coding for Left vs Right biomechanics verification
TEAL_LEFT = np.array([43, 143, 168], dtype=np.float32)       # LEFT leg & LEFT arm
TEAL_LEFT_BOOT = np.array([30, 108, 130], dtype=np.float32)  # LEFT boot
CORAL_RIGHT = np.array([217, 122, 62], dtype=np.float32)     # RIGHT leg & RIGHT arm
CORAL_RIGHT_BOOT = np.array([172, 86, 40], dtype=np.float32) # RIGHT boot

HEAD_NEUTRAL = np.array([232, 214, 190], dtype=np.float32)
HAIR_NEUTRAL = np.array([196, 152, 92], dtype=np.float32)
COAT_NEUTRAL = np.array([96, 102, 116], dtype=np.float32)
CAPE_NEUTRAL = np.array([154, 118, 104], dtype=np.float32)
RIBBON_NEUTRAL = np.array([72, 78, 92], dtype=np.float32)
SOLE_DARK = np.array([48, 44, 42], dtype=np.float32)


def _limb_points(side: float, hip_ang: float, knee_ang: float, foot_ang: float,
                 hip_x: float, hip_z: float, thigh_l=0.165, shin_l=0.165, foot_l=0.135):
    """Forward kinematics for a leg in character sagittal plane (+Y forward, +Z up).
    hip_ang > 0 swings thigh forward (+Y).
    knee_ang <= 0 bends shin backward (-Y, natural human knee!).
    """
    hip = np.array([side * hip_x, 0.0, hip_z], dtype=np.float64)
    knee = hip + np.array([0.0, math.sin(hip_ang) * thigh_l, -math.cos(hip_ang) * thigh_l])
    shin_abs = hip_ang + knee_ang
    ankle = knee + np.array([0.0, math.sin(shin_abs) * shin_l, -math.cos(shin_abs) * shin_l])
    toe = ankle + np.array([0.0, math.cos(foot_ang) * foot_l, math.sin(foot_ang) * foot_l])
    heel = ankle + np.array([0.0, -math.cos(foot_ang) * 0.055, -math.sin(foot_ang) * 0.055])
    return hip, knee, ankle, heel, toe


def build_kinematic_mannequin(pose_name: str) -> base3d.CharMesh:
    """Build one of 4 mathematically symmetric walk keyframes:
      - 'contact_L': LEFT (TEAL) forward planted, RIGHT (CORAL) back pushing off; RIGHT arm fwd, LEFT arm back
      - 'passing_L': LEFT (TEAL) straight supporting, RIGHT (CORAL) bent tucked passing; arms relaxed
      - 'contact_R': EXACT MIRROR — RIGHT (CORAL) forward planted, LEFT (TEAL) back; LEFT arm fwd, RIGHT arm back
      - 'passing_R': RIGHT (CORAL) straight supporting, LEFT (TEAL) bent tucked passing; arms relaxed
    """
    # Hip angle (+ fwd, - back), knee angle (<=0 backward bend), foot tilt (+ toe up, - toe down)
    POSES = {
        "contact_L": {
            "L": (0.58, -0.06, +0.16),   # TEAL forward, heel down, toe slightly up
            "R": (-0.52, -0.62, -0.35),  # CORAL back, knee bent, heel lifted
            "arm_L": (-0.48, +0.20),     # TEAL arm relaxed back
            "arm_R": (+0.54, +0.72),     # CORAL arm bent forward across lower chest
            "twist": -0.09,              # subtle shoulder counter-twist
            "lean": +0.06,               # slight natural forward lean
        },
        "passing_L": {
            "L": (0.03, -0.04, 0.00),    # TEAL straight vertical supporting under hip
            "R": (0.14, -0.92, -0.18),   # CORAL bent & lifted passing cleanly past left ankle
            "arm_L": (-0.06, +0.18),     # arms relaxed near torso
            "arm_R": (+0.06, +0.22),
            "twist": 0.0,
            "lean": +0.02,
        },
        "contact_R": {
            "L": (-0.52, -0.62, -0.35),  # TEAL back, knee bent, heel lifted
            "R": (0.58, -0.06, +0.16),   # CORAL forward, heel down, toe slightly up
            "arm_L": (+0.54, +0.72),     # TEAL arm bent forward across lower chest
            "arm_R": (-0.48, +0.20),     # CORAL arm relaxed back
            "twist": +0.09,
            "lean": +0.06,
        },
        "passing_R": {
            "L": (0.14, -0.92, -0.18),   # TEAL bent & lifted passing cleanly past right ankle
            "R": (0.03, -0.04, 0.00),    # CORAL straight vertical supporting under hip
            "arm_L": (+0.06, +0.22),
            "arm_R": (-0.06, +0.18),
            "twist": 0.0,
            "lean": +0.02,
        },
    }
    p = POSES[pose_name]
    hip_x = 0.115
    raw_hip_z = 0.36
    sole_r = 0.052

    # Compute exact leg points BEFORE grounding
    l_pts = _limb_points(-1.0, *p["L"], hip_x, raw_hip_z)
    r_pts = _limb_points(+1.0, *p["R"], hip_x, raw_hip_z)
    # Lock the lowest point of EITHER boot sole strictly to z = 0.0!
    min_z = min(
        l_pts[3][2] - sole_r, l_pts[4][2] - sole_r,
        r_pts[3][2] - sole_r, r_pts[4][2] - sole_r,
    )
    dz = -min_z
    hip_z = raw_hip_z + dz
    l_hip, l_knee, l_ankle, l_heel, l_toe = _limb_points(-1.0, *p["L"], hip_x, hip_z)
    r_hip, r_knee, r_ankle, r_heel, r_toe = _limb_points(+1.0, *p["R"], hip_x, hip_z)

    m = base3d.CharMesh()

    # --- 1. LEGS (color-coded TEAL=LEFT, CORAL=RIGHT) ---
    for hip, knee, ankle, heel, toe, c_leg, c_boot in (
        (l_hip, l_knee, l_ankle, l_heel, l_toe, TEAL_LEFT, TEAL_LEFT_BOOT),
        (r_hip, r_knee, r_ankle, r_heel, r_toe, CORAL_RIGHT, CORAL_RIGHT_BOOT),
    ):
        g_l = m.next_group()
        m.add_capsule(hip, knee, 0.072, 0.062, c_leg, sides=10, group=g_l, ink=True)
        m.add_capsule(knee, ankle, 0.064, 0.060, c_leg, sides=10, group=g_l, ink=True)
        # Boot cuff & foot capsule
        m.add_capsule(ankle + np.array([0, 0, 0.04]), ankle, 0.072, 0.068, c_boot, sides=10, group=m.next_group(), ink=True)
        m.add_capsule(heel, toe, sole_r, sole_r * 0.96, c_boot, sides=10, group=m.next_group(), ink=True)
        # Thin dark sole underside for crystal-clear ground contact read
        m.add_capsule(heel + np.array([0, 0, -0.024]), toe + np.array([0, 0, -0.024]),
                      sole_r * 0.62, sole_r * 0.60, SOLE_DARK, sides=8, group=g_l, ink=False)

    # --- 2. TORSO / FLARED COAT (open enough at hem so thighs stay clearly visible!) ---
    lean_y = p["lean"] * 0.35
    g_coat = m.next_group()
    m.add_lathe([
        (hip_z + 0.00, 0.22, 0.175),
        (hip_z + 0.16, 0.19, 0.155),
        (hip_z + 0.36, 0.155, 0.135),
        (hip_z + 0.50, 0.14, 0.125),
    ], 0.0, lean_y * 0.4, COAT_NEUTRAL, sides=16, group=g_coat, ink=True)

    # Cape (compact so shoulders/elbows read super clearly) + solid dark collar closing neck gap
    g_cape = m.next_group()
    m.add_lathe([
        (hip_z + 0.30, 0.245, 0.20),
        (hip_z + 0.42, 0.205, 0.175),
        (hip_z + 0.50, 0.15, 0.135),
    ], 0.0, lean_y * 0.7 - 0.01, CAPE_NEUTRAL, sides=16, group=g_cape, ink=True)
    m.add_sphere((0, lean_y * 0.75, hip_z + 0.51), 0.14, 0.13, 0.08, COAT_NEUTRAL * 0.88, segs=12, rings=6, group=g_cape, ink=True)

    # --- 3. HEAD (exact ~2.1 heads-tall chibi ratio matching v1.0-pre-moontown chars.png!) ---
    head_z = hip_z + 0.74
    g_head = m.next_group()
    m.add_sphere((0, lean_y + 0.01, head_z), 0.335, 0.305, 0.295, HEAD_NEUTRAL,
                 segs=20, rings=14, group=g_head, ink=True, is_head=True)
    # Neutral fuller hair crown & simple back ribbon indicator
    m.add_sphere((0, lean_y - 0.055, head_z + 0.095), 0.365, 0.325, 0.275, HAIR_NEUTRAL,
                 segs=16, rings=10, group=m.next_group(), ink=True)
    sway_r = -0.05 if "contact" in pose_name else 0.0
    m.add_cone_tuft((0, lean_y - 0.32, head_z - 0.16),
                    (0.0, lean_y - 0.48, head_z - 0.21 + sway_r * 0.4),
                    (0.0, lean_y - 0.62, head_z - 0.29 + sway_r),
                    0.052, 0.030, RIBBON_NEUTRAL, sides=6, group=m.next_group(), ink=True)

    # --- 4. ARTICULATED ARMS (color-coded TEAL=LEFT, CORAL=RIGHT, with shoulder twist!) ---
    twist = p["twist"]
    for side, (sh_ang, el_bend), c_arm in (
        (-1.0, p["arm_L"], TEAL_LEFT),
        (+1.0, p["arm_R"], CORAL_RIGHT),
    ):
        # Slight horizontal shoulder forward/back twist
        sh_y = lean_y * 0.7 + side * twist * 0.12
        sh = np.array([side * 0.20, sh_y, hip_z + 0.46])
        upper_l = 0.20
        fore_l = 0.19
        elbow = sh + np.array([side * 0.038, math.sin(sh_ang) * upper_l, -math.cos(sh_ang) * upper_l])
        hand = elbow + np.array([side * 0.012, math.sin(sh_ang + el_bend) * fore_l, -math.cos(sh_ang + el_bend) * fore_l])
        g_a = m.next_group()
        m.add_capsule(sh, elbow, 0.064, 0.055, c_arm, sides=10, group=g_a, ink=True)
        m.add_capsule(elbow, hand, 0.054, 0.048, c_arm, sides=10, group=g_a, ink=True)
        m.add_sphere(hand, 0.056, 0.054, 0.054, c_arm * 1.12, segs=8, rings=6, group=m.next_group(), ink=True)

    return m


def main() -> None:
    pose_order = ["contact_L", "passing_L", "contact_R", "passing_R"]
    pose_labels = ["1. Contact L (TEAL fwd)", "2. Passing L (TEAL stand)", "3. Contact R (CORAL fwd)", "4. Passing R (CORAL stand)"]
    views = [
        ("SIDE (→)", math.radians(-90)),
        ("FRONT-RIGHT (↘)", math.radians(-48)),
        ("REAR-RIGHT (↗)", math.radians(-128)),
    ]

    meshes = {pn: build_kinematic_mannequin(pn) for pn in pose_order}

    cell = 256
    pad_top = 34
    sheet = Image.new("RGBA", (cell * 4, (cell * len(views)) + pad_top), (242, 236, 224, 255))
    draw = ImageDraw.Draw(sheet)

    # Clear header legend
    draw.rectangle([16, 8, 34, 24], fill=(43, 143, 168, 255), outline=(60, 48, 38, 255))
    draw.text((40, 10), "LEFT (leg_L / arm_L) = TEAL", fill=(40, 36, 32, 255))
    draw.rectangle([260, 8, 278, 24], fill=(217, 122, 62, 255), outline=(60, 48, 38, 255))
    draw.text((284, 10), "RIGHT (leg_R / arm_R) = CORAL", fill=(40, 36, 32, 255))
    draw.text((540, 10), "Red line = exact z=0 ground plane (0px hop)", fill=(168, 62, 52, 255))

    for r_idx, (v_label, yaw) in enumerate(views):
        y0 = pad_top + r_idx * cell
        # Draw subtle ground baseline (exact projection of z=0 is y ≈ 0.89 * cell)
        gy = y0 + int(cell * 0.89)
        draw.line([(0, gy), (sheet.width, gy)], fill=(184, 74, 62, 200), width=2)
        for c_idx, pn in enumerate(pose_order):
            sp = base3d.rasterize_char(meshes[pn], yaw, out_sz=cell, ss=2)
            sheet.alpha_composite(sp, (c_idx * cell, y0))
            if r_idx == 0:
                draw.text((c_idx * cell + 8, y0 + 6), pose_labels[c_idx], fill=(56, 46, 38, 255))
        draw.text((8, y0 + cell - 20), v_label, fill=(56, 46, 38, 255))

    out_path = ROOT / "tools/out_3d_joao_kinematic_4frame_color.png"
    sheet.save(out_path)
    print(f"Saved {out_path} ({sheet.size})")


if __name__ == "__main__":
    main()
