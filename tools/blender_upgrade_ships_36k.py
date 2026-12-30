"""Upgrade ALL ship_*_blender.glb assets to STRICT >= 36,000 tris via SIMPLE subdivision!
Preserves 100% of sharp hull planks, castles, masts, spars, gunports, oars & billowing sail shapes
(ZERO Catmull-Clark rounding!). Prints before/after counts & hard-fails if any ship < 36,000 tris.

Usage:
  blender --background --python tools/blender_upgrade_ships_36k.py
"""
from __future__ import annotations

from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
GLB_DIR = ROOT / "web" / "assets" / "art" / "3d" / "glb"
MIN_TRIS = 36000


def _tri_count(o) -> int:
    return sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)


def _scene_tris() -> int:
    return sum(_tri_count(o) for o in bpy.context.scene.objects if o.type == "MESH")


def upgrade_ship_glb(path: Path) -> tuple[int, int]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    before = _scene_tris()
    cur = before

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    ordered = sorted([o for o in meshes if _tri_count(o) >= 4], key=_tri_count, reverse=True)

    for pass_idx in (1, 2, 3, 4):
        if cur >= MIN_TRIS:
            break
        for o in ordered:
            if cur >= MIN_TRIS:
                break
            cb = _tri_count(o)
            if cb == 0 or cb > 40000:
                continue
            sub = o.modifiers.new(f"SubShip36k_{pass_idx}", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = 1
            sub.render_levels = 1
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=sub.name)
            cur += (_tri_count(o) - cb)

    if cur < MIN_TRIS:
        raise RuntimeError(f"[REJECTED < {MIN_TRIS}] {path.name}: {cur} tris!")

    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    return before, cur


def main() -> None:
    ships = sorted(GLB_DIR.glob("ship_*_blender.glb"))
    print(f"=== Upgrading {len(ships)} ship GLBs to >= {MIN_TRIS} tris ===")
    for p in ships:
        before, after = upgrade_ship_glb(p)
        kb = p.stat().st_size // 1024
        print(f"[SHIP >=36K OK] {p.name:32s} {before:6d} -> {after:6d} tris ({kb:5d} KB)")
    print(f"[DONE] ALL {len(ships)} ships strictly >= {MIN_TRIS} tris!")


if __name__ == "__main__":
    main()
