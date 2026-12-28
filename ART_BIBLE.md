# ART_BIBLE.md — *Uncharted Waters II* (`KouKai` Remaster · MOONTOWN)

> Production art guide and prompt specification for generating new portraits, scenes, buildings, ships, props, and UI ornaments with CODEX (`imagegen`). Keep strictly aligned with [DESIGN.md](./DESIGN.md).

## 1. Visual Pillar
**"16th-Century Editorial Maritime Atlas"** — Behance **MOONTOWN** visual language:
- Fine sepia brown dip-pen outlines (`#463a30`) with restrained cross-hatching.
- Sunlit washed, low-saturation **Morandi mineral gouache** fills (never neon, never cel-shaded anime).
- Crisp matte faceted paper / low-poly mosaic substrate where appropriate.
- High readability at native in-game screen resolution.

## 2. Approved Color Anchors (Morandi Gouache)
- Parchment / Highlight: `#ebe3d0` (cream), `#f9f3e6` (ivory)
- Antique Gold / Brass: `#dfc088` (amber), `#b89b6e` (muted gold), `#a68d68` (gold keyline)
- Water / Slate: `#607382` → `#42525f` (slate-blue UI), `#3f5a68` → `#536e7a` (battle sea swells)
- Accent Terracotta: `#a46a5a` → `#75493e` (muted terracotta), `#c87b69` (warning coral)
- Foliage / Sage: `#7d8f75` → `#586752`
- Ink / Sepia: `#463a30` (primary), `#6e6053` (secondary)

## 3. Asset-Class Specifications & Prompt Templates

### A. Characters & Port Sprites (`R01` Standard)
- **Reference anchor**: `R0` (João Franco) and `R1` (Catalina Erantz) in `web/assets/art/sheets/chars.png` (`1024×3200`, `8×25`).
- **Proportions**: Keep original head-to-body ratio and crisp silhouette readability on port cobblestones.
- **Walk cycle**: 4 distinct alternating frames per direction (`L-contact`, `L-pass`, `R-contact`, `R-pass`); `0px` vertical hop, `60/40` rhythm, `1/3` ease-out settle.
- **Cutout rule**: Border flood-fill `#FFFFFF` **plus** chroma-aware neutral-white interior gap clearing (e.g., between spears/ribbons/cheeks).

### B. Portraits & Event Illustrations
- **Style lock**: Classical European dip-pen & mineral gouache portrait/illustration on warm parchment tone.
- **Hard ban**: NO Japanese anime eyes, NO glossy plastic highlights, NO chibi proportions, NO invented unrelated characters (must match game heroes/NPCs).

### C. Ships (`sea_ships.png` / `sea_ships_nrm.png`)
- **Geometry**: 3D-modeled silhouette rendered at true 8/16-direction angles with matte MOONTOWN timber/sail texturing.
- **Waterline**: Median + Gaussian smoothed wet-timber submerged curve (no opaque white bottom foam noodle, no hard building ground-shadow).
- **Sail gaps**: Clear all enclosed pure-white `#FFFFFF` pixels inside sails/rigging.

### D. Naval Battle Sea (`web/assets/art/battle/sea_tex.png`)
- **Rule**: Seamless `512×512` faceted Morandi slate-blue swells with **zero** baked white/cream wave crests (only animated drifting current streaks move across the water).

### E. Classical UI Ornaments
- **Top crest**: `web/assets/art/ui/mt_ornament_crest.png` (`768×139` RGBA) — symmetrical twin Renaissance sea-nymphs flanking a scallop-shell compass rose.
- **4-corner flourishes**: `web/assets/art/ui/mt_ornament_corner_{tl,tr,bl,br}.png` (`256×256` RGBA) — Portuguese caravel, compass rose, scallop shell, pearl rosette, acanthus scrollwork.
- **Prompt suffix for new ornaments**:
  > *"Fine sepia brown dip-pen linework (#463a30) with restrained delicate cross-hatching, sunlit washed low-saturation Morandi mineral gouache (muted antique gold #b89b6e, dusty slate-blue #607382, faded terracotta #a46a5a, warm parchment cream #ebe3d0). Strictly isolated on pure flat solid white (#FFFFFF) background, no drop shadow, no parchment sheet, no text, no anime, no glossy 3D metal."*

## 4. Mandatory QA Gate Before Committing Any Art
1. Inspect cutouts against parchment AND dark slate backgrounds via `read_file` to verify zero white halos or enclosed white gaps.
2. Verify live in-game screenshot (`http://localhost:8080/`) with **0 console errors** and **0 HTTP >=400 asset failures**.
3. Check narrow viewport (`1024×700`) for modal crests/corners.
