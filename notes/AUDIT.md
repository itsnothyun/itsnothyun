# Audit: devault ASCII art generator (clean-room notes)

The reference is the [devault ASCII art generator](https://devault.design/ascii-art-generator/)
and its library item `#u-pa7qt6jf`, a 10 s, 1920×1080 "Letter tiles" video. It shows two
white fantail goldfish with orange head caps, black eyes and long fan tails with peach
rays, swimming and turning across a black background. The video is made of square tiles
separated by thin dark grid lines. The orange tiles carry dark `% $ X S #` glyphs, and a
few white tiles carry pastel speckle glyphs. Frames were looked at during the study but
are not kept in this repo.

## Method

- **Capture (2026-12-01).** Headless Chrome loaded four pages and recorded every
  HTML/CSS/JS response: `/`, `/ascii-art-generator/`, `/library/` and `/app/`. Lazy chunk
  references (`_next/static/chunks/*`, `assets/*-hash.js`) were then followed with curl
  until a round found nothing new. That took 2 rounds and added 4 chunks, 48 files in all.
- **Beautify.** Everything was run through prettier 3.3.3.
- **Where the copies live.** The captured and beautified files stay in the session
  scratchpad, outside git. Line refs below use the path `pretty/<host>/<path>`.
- **REA.** `rea analyze-javascript-application` (6.7.0) ran over `engine` and `field`. It
  produced an 11 MB semantic graph aimed at Electron surfaces such as IPC and preload,
  with nothing useful on rendering, so all findings below come from reading the code.
- **Clean room.** Only mechanisms and numbers were learned. The profile's
  `scripts/scenes.py` is our own Python and copies no code.

**Not found anywhere in the shipped code:** a koi or swimmer simulation, Lenis, GSAP
`CustomEase`, `SplitText`, or a 60 Hz accumulator. Searches for `xzXZ`, `koi`, `swimmer`,
`CustomEase`, `Lenis`, `SplitText`, `0.625` and `lerp` all came back empty. The goldfish in
the library is a pre-rendered MP4 made with the "Letter tiles" look, not a live creature.
The owner's prompt therefore describes a system beyond what devault ships, and we treat
it as technique guidance.

## 1. "Letter tiles" look (`pretty/devault.design/ascii-art-generator/assets/engine-DUg6w3E3.js`)

| Mechanism | Where | Parameters |
|---|---|---|
| Style table | `:35-41` | `id: tiles`, `kind: tiles`, ramp `@#8XS%t;:`, dense to sparse, plus extras `.',\`` (`:622`, `:723`) |
| Per-pixel luma | `:316-319` | Rec.601: `0.299R + 0.587G + 0.114B`. Histogram for auto-levels at 1% and 99% (`:321-334`, minimum spread 0.08) |
| Tone curve | `:335-345` | Contrast `2^(c/50)`, brightness `b/200`, gamma `1/max(.05,g)`, clamped |
| Hash | `:237-240` | `fract(sin(x·127.1 + 311.7)·43758.5453)`, used for every jitter |
| Shimmer | `:413-418` (braille `:400`) | `c += U·(0.22·sin(t·2.2 + hash·2π) + 0.14·sin(t·1.3 + col·.17 + row·.11))` |
| Glyph pick in tiles | `:466-470` | Per-tick jitter `(hash(n·.37 + floor(t·6)·5.1) − .5)·0.06` (6 Hz). Per-tile fixed offset `floor(hash(n·1.337 + .5)·3) − 1`, i.e. −1, 0 or +1. Index `floor((1 − c)·V) + offset` |
| Soft cells | `:504-519` | When `a < 0.6·tileSoft`, no tile is drawn, only a thin glyph: `:` or `;` when `a ≥ 0.4·soft`, otherwise one of `.',\`` |
| Accent specks | `:498-503`, `:527-529` | `y = hash(n·.731 + floor(t·2.4 + (n%997)/97)·13.17)`. With `y < .09·accent` the ink takes an accent colour from palette `u` (`:163-171`), whose 7 colours are orange, red, purple, cyan, green, blue and yellow |
| Ink colour | `:493` (tile luma), `:522-534` | Light ink when luma ≤ 0.42 (`tileInk auto`), else dark: `(238,236,230)` or `(14,15,19)`. Ink flips to the opposite with chance `.04·tileFlip` |
| Tile grid | `:378-380` | A background quad per cell, white at alpha `14·min(1, gap/30)` |
| Tile atlas | `:709-728` (inset at `:710`) | Inset `e = cell·0.24·gap/100`, a filled rect, a 1 px top/left bevel (`cell/14`), glyphs at 600 weight and 0.74 of cell height |
| Defaults | `:2135-2140` | `cols 130`, `tileGap 30`, `tileSoft 50`, `tileInk auto`, `tileAccent 100`, `tileFlip 100` |
| Particle sparks (WebGL) | `:1110-1135` | `life = fract(t·(0.1 + r1·0.22) + r2)`, `ease = life²`, `alpha = (1 − life)·smoothstep(0, .06, life)`, each point breathing on a sine |
| Dither shimmer | `:934-935` | Pattern shifts `floor(t·12·shimmer)` times a second |

## 2. Landing ASCII field (`pretty/devault.design/ascii-art-generator/assets/field-DwQioBbj.js`)

| Mechanism | Where | Parameters |
|---|---|---|
| Glyph pairs | `:1-49` | 47 pairs (`p/q`, `b/d`, `6/9`, `{/}` and so on). Each cell flips between its pair |
| Cell table | `:50-74` | A 34 px cell over an 18 × 10 tile (612 × 340). Seeded LCG (`1664525`, `1013904223`, seed 20261023) gives each cell alpha `.1–.4`, a 4% chance of a block, period 380–1000 ms and a phase |
| Redraw cadence | `:110-112` | The tile is rebuilt only when `floor(t/90 ms)` changes, a quantised ~11 Hz, then tiled with `createPattern` |
| Drift | `:113-123` | The pattern scrolls at `18 px/s` in x and `−28 px/s` in y, wrapped modulo the tile |
| Performance gates | `:79`, `:137-143` | `prefers-reduced-motion` freezes the flip. An IntersectionObserver pauses rAF off-screen. DPR capped at 2 |
| Colour | `:58-60` | Lavender `208,188,247`, or `70,58,150` on the light theme |

## 3. Landing motion (`pretty/devault.design/ascii-art-generator/assets/landing-CbO0SHGh.js`)

| Mechanism | Where | Parameters |
|---|---|---|
| Eases | `:20-24` | `easeInOutCubic` (`e<.5 ? 4e³ : 1−(−2e+2)³/2`) and `easeOutCubic` (`1−(1−e)³`) |
| Before/after slider tween | `:51-71` | rAF tween. A "sweep" goes to 100% over 2200 ms in-out, then settles to the target over 900 ms out |
| Counter count-up | `:113-130` | 1500 ms with `easeOutCubic` |
| Font gate | `:1134` | Reveal after `document.fonts.ready` |

## What we took (and what we didn't)

| From | Applied in `scripts/scenes.py` |
|---|---|
| Hash-based, stable per-tile jitter (engine `:237`, `:466-468`) | A per-tile `_tile_rand`, so the texture stays the same from frame to frame. Shimmer is re-rolled only every 3rd frame, a quantised update like engine `floor(t·6)` and field `90 ms` |
| Ramp index plus a −1/0/+1 per-tile offset (`:468-470`) | Our ramp is `:;+*xzXZ%#&@`, indexed by `pow(v, 1.5)` with a hash jitter, and the eye always gets `@` |
| Soft cells as thin glyphs, no tile (`:504-519`) | Low-coverage fringe cells draw `.',\`` specks without a tile |
| Accent specks (`:498-503`, `:527`) | 4% of light tiles get an accent-colour glyph |
| Ink by luminance (`:493`, `:522`) | Ink is chosen by luminance, with Rec.709 weights as the brief asks |
| Spark life curve (`:1121-1133`) | The wake, bubble and ripple glyphs change by life fraction and fade as `(1 − life)·smoothstep(0, .06, life)` |
| Field drift and quantised flips | The water motes and the 13 s current that sways everything |
| Reduced motion, pausing off-screen | `@media (prefers-reduced-motion: reduce)` stops every animation and shows a still fish. Off-screen pausing is the browser's job inside `<img>` |

Not applicable in a GitHub `<img>` SVG, which allows no JS and no input: rAF loops,
pointer and typing input, IntersectionObserver, canvas atlases and `createImageBitmap`. We
precompute the equivalent instead: the tile sheet becomes `<defs>` frames drawn with
`<use>`, and the rAF simulation becomes keyframes baked from a 60 Hz simulation.
