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

| Burst-and-coast swimming | [Li et al. 2023, Phys. Rev. Fluids 8, 013101](https://link.aps.org/doi/10.1103/PhysRevFluids.8.013101), [APS Physics: burst-and-coast and skin friction](https://physics.aps.org/articles/pdf/10.1103/Physics.16.8), [AIP Scilight on burst-and-coast hydrodynamics](https://www.aip.org/scilights/burst-coast-swimming-technique-informs-research-on-hydrodynamics), [intermittent propulsion study (arXiv 2408.14429)](https://www.arxiv.org/abs/2408.14429), [intermittent tail-beat kinematics in steady swimming](https://communities.springernature.com/posts/on-the-intermittent-tail-beat-kinematics-in-steady-swimming-fish) | Fish swim in bursts of tail-beats followed by an unpowered glide, during which drag slows them down. Coasting with a straight body drags less than beating, which is why the gait can save energy. So our fish beat in bursts of about 2 to 3 s, glide for 1.2 to 2.4 s, and the body goes nearly straight while they glide. |
| Soft fins | [Iosilevskii 2016, soft-rayed caudal fins as cantilevers (PLOS ONE)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5047476), [passively deformed fish fin, FSI study](https://strathprints.strath.ac.uk/id/eprint/68938), [flexible tuna caudal fin (Biomimetics 2024)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11591963/), [caudal fin flexibility (arXiv 2503.23652)](https://arxiv.org/html/2503.23652v1) | Fin rays bend under load like cantilevers, and much of a fin's shape comes passively from the water. So when a fish is driving, its fins fold back and streamline. When it glides, they hang loose, sag at the soft edges and ripple slowly. |
| Spring-damper secondary motion | [Three.js From Zero: procedural animation (spring-damper chains)](https://masterallarts.pages.dev/learn/threejs-from-zero/s3-05-procedural-animation/), [second-order dynamics](https://chemicalcrux.github.io/vrc-docs/docs/code/best.crux.animator-dynamics/sources/second-order-dynamics), [Secondary animation (Wikipedia)](https://Www.Wikipedia.org/wiki/Secondary_animation), [Willett et al. 2017, secondary motion for performed 2D animation](https://gfx.cs.princeton.edu/pubs/Willett_2017_SMF/paper.pdf), [3ds Max Spring controller](https://help.autodesk.com/cloudhelp/2016/ENU/3DSMax/files/GUID-32AE83DB-5E54-4A43-B336-975311FB3EDC.htm) | Follow-through comes from a spring that pulls toward its target while a damper resists the motion. Start the damping ratio near critical and lower it toward about 0.5 to 0.7 until the motion looks alive. We use this for turning and for pitch. |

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

## Water and weight (second pass)

`_swim()` runs a small physics simulation of each fish's whole journey, one step every
0.05 s. The CSS keyframes are sampled from that simulation.

- **Burst and coast.** Effort eases up over about 0.6 s and thrust grows with it. When the
  fish coasts, effort falls off over about 0.4 s.
- **Drag and inertia.** Linear drag (0.85/s) sets top speed and makes a gliding fish slow
  down over about 1.2 s. Speed builds over several beats and is never set directly.
- **Gravity and buoyancy.** The fish is slightly heavier than water, so it sinks a few px/s²
  while it coasts and lifts again when the next burst steers it back toward its course. On
  top of that, each fish bobs slowly (2.5 px over 4.7 s).
- **Turning with momentum.** Yaw is an underdamped spring (stiffness 2.4, damping 2.2, about
  ζ 0.7) that only knows which side the target is on. The fish keeps sliding the old way
  while it rolls round (horizontal scale passes through zero), swings wide, then settles.
- **Pitch.** The body pitches to follow its velocity through its own damped spring, so it
  noses down while sinking and levels out when a burst begins.
- **Effort-driven body.** Each species has two frame sets. Stroke frames (16) have a
  full-amplitude body wave and fins swept back by the flow. Coast frames (8) have a nearly
  straight body (0.28 amplitude), fins drooping under gravity and a slow fringe ripple. The
  simulated effort crossfades the stroke set over the coast set, so the wave grows with
  effort and relaxes while gliding.
- **Bubbles.** A few bubbles leave the mouth as each burst starts. Buoyancy carries them
  upward toward a top rise speed: `v = v_t(1 − e^{−t/τ})`, with τ = 1.4 s. They wobble
  wider as they rise, then fade.
- **Current.** One slow current (13 s, a few px) sways every fish, bubble and mote together.
- **Loops.** Each fish's period is its journey plus a rest off-screen, so the loop restarts
  out of sight. The periods are 31 to 46 s plus rest, all different, so the three never
  line up.

## Budget

There are two species, each with 16 frames, defined once in `<defs>` and drawn with
`<use>`. The fish paths, bubbles and specks are all CSS keyframes. After the second pass the two species have 24 frames each (16 stroke and 8 coast).
The whole `profile.svg` is about 0.66 MB, under the 1.5 MB ceiling.

## Letter tiles and smoothing (third pass)

This pass follows the owner's reference prompt and the clean-room audit of devault in
`notes/AUDIT.md`.

- **Cell grid.** Each frame is stored per cell as coverage (hits normalised by
  `max(count, samples)`), a palette index and an eye flag.
- **Shading.** The grid gets a 3×3 blur with weights 4/2/1. A softer copy (blurred twice
  more) gives a normal from its gradient, lit from 128°, so the body reads round. The
  result is a tone from 0 to 15.
- **Glyphs.** The ramp is `:;+*xzXZ%#&@`, indexed by `pow(v, 1.5)`. A hash shimmer of
  about ±0.7 steps is re-rolled every third frame, and the eye always gets `@`.
- **Colour.** Tiles are tinted from a low colour into the fish colour by
  `smoothstep(0.04, 0.5, tone/15)`, with a small specular lift at tones 14 and 15. Ink is
  dark or light by Rec.709 luminance, two inks per palette entry so glyphs batch into few
  runs. 4% of light tiles get an accent glyph. Cells too thin for a tile become `.',\``
  fringe specks.
- **Particles.** Each burst sheds wake glyphs (`~`, then `-`, then `.`) and bubbles (`.`,
  then `o`, `O`, `°`). Every other burst also sends out a hash-speckled two-band ripple.
  Each particle fades as `(1 − life)·smoothstep(0, .06, life)` (devault engine `:1133`).
  The particles share keyframe tracks per fish and are shifted in time with
  `animation-delay`.
- **Motion.** The simulation runs at a fixed 60 Hz with 4 substeps. Every visual channel
  (x, y, facing, pitch, effort) is smoothed exponentially with `min(1, dt·k)`, and
  keyframes are baked at 7.5 per second.
- **Eases.** The switch between stroke and coast frames uses `cubic-bezier(.625,.05,0,1)`.
  Wake and ripple drift use `cubic-bezier(.32,.72,0,1)`, evaluated in Python.
- **Reduced motion.** `prefers-reduced-motion` stops all animation and shows one still
  fish per swimmer.
- **Size.** `profile.svg` is about 1.08 MB. The frame sheet (48 frames) is about 0.7 MB of
  that.
