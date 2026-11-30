# Animation notes: the hero fish

The hero background (`scripts/scenes.py`, `goldfish()`) is procedural: the daily job
rebuilds it from code. It ships as one SVG that GitHub shows through `<img>`, so there is
no JavaScript. Everything moves with CSS keyframes, and the file has to stay small.

## What we read

| Topic | Source | Taken from it |
|---|---|---|
| Carangiform swimming | [Larger wavelengths suit the hydrodynamics of carangiform swimmers (arXiv 2010.04748)](https://arxiv.org/pdf/2010.04748), [How fish power swimming: 3D CFD (arXiv 1812.02410)](https://arxiv.org/pdf/1812.02410), [Optimal undulating swimming (arXiv 1604.01065)](https://arxiv.org/pdf/1604.01065), [PMC3851150](https://pmc.ncbi.nlm.nih.gov/articles/PMC3851150) | The body midline follows a travelling wave `h(s,t) = A(s)·sin(ωt − k·s)`. The amplitude envelope `A(s)` is quadratic, from Videler & Hess's saithe data, roughly `0.02 − 0.08s + 0.16s²` of body length: the head barely moves and the tail swings most. The wavelength is about one body length. |
| Procedural creatures (spine chains) | [argonautcode/animal-proc-anim](https://github.com/argonautcode/animal-proc-anim) (the "argonaut" video), [ChucK fish example built on it](https://chuck.cs.princeton.edu/chugl/examples/deep/fish.ck), [80.lv: a fish that moves using simple physics](https://80.lv/articles/this-fish-moves-using-simple-physics-math), [davidroman0o aquarium-fish-procedural](https://awesome.ecosyste.ms/projects/github.com%2Fdavidroman0o%2Faquarium-fish-procedural) | The spine is a chain of joints, each held a fixed distance from the one before. The body and fins hang off the spine, and the fins trail the body. |
| Steering and paths | [Nature of Code: Autonomous Agents](https://natureofcode.com/autonomous-agents/), [Reynolds 1999, Steering Behaviors for Autonomous Characters](https://ics-websites.science.uu.nl/docs/vakken/mcrws/papers_new/Reynolds%20-%201999%20-%20Steering%20behaviors%20for%20autonomous%20characters.pdf) | Steering is desired velocity minus current velocity, and a vehicle faces the way it is moving. We bake this ahead of time: each fish's heading is the slope of its own path, capped at ±16°. |
| Smooth motion in SVG/CSS | [W3C Motion Path](https://www.w3.org/TR/motion-1/), [Codrops: Motion paths, past, present and future](https://tympanus.net/codrops/2019/12/03/motion-paths-past-present-and-future/), [Motion: SVG animation](https://motion.dev/docs/svg-animation), [caniuse: CSS motion path](https://caniuse.com/css-motion-path) | `offset-path` and SMIL `animateMotion rotate="auto"` can both move a shape along a path, but SMIL is no longer being developed, and in SVG a CSS transform turns around the viewBox origin. So we use plain `transform` keyframes on an outer group and centre the fish in an inner group. |

## What we applied

1. **Body wave.** Every tail-beat frame is rasterised with each sample point shifted by
   `h(x)`. The amplitude envelope is `0.08 + 0.35s + 1.25s²` tiles, and the wave covers
   0.85 of a wavelength from snout to tail.
2. **Follow-through.** The fan-tail rays, dorsal tip and the two lower fins add their own
   flutter on top of the body wave. Each runs a fixed phase behind the body, so the fins
   lag it and keep moving after it.
3. **More frames where they count.** One tail-beat is 16 frames, up from 10. Each fish
   cycles its frames at its own beat (0.95 s, 1.15 s, 1.45 s), so the three never move in
   step.
4. **Smooth translation.** Paths are sampled 4 times a second and the browser interpolates
   between samples with `linear` timing. Position is no longer snapped to the tile grid;
   only the tiles inside the fish are. The fish rotates to follow the slope of its path
   (banking), and its speed eases in and out with gentle surges and glides.
5. **Turning.** The cobalt fish slows into a U-turn. On the turn its horizontal scale passes
   through zero while the path arcs upward, which reads as the body rolling over, then it
   speeds up on the way home.
6. **Depth.** The second goldfish is drawn at 0.8 scale and 0.78 opacity. Every fish also
   swells slightly in scale over its swim.
7. **Secondary motion.** Bubbles are released from the mouth along each fish's path, then
   rise, sway and fade on their own timeline.
8. **Steady texture.** Each tile's glyph and shade comes from a hash of its grid position
   instead of a random draw per frame, so the fish surface no longer shimmers.

## Budget

There are two species, each with 16 frames, defined once in `<defs>` and drawn with
`<use>`. The fish paths, bubbles and specks are all CSS keyframes. The whole
`profile.svg` is about 0.5 MB, under the 1.5 MB ceiling.
