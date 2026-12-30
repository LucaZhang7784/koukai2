"""Upgrade ALL 14 Major Ports (Capitals u Commerce>600 or Industry>600) to >= 128,000 tris!
Applies crisp SIMPLE subdivision (ZERO Catmull-Clark bread-loaf rounding!) to the approved bespoke
architecture, roofs, domes, terrain & props before 2048x2048 Cycles OptiX GI + Soft Sepia Ink bake.

Usage:
  blender --background --python tools/blender_upgrade_majors_128k.py -- 000 001 002 004 008
"""
from __future__ import annotations

import sys
from pathlib import Path
import bpy

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import blender_bake_lisbon_diorama as lb
import blender_bake_showcase_3 as s3
import blender_bake_hd_batch1 as h1
import blender_bake_hd_batch2 as h2
import blender_bake_hd_batch3 as h3
import blender_bake_hd_batch4 as h4
import blender_bake_hd_batch5 as h5

PREVIEW_DIR = Path(r"C:\Users\zhang.luca\.gemini\antigravity\brain\452fbfc0-68eb-41a3-8281-173c8b275a7d\demos")
TARGET_TRIS = 128000


def _upsample_mesh_list_simple(mesh_objs, target_tris: int = TARGET_TRIS):
    """Apply SIMPLE subdivision (preserves crisp architectural edges!) until total >= target_tris."""
    def _count(o):
        return sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)

    cur = sum(_count(o) for o in mesh_objs)
    if cur >= target_tris:
        print(f"[128K OK ALREADY] {cur} tris")
        return

    # Sort descending by existing face count (subdivide biggest architectural/terrain/roof meshes first)
    ordered = sorted([o for o in mesh_objs if o.type == "MESH" and _count(o) >= 16], key=_count, reverse=True)
    for pass_idx in (1, 2):
        for o in ordered:
            if cur >= target_tris:
                break
            c_before = _count(o)
            if c_before == 0 or c_before > 80000:
                continue
            sub = o.modifiers.new(f"Sub128k_{pass_idx}", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = 1
            sub.render_levels = 1
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=sub.name)
            c_after = _count(o)
            cur += (c_after - c_before)
        if cur >= target_tris:
            break
    print(f"[128K UPSAMPLED] total={cur} tris (target>={target_tris})")


_orig_bake = s3.bake_export_2k_ink
_CURRENT_PORT = {"id": "000"}


def _wrapped_bake(all_objs, out_glb: Path, out_atlas: Path, preview_png: Path, cam_loc=(-8.8, -14.2, 6.8), cam_target=(0.0, 0.25, 2.35), min_tris: int = TARGET_TRIS):
    mesh_objs = [o for o in all_objs if o.type == "MESH"]
    _upsample_mesh_list_simple(mesh_objs, TARGET_TRIS)
    major_png = PREVIEW_DIR / f"major_{_CURRENT_PORT['id']}.png"
    _orig_bake(all_objs, out_glb, out_atlas, major_png, cam_loc=cam_loc, cam_target=cam_target, min_tris=TARGET_TRIS)


s3.bake_export_2k_ink = _wrapped_bake


def _build_000_lisbon_128k():
    """Lisbon (000) upgraded to >=128k tris via SIMPLE subdivision on approved Belém Tower diorama."""
    orig_be = lb.bake_and_export

    def _wrapped_lisbon_be(all_objs):
        mesh_objs = [o for o in all_objs if o.type == "MESH"]
        _upsample_mesh_list_simple(mesh_objs, TARGET_TRIS)
        lb.OUT_PREVIEW = PREVIEW_DIR / "major_000.png"
        orig_be(all_objs)
        # Verify final GLB object polycount >= 128k
        total = sum(max(0, len(p.vertices) - 2) for o in bpy.context.scene.objects if o.type == "MESH" for p in o.data.polygons)
        if total < TARGET_TRIS:
            raise RuntimeError(f"[REJECTED <128k] port_000_lisbon_baked.glb: {total} tris!")
        print(f"[GOLD >=128000 OK] port_000_lisbon_baked.glb ({total} tris)")

    lb.bake_and_export = _wrapped_lisbon_be
    try:
        lb.build_lisbon_diorama()
    finally:
        lb.bake_and_export = orig_be


BUILDERS = {
    "000": _build_000_lisbon_128k,
    "001": h1.build_001,
    "002": s3.build_002_istanbul,
    "004": h3.build_004,
    "008": h2.build_008,
    "009": h1.build_009,
    "010": h2.build_010,
    "013": h2.build_013,
    "016": h2.build_016,
    "018": h2.build_018,
    "029": h2.build_029,
    "032": h4.build_032,
    "033": h2.build_033,
    "035": h5.build_035,
}


if __name__ == "__main__":
    argv = sys.argv
    if "--" in argv:
        ids = argv[argv.index("--") + 1:]
    else:
        ids = list(BUILDERS.keys())
    for pid in ids:
        if pid not in BUILDERS:
            raise KeyError(f"Unknown major port id: {pid}")
        print(f"=== Upgrading Major Port {pid} to >=128,000 tris ===")
        _CURRENT_PORT["id"] = pid
        BUILDERS[pid]()
    print(f"[DONE] Upgraded major ports: {', '.join(ids)}")
