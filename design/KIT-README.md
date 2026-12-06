# Liquid Glass — Creative Leaderboard Kit

A dependency-free static UI asset kit for a premium dark competitor-ad leaderboard. Extract the entire ZIP, keeping the folders intact, and open `mockup.html` in a modern browser. No build process or backend is required. Google Fonts are optional; offline fallbacks are included in the CSS.

## Design direction

Near-black, cool translucent surfaces, one muted mint UI accent, and restrained gold/silver/bronze reserved for the podium. Layer `mesh.svg` and the noise texture behind glass panels; use noise at approximately 3–6% opacity. SVGs are editable XML, with no embedded raster. The PNG is the sole raster asset.

Use `tokens.css` before `motion.css`. Apply `.motion-enter` to an outer wrapper with `--stagger-index: 0`, incrementing for each item, and `.motion-lift` to the inner card. Apply `.motion-shimmer` to a trophy wrapper. Toggle `.rank-changed` only when a rank changes. Reduced-motion preferences disable these effects. Icons can be inline SVG for `currentColor` styling or external images as in the demo. The neutral badge can be edited or overlaid with a rank number.

The mockup uses a conventional silver–gold–bronze podium layout and six fictional ads with illustrative product thumbnails and scores. Playback, filters, search and navigation are visual placeholders only; no actual competitor data is included. The HTML includes responsive CSS and a fallback for browsers without backdrop blur.

## Complete file manifest

- `README.md` — This manifest and usage guide.
- `backgrounds/mesh.svg` — Layered editable radial-gradient mesh, 1600 × 1000.
- `backgrounds/noise.png` — Repeatable 64 × 64 grayscale noise texture.
- `fonts.md` — Free font pairing and Google Fonts links.
- `icons/calendar.svg` — 24 × 24, 1.5px stroke calendar icon.
- `icons/clock.svg` — 24 × 24, 1.5px stroke clock icon.
- `icons/external-link.svg` — 24 × 24, 1.5px stroke external link icon.
- `icons/eye.svg` — 24 × 24, 1.5px stroke eye icon.
- `icons/filter.svg` — 24 × 24, 1.5px stroke filter icon.
- `icons/layers.svg` — 24 × 24, 1.5px stroke layers icon.
- `icons/new.svg` — 24 × 24, 1.5px stroke new icon.
- `icons/play.svg` — 24 × 24, 1.5px stroke play icon.
- `icons/rank-down.svg` — 24 × 24, 1.5px stroke rank down icon.
- `icons/rank-up.svg` — 24 × 24, 1.5px stroke rank up icon.
- `icons/search.svg` — 24 × 24, 1.5px stroke search icon.
- `mockup.html` — Responsive podium and six sample ads; no JavaScript or build step.
- `motion.css` — Four keyframes, stagger helpers and reduced-motion rules.
- `tokens.css` — Semantic color, glass, blur, radius, shadow, spacing, type and timing variables.
- `trophies/bronze.svg` — 96 × 96 metallic bronze trophy.
- `trophies/gold.svg` — 96 × 96 metallic gold trophy.
- `trophies/neutral-rank.svg` — Editable neutral 4+ badge.
- `trophies/silver.svg` — 96 × 96 metallic silver trophy.
