# DESIGN.md — *Uncharted Waters II* (`KouKai` Remaster · MOONTOWN Edition)

> Single source of truth for visual art direction, UI tokens, typography, materials, ornaments, and anti-pattern guardrails across Antigravity and CODEX.

## 1. Aesthetic Stance
- **Direction**: Behance **MOONTOWN** editorial nautical illustration — fine sepia dip-pen linework, restrained cross-hatching, sunlit washed **Morandi mineral gouache**, frosted low-poly faceted mosaic textures, and pure transparent in-game HUD overlays.
- **Era & Mood**: 16th-century Age-of-Discovery cartography fused with crisp modern editorial typography (think *Pentiment* / archival maritime atlas).

## 2. Design Tokens (synced with `web/src/ui/theme/21_moontown_system.css`)

```yaml
colors:
  cream: "#ebe3d0"        # Keyline rings, subtle frame highlights
  ivory: "#f9f3e6"        # Primary HUD text over game canvas
  amber: "#dfc088"        # Key numbers, active indicators, clock, wind/current readouts
  alert: "#c87b69"        # Low durability/crew warnings, high price arrow
  ink: "#463a30"          # Primary text on parchment modals/dialogs & outer hairlines
  ink_soft: "#6e6053"     # Eyebrow labels, secondary metadata
  gold_line: "#a68d68"    # Double-keyline frame borders, dividers
  morandi:
    umber_hi: "#7a6d5e"
    umber_lo: "#574c40"
    slate_hi: "#607382"   # Primary action / Move medallion
    slate_lo: "#42525f"
    terra_hi: "#a46a5a"   # Attack / Primary modal button / Enemy pips
    terra_lo: "#75493e"
    sage_hi: "#7d8f75"    # Healthy bars / Low price arrow
    sage_lo: "#586752"

typography:
  title: '"Noto Serif SC", "EB Garamond", Georgia, serif'      # 700, tracking 0.12-0.16em
  numerals: '"EB Garamond", "Noto Serif SC", Georgia, serif'   # 600-700, tabular-nums lining-nums
  ui_micro: '"PingFang SC", "Noto Sans SC", "Microsoft YaHei", system-ui, sans-serif'
  bundled_woff2:
    - web/src/ui/fonts/NotoSerifSC-Regular.woff2
    - web/src/ui/fonts/NotoSerifSC-Bold.woff2
    - web/src/ui/fonts/EBGaramond-SemiBold.woff2
    - web/src/ui/fonts/EBGaramond-Bold.woff2

motion:
  entrance: "220ms cubic-bezier(.22, 1, .36, 1)"  # transform + opacity only
  damping: "260-280ms cubic-bezier(.22, 1, .36, 1)"
  reduced_motion: "respected via @media (prefers-reduced-motion: reduce)"

textures_and_ornaments:
  mosaic_dark: web/assets/art/ui/mt_mosaic_dark.png          # 256x256 seamless frosted Voronoi
  mosaic_light: web/assets/art/ui/mt_mosaic_light.png        # 256x256 seamless frosted parchment
  paper_grain: web/assets/art/ui/title_paper_tex.png         # Global multiply cohesion layer (0.045 opacity)
  crest: web/assets/art/ui/mt_ornament_crest.png             # 768x139 twin sea-nymph cartouche crest
  corners: web/assets/art/ui/mt_ornament_corner_{tl,tr,bl,br}.png  # 256x256 caravel/compass/acanthus corners
  battle_sea: web/assets/art/battle/sea_tex.png              # 512x512 crest-free faceted Morandi slate-blue sea
```

## 3. HUD Layering Architecture (`L0 / L1 / L2`)
- **L0 — Pure Graphics**: Compass dials, wind/current pointers, slim keylined gauges, Sea top-right **7 vertical gauge bars** (`转向 / 推进 / 耐久 / 吃水 / 瞭望 / 水手 / 状态`).
- **L1 — Pure Transparent Typography**: **NO** background slab, **NO** semi-transparent mist box, **NO** 4-way black gamer stroke. Legibility comes purely from `--mt-shadow-text` over the live canvas.
- **L2 — Interactive Medallions & Pills**: Matte circular medallions with frosted low-poly grain, cream+sepia double keyline, bottom diamond gem pin, and explicit **5-state signifiers** (Default / Hover / Active / Selected / Disabled slate-hatch).
- **Convergence**:
  - Top toolbar `#uw2-topbar` collapses to one fixed top-right `☰` circular medallion (hover expands).
  - Port facilities collapse to one bottom-left circular medallion (hover expands `6×2` staggered circular icons).
- **Battle HUD Layout**:
  - Top-left: Ship name, ally/enemy count + **diamond fleet pips**, Morandi durability/crew bars, turn/prop/ammo (no duplicate wind or clock).
  - Top-center: 6 circular command medallions (`移动` slate-blue, `攻击` terracotta, others umber).
  - Top-right: `战场态势` double-bezel minimap with `margin-right: 48px` clearing `☰`.
  - Bottom-left: **风向** dial + value, **海流** dial + value, and frosted **时间** clock pill.

## 4. Classical Frame Ornaments (Modals & Dialogs)
- **`.uw2-modal` / `.uw2-float-panel`** (scoped with **`html body`** because modals mount outside `#uw2-stage`): frosted light mosaic, double gold/sepia keyline, centered header diamond divider, **`mt_ornament_crest.png`** twin sea-nymph crest (`top: -42px`), and 4-corner **`mt_ornament_corner_*.png`** flourishes (`inset: -14px`).
- **`.uw2-dialog-floating` / `.uw2-dialog`**: same classical parchment frame at scaled proportions (`crest top: -31px`, `corners inset: -11px`).
- Interior modal sub-cards use flat translucent washes + bottom hairline dividers ("de-boxed" editorial hierarchy).

## 5. Character & Maritime Art Standards
- **Port Sprites**: All 12 playable/NPC character rows unified to **`R01`** (`João / Catalina`) style (`8×25`, `chars.png` / `chars_nrm.png`). Walk animation: `0px` hop, `60/40` rhythm, `1/3` ease-out settle.
- **Ships**: Enclosed pure-white sail gaps cleared; smooth median+Gaussian wet-timber waterline (no white foam noodle, no hard building ground shadow).
- **Naval Battle Sea**: Zero baked static wave crests; only animated wind/current streaks drift across the faceted slate-blue hex ocean.

## 6. Anti-Pattern Blacklist (NEVER Reintroduce)
- NO anime/chibi/glossy cel-shaded portraits or illustrations.
- NO boxed opaque parchment slabs or semi-transparent mist backdrops on in-game HUD corners.
- NO 4-way white-text hard black outlines.
- NO fake RPG heart/moon bars or hand-drawn SVG minimap/sea/battle mockups.
- NO static white/cream wave crests baked into `sea_tex.png`.
- NO staging unrelated `web/assets/presets/*` files in git commits.
