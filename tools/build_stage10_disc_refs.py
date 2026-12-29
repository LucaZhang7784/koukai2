"""Pack the original discovery art into exact, borderless Stage 10 references."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image


TOOLS = Path(__file__).resolve().parent
BACKUP = TOOLS / "backup_stage9_20261224_125431"
MANIFEST = TOOLS / "stage10_disc_manifest.json"
CELL_SIZE = 256
GRID_SIZE = 3
SLOTS = GRID_SIZE * GRID_SIZE
FILL = (0xEF, 0xE3, 0xCA)


def source_groups() -> tuple[tuple[str, tuple[Path, ...]], ...]:
    disc_dir = BACKUP / "discoveries"
    disc = tuple(disc_dir / f"disc_{index:03d}.png" for index in range(85))
    gdisc = tuple(sorted((BACKUP / "gaiden" / "discoveries").glob("*.png")))
    if len(gdisc) != 90:
        raise ValueError(f"Expected 90 Gaiden discovery images, found {len(gdisc)}")
    return (("disc", disc), ("gdisc", gdisc))


def checked_image(path: Path) -> Image.Image:
    with Image.open(path) as source:
        if source.size != (CELL_SIZE, CELL_SIZE) or source.mode != "RGB":
            raise ValueError(f"Expected 256x256 RGB image: {path}")
        return source.copy()


def build() -> None:
    manifest: dict[str, list[str | None]] = {}
    for group, sources in source_groups():
        for offset in range(0, len(sources), SLOTS):
            sheet_number = offset // SLOTS + 1
            sheet_name = f"ref_stage10_{group}_{sheet_number:02d}.png"
            sheet = Image.new("RGB", (GRID_SIZE * CELL_SIZE,) * 2, FILL)
            names: list[str | None] = []
            for slot in range(SLOTS):
                index = offset + slot
                if index >= len(sources):
                    names.append(None)
                    continue
                source = sources[index]
                sheet.paste(checked_image(source),
                            ((slot % GRID_SIZE) * CELL_SIZE,
                             (slot // GRID_SIZE) * CELL_SIZE))
                names.append(source.name)
            sheet.save(TOOLS / sheet_name)
            manifest[sheet_name] = names

    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
