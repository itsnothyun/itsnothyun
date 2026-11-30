# Ambient ASCII scenes that sit behind each part of the profile. Every scene is its own
# transparent SVG (CSS keyframes only, no JS, so it moves inside a GitHub <img>) and loops
# seamlessly. Pure python: the daily job runs on a bare runner with no extra packages.
#
#   goldfish()  hero: two fantail goldfish in a tiled-glyph look swim across the dark
#   stars()     twinkling starfield              rain()   falling rain
#   embers()    flickering flame along a floor   grass()  grass swaying in wind gusts
#   water()     layered flowing water            smoke()  smoke wisps rising and fading
#   fireflies() drifting, blinking fireflies     snow()   slow snow with a sideways sway
import html, math, random

BG = '#090909'
FONT = "ui-monospace,'SF Mono','Cascadia Mono',Menlo,Consolas,monospace"
G1, G2, G3, G4 = '#2a2a28', '#3a3a37', '#55554f', '#77776f'   # dim greys, darkest first


def doc(W, H, css, body, label='', opacity=1):
    css = [f'text{{font-family:{FONT};white-space:pre}}'] + css + \
          ['@media (prefers-reduced-motion:reduce){*{animation:none!important}}']
    return '\n'.join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"'
                      + (f' role="img" aria-label="{html.escape(label)}"' if label else ' aria-hidden="true"') + '>',
                      '<style>' + ''.join(css) + '</style>',
                      f'<g opacity="{opacity}">', *body, '</g></svg>'])


def free(x, y, keep, pad=6):
    return not any(x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad for x0, y0, x1, y1 in keep)


def frames_css(name, n, period):
    # n stacked frames; each is shown for 1/n of the period, in turn
    css = [f'.{name}{{opacity:0;animation:{name} {period}s step-end infinite}}',
           f'@keyframes {name}{{0%{{opacity:1}}{100 / n:.3f}%,100%{{opacity:0}}}}']
    return css, lambda k: f' class="{name}" style="animation-delay:-{period * (n - k) / n:.3f}s"'


# ── goldfish ─────────────────────────────────────────────────────────────────────────────
# A fantail goldfish facing right, drawn on a grid of square tiles. Each frame is rasterised
# from simple shapes (ellipses, wedges) by supersampling; the fan tail, dorsal and lower fins
# wave with a travelling sine so the loop of frames is seamless.
FW, FH = 34, 24          # fish canvas, in tiles
WHITE, PEACH, ORANGE, DEEP, EYE = 1, 2, 3, 4, 5


def _in_ellipse(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def _in_poly(x, y, pts):
    inside, j = False, len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]; xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _fish_frame(t):
    """t in [0,1): one tail-beat. Returns {(cx, cy): (cls, coverage)}.

    Carangiform swimming: a travelling wave runs head to tail along the spine with a
    quadratic amplitude envelope (head almost still, tail swinging most); fins and the fan
    tail ride that wave and add their own lagging flutter (follow-through)."""
    w = 2 * math.pi * t
    shapes = []   # (cls, test) painted in order, later wins
    # fan tail: rays from the tail root, spread to the left, waving along their length
    root = (13.0, 12.0)
    rays = 11
    for i in range(rays):
        a0 = math.radians(112 + i * (136 / (rays - 1)))
        ln = 11.0 + 2.2 * math.sin(i * 2.3) + 0.9 * math.sin(w - 1.2 + i * 0.9) - 2.0 * abs(i - rays / 2) / rays
        pts_l, pts_r, streak = [], [], []
        for s_ in range(9):
            f = s_ / 8
            ang = a0 + 0.30 * f * math.sin(w - 1.5 - f * 2.6 + i * 0.35)   # lags the body wave
            r = f * ln
            px, py = root[0] + r * math.cos(ang), root[1] - r * math.sin(ang)
            hw = 0.35 + 0.8 * f ** 0.8 * (1 - 0.5 * f ** 4)   # widens, then frays at the fringe
            nx, ny = math.sin(ang), math.cos(ang)
            pts_l.append((px + nx * hw, py + ny * hw)); pts_r.append((px - nx * hw, py - ny * hw))
            if s_: streak.append((root[0] + r * 0.8 * math.cos(ang), root[1] - r * 0.8 * math.sin(ang)))
        poly = pts_l + pts_r[::-1]
        shapes.append((WHITE, lambda x, y, p=poly: _in_poly(x, y, p)))
        shapes.append((PEACH, lambda x, y, s=streak: any((x - sx) ** 2 + (y - sy) ** 2 < 0.28 for sx, sy in s)))
    # dorsal fin, swaying at the tip a beat behind the body
    tip = (16.0 + 1.4 * math.sin(w - 0.9), -0.2 + 0.4 * math.cos(w - 0.9))
    dors = [(14.0, 8.0), (14.6, 3.0), tip, (19.5, 2.4 + 0.5 * math.sin(w - .5)), (22.0, 7.5)]
    shapes.append((WHITE, lambda x, y: _in_poly(x, y, dors)))
    shapes.append((PEACH, lambda x, y: _in_poly(x, y, dors) and y < 5.0))
    # lower fins, two lobes trailing and swinging out of phase
    for bx, ln, ph in ((15.5, 7.5, -1.1), (21.0, 5.5, 0.6)):
        sw = 1.6 * math.sin(w + ph)
        lobe = [(bx - 1.2, 15.0), (bx + 1.4, 15.0), (bx + 0.2 + sw * .6, 15.0 + ln * .55),
                (bx + 0.6 + sw, 15.0 + ln), (bx - 0.9 + sw * 1.2, 15.0 + ln - 0.4), (bx - 1.0 + sw * .5, 15.0 + ln * .5)]
        shapes.append((WHITE, lambda x, y, p=lobe: _in_poly(x, y, p)))
    # body and head
    shapes.append((WHITE, lambda x, y: _in_ellipse(x, y, 20.0, 12.0, 8.2, 5.8)))
    shapes.append((ORANGE, lambda x, y: _in_ellipse(x, y, 20.0, 12.0, 8.2, 5.8) and
                   (y < 9.4 + 0.25 * (x - 17) or _in_ellipse(x, y, 25.0, 10.8, 3.6, 3.0))))
    shapes.append((DEEP, lambda x, y: _in_ellipse(x, y, 24.5, 9.6, 3.0, 2.0)))
    shapes.append((ORANGE, lambda x, y: _in_ellipse(x, y, 27.6, 12.0, 1.4, 1.6)))   # snout
    shapes.append((EYE, lambda x, y: _in_ellipse(x, y, 25.2, 10.6, 0.95, 1.0)))

    def wave(x):
        s_ = min(1.25, max(0.0, (27.5 - x) / 27.5))          # 0 at the snout, 1 at the tail tip
        return (0.08 + 0.35 * s_ + 1.25 * s_ * s_) * math.sin(w - 2 * math.pi * 0.85 * s_)

    out, SS = {}, 4
    for cx in range(FW):
        lat = [wave(cx + (sx + .5) / SS) for sx in range(SS)]
        for cy in range(FH):
            hits = {}
            for sy in range(SS):
                for sx in range(SS):
                    x, y = cx + (sx + .5) / SS, cy + (sy + .5) / SS - lat[sx]
                    c = 0
                    for cls, test in shapes:
                        if test(x, y): c = cls
                    if c: hits[c] = hits.get(c, 0) + 1
            if hits:
                cov = sum(hits.values()) / SS / SS
                if cov >= 0.3:
                    out[(cx, cy)] = (max(hits, key=hits.get), cov)
    return out


# Each species maps the shape classes to tile colours: fills, soft-edge fill, glyphs on top.
SPECIES = {
    'goldfish': {
        'fill': {WHITE: ['#ecebe4', '#e2e0d8', '#f3f2ec'], PEACH: ['#f0c39c', '#eab48a'],
                 ORANGE: ['#ec6a2c', '#f07a36', '#e35f25'], DEEP: ['#d9521f', '#cf4a1b'], EYE: ['#111111']},
        'edge': {WHITE: '#8e8d87', PEACH: '#9a7a62', ORANGE: '#9a4a26', DEEP: '#8a3f1e'},
        'glyph': {ORANGE: ('%$XS#&', '#9c3a14'), DEEP: ('%$X#', '#8a2f10'), PEACH: ('%:+', '#c4855a')},
        'specks': ['#e58fb5', '#8fcf9c', '#8fb2e5', '#c7a0e8', '#9a9a94'],
    },
    # a cobalt-and-ice fantail: reads cool against the warm pair and the near-black water
    'bluefin': {
        'fill': {WHITE: ['#bfeaf5', '#a9e1f0', '#d3f2f8'], PEACH: ['#4f8ff0', '#5c9cf4'],
                 ORANGE: ['#2f63e6', '#3a6ff0', '#2657d6'], DEEP: ['#1d3fae', '#1a389c'], EYE: ['#0a0a14']},
        'edge': {WHITE: '#4f7f8c', PEACH: '#2f5596', ORANGE: '#22408f', DEEP: '#172d70'},
        'glyph': {ORANGE: ('%$XS#&', '#13286e'), DEEP: ('%$X#', '#0d1d55'), PEACH: ('%:+', '#24509e')},
        'specks': ['#ffffff', '#7fe0e8', '#9fb8ff', '#e0f7ff'],
    },
}


def _tile_rand(cx, cy, k):
    # stable per tile, so the glyph texture does not shimmer from frame to frame
    v = (cx * 73856093 ^ cy * 19349663 ^ k * 83492791) & 0xffffff
    return v / 0xffffff


def _render_fish(frame, cell, sp):
    by_fill, glyphs = {}, {}
    for (cx, cy), (cls, cov) in sorted(frame.items()):
        x, y = cx * cell, cy * cell
        fills = sp['fill'][cls]
        fill = fills[int(_tile_rand(cx, cy, 1) * len(fills)) % len(fills)]
        if cov < 0.6 and cls != EYE:    # soft edge: a dimmer tile
            fill = sp['edge'][cls]
        by_fill.setdefault(fill, []).append(f'M{x} {y}h{cell - 1}v{cell - 1}h-{cell - 1}z')
        ch, col, r = None, None, _tile_rand(cx, cy, 2)
        if cls in sp['glyph'] and r < 0.85:
            chars, col = sp['glyph'][cls]; ch = chars[int(_tile_rand(cx, cy, 3) * len(chars)) % len(chars)]
        elif cls == WHITE and r < 0.07:
            ch = '@#%*'[int(_tile_rand(cx, cy, 4) * 4) % 4]
            col = sp['specks'][int(_tile_rand(cx, cy, 5) * len(sp['specks'])) % len(sp['specks'])]
        if ch:
            glyphs.setdefault((col, y), []).append((x, ch))
    out = [f'<path fill="{f}" d="{"".join(d)}"/>' for f, d in by_fill.items()]
    fs = cell * 0.95
    for (col, y), cells in glyphs.items():
        xs = ' '.join(f'{x + cell * 0.2:.0f}' for x, _ in cells)
        out.append(f'<text x="{xs}" y="{y + cell * 0.8:.1f}" fill="{col}" style="font-size:{fs:.1f}px">'
                   f'{html.escape("".join(c for _, c in cells))}</text>')
    return ''.join(out)


def _smooth(u):
    return u * u * (3 - 2 * u)


def _crossing(W, H, y0, y1, arc, wob, direction, frac, speedwob=0.18):
    """A pass across the water: eased in and out, arcing from y0 to y1 with a slow wobble.
    Returns pos(t) for t in [0,1) of the fish's own period; after frac it rests off-screen."""
    span = W + 2 * FW * 10 * 0.6

    def pos(t):
        if t > frac:
            u = 1.0
        else:
            u = t / frac
            u = u + speedwob * math.sin(2 * math.pi * u) / (2 * math.pi)   # surges and glides
        x = -span / 2 + u * span + W / 2
        if direction < 0: x = W - x
        y = y0 + (y1 - y0) * _smooth(u) - arc * math.sin(math.pi * u) + wob * math.sin(2 * math.pi * u * 2.0)
        return x, y, (1 if direction > 0 else -1)
    return pos


def _uturn(W, H, frac=0.78):
    """Swims in from the left low, slows into a banked U-turn at ~70% across, glides back out
    along the top. The turn is a horizontal squash through zero, read as the body rolling."""
    span = W * 0.72 + FW * 10 * 0.6

    def pos(t):
        if t > frac: t = frac
        u = t / frac
        if u < 0.42:                      # outbound, easing down into the turn
            v = _smooth(u / 0.42)
            x = -FW * 6 + v * span; y = H * 0.66 - 18 * math.sin(math.pi * v); sx = 1
        elif u < 0.58:                    # the turn: arc upward while the body rolls over
            v = (u - 0.42) / 0.16
            a = math.pi * v
            x = -FW * 6 + span + 46 * math.sin(a); y = H * 0.66 - (H * 0.36) * (1 - math.cos(a)) / 2
            sx = math.cos(a)
        else:                             # homeward along the top, picking up speed
            v = (u - 0.58) / 0.42
            v = v * v * (2 - v) if v < 1 else 1
            x = -FW * 6 + span - v * (span + FW * 8); y = H * 0.30 + 14 * math.sin(math.pi * v * 1.5); sx = -1
        return x, y, sx
    return pos


def goldfish(W, H, keep=(), cell=10, nframes=16, seed=7):
    rnd = random.Random(seed)
    frames = [_fish_frame(k / nframes) for k in range(nframes)]
    css = [f'.fin{{opacity:0;animation:fin 1s step-end infinite}}@keyframes fin{{0%{{opacity:1}}{100 / nframes:.3f}%,100%{{opacity:0}}}}']
    body = ['<defs>']
    for name in ('goldfish', 'bluefin'):
        for k, f in enumerate(frames):
            body.append(f'<g id="{name}{k}">{_render_fish(f, cell, SPECIES[name])}</g>')
    body.append('</defs>')

    # (name, species, path, period s, tail-beat s, depth scale, opacity, start offset s)
    FISH = [
        ('fa', 'goldfish', _crossing(W, H, H * .28, H * .42, 26, 10, 1, .62), 30.0, 1.15, 1.00, 1.0, 0.0),
        ('fb', 'goldfish', _crossing(W, H, H * .70, H * .55, -18, 8, -1, .70), 37.0, 1.45, 0.80, .78, 14.0),
        ('fc', 'bluefin', _uturn(W, H), 43.0, 0.95, 0.88, 1.0, 6.0),
    ]
    half_w, half_h = FW * cell / 2, FH * cell / 2
    for name, sp, pos, period, beat, depth, op, start in FISH:
        n, kf = int(period * 4), []        # four keyframes a second; the browser interpolates between
        prev = pos(0)
        for i in range(n + 1):
            t = i / n
            x, y, sx = pos(t)
            nx, ny, _ = pos(min(1, t + 1 / n))
            dx, dy = (nx - x), (ny - y)
            head = 0.0 if abs(dx) < 1e-6 else math.degrees(math.atan2(dy, abs(dx)))
            head = max(-16, min(16, head)) * (1 if sx >= 0 else -1)
            sc = depth * (1 + 0.04 * math.sin(2 * math.pi * t * 2))   # breathes slightly in depth
            kf.append(f'{t * 100:.2f}%{{transform:translate({x:.1f}px,{y:.1f}px) rotate({head:.1f}deg) scale({sx * sc:.3f},{sc:.3f})}}')
        css.append(f'.{name}{{animation:{name} {period}s linear -{start}s infinite}}@keyframes {name}{{{"".join(kf)}}}')
        uses = ''.join(f'<use href="#{sp}{k}" class="fin" style="animation-duration:{beat}s;'
                       f'animation-delay:-{beat * ((nframes - k) % nframes) / nframes:.3f}s"/>' for k in range(nframes))
        body.append(f'<g class="{name}" opacity="{op}"><g transform="translate({-half_w},{-half_h})">{uses}</g></g>')

        # a soft trail of bubbles from the mouth, released along the swim
        for j in range(16):
            t0 = rnd.uniform(0.03, 0.66)
            x, y, sx = pos(t0)
            mx, my = x + sx * half_w * 0.75 * depth, y - 6
            life = rnd.uniform(2.6, 4.2) / period
            a, b2 = t0 * 100, min(99.9, (t0 + life) * 100)
            rise, drift = rnd.uniform(30, 70), rnd.uniform(-10, 10)
            bn = f'{name}b{j}'
            css.append(f'.{bn}{{opacity:0;animation:{bn} {period}s linear -{start}s infinite}}'
                       f'@keyframes {bn}{{0%,{a:.2f}%{{opacity:0;transform:translate({mx:.0f}px,{my:.0f}px)}}'
                       f'{a + .01:.2f}%{{opacity:.85;transform:translate({mx:.0f}px,{my:.0f}px)}}'
                       f'{(a + b2) / 2:.2f}%{{transform:translate({mx + drift:.0f}px,{my - rise / 2:.0f}px)}}'
                       f'{b2:.2f}%,100%{{opacity:0;transform:translate({mx - drift / 2:.0f}px,{my - rise:.0f}px)}}}}')
            col = '#7fc8e0' if sp == 'bluefin' else rnd.choice([G3, G4])
            body.append(f'<text class="{bn}" x="0" y="0" fill="{col}" style="font-size:{rnd.choice([8, 9, 11])}px">{rnd.choice("o°.o")}</text>')

    # drifting specks in the water
    for i in range(18):
        x, y0 = rnd.uniform(0, W), rnd.uniform(H * 0.3, H + 20)
        rise, dur = rnd.uniform(60, 160), rnd.uniform(7, 14)
        css.append(f'.b{i}{{animation:b{i} {dur:.1f}s linear -{rnd.uniform(0, dur):.1f}s infinite}}'
                   f'@keyframes b{i}{{0%{{transform:translate(0,0);opacity:0}}15%,70%{{opacity:1}}'
                   f'50%{{transform:translate({rnd.uniform(-8, 8):.0f}px,-{rise / 2:.0f}px)}}100%{{transform:translate(0,-{rise:.0f}px);opacity:0}}}}')
        body.append(f'<text class="b{i}" x="{x:.0f}" y="{y0:.0f}" fill="{rnd.choice([G2, G3, G3])}" style="font-size:{rnd.choice([9, 10])}px">{rnd.choice("..·°")}</text>')

    # readability: a soft dark pool behind each kept box (name, tagline, socials)
    body.append('<defs><radialGradient id="pool"><stop offset="0" stop-color="#090909" stop-opacity=".92"/>'
                '<stop offset=".7" stop-color="#090909" stop-opacity=".82"/><stop offset="1" stop-color="#090909" stop-opacity="0"/></radialGradient></defs>')
    for x0, y0, x1, y1 in keep:
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 90, (y1 - y0) / 2 + 26
        body.append(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" fill="url(#pool)"/>')
    return doc(W, H, css, body)


# ── small ambient scenes ─────────────────────────────────────────────────────────────────
def stars(W, H, keep=(), n=70, seed=1):
    rnd, css, body = random.Random(seed), [], []
    for k, (dur, lo) in enumerate(((3.1, .15), (4.7, .1), (6.3, .25), (2.3, .05))):
        css.append(f'.tw{k}{{animation:tw{k} {dur}s ease-in-out infinite}}'
                   f'@keyframes tw{k}{{0%,100%{{opacity:{lo}}}50%{{opacity:1}}}}')
    placed = 0
    while placed < n:
        x, y = rnd.uniform(8, W - 8), rnd.uniform(10, H - 6)
        if not free(x, y, keep, 14): continue
        placed += 1
        ch, col = rnd.choice([('.', G3), ('.', G4), ('·', G3), ('+', G3), ('*', G4), ('.', G2)])
        body.append(f'<text class="tw{rnd.randrange(4)}" style="animation-delay:-{rnd.uniform(0, 6):.1f}s;font-size:{rnd.choice([10, 11, 13])}px" '
                    f'x="{x:.0f}" y="{y:.0f}" fill="{col}">{ch}</text>')
    # a rare shooting star
    css.append('.shoot{opacity:0;animation:shoot 11s linear infinite}'
               '@keyframes shoot{0%,86%{opacity:0;transform:translate(0,0)}88%{opacity:1}96%{opacity:0;transform:translate(-150px,60px)}100%{opacity:0}}')
    x0 = max(k[2] for k in keep) + 260 if keep else W * .8
    body.append(f'<text class="shoot" x="{min(x0, W - 40):.0f}" y="{H * .2:.0f}" fill="{G4}" style="font-size:12px">*-</text>')
    return doc(W, H, css, body)


def rain(W, H, keep=(), cols=46, seed=2, cw=9):
    rnd, css, body = random.Random(seed), [], []
    LH = 12
    for k, (dur, period) in enumerate(((1.1, 72), (1.6, 84), (2.3, 96))):
        css.append(f'.r{k}{{animation:r{k} {dur}s steps({period // LH}) infinite}}'
                   f'@keyframes r{k}{{from{{transform:translateY(-{period}px)}}to{{transform:translateY(0)}}}}')
    groups = {0: [], 1: [], 2: []}
    for c in range(int(W // cw)):
        if rnd.random() > cols / (W / cw): continue
        k = rnd.randrange(3); period = (72, 84, 96)[k]
        x = c * cw + 2
        off = rnd.randrange(0, period, LH)
        for y in range(-period + off, H + period, period):
            for d, (ch, col) in enumerate((('|', G3), (':', G2), ('.', G1))):
                yy = y - d * LH
                if free(x, yy, keep, 4) and free(x, yy + period, keep, 4):
                    groups[k].append(f'<text x="{x}" y="{yy}" fill="{col}">{ch}</text>')
    for k, els in groups.items():
        body.append(f'<g class="r{k}" style="font-size:11px">{"".join(els)}</g>')
    # splashes along the floor
    for i in range(14):
        x = rnd.uniform(10, W - 10)
        if not free(x, H - 8, keep, 4): continue
        css.append(f'.sp{i}{{opacity:0;animation:sp 1.4s step-end -{rnd.uniform(0, 1.4):.2f}s infinite}}')
        body.append(f'<text class="sp{i}" x="{x:.0f}" y="{H - 6}" fill="{G3}" style="font-size:10px">.^.</text>')
    css.append('@keyframes sp{0%{opacity:1}12%,100%{opacity:0}}')
    return doc(W, H, css, body)


def _band_frames(W, rows, cw, LH, n, cell_fn, keep, y0):
    # n frames of a character band; cell_fn(c, r, t) -> (char, color) or None
    out = []
    for k in range(n):
        t = k / n
        rows_svg = []
        for r in range(rows):
            y = y0 + r * LH
            by_col = {}
            for c in range(int(W // cw)):
                x = c * cw
                if not free(x, y, keep, 3): continue
                v = cell_fn(c, r, t)
                if v: by_col.setdefault(v[1], []).append((x, v[0]))
            for col, cells in by_col.items():
                xs = ' '.join(f'{x:.0f}' for x, _ in cells)
                rows_svg.append(f'<text x="{xs}" y="{y:.0f}" fill="{col}">{html.escape("".join(ch for _, ch in cells))}</text>')
        out.append(''.join(rows_svg))
    return out


def embers(W, H, keep=(), seed=3, cw=8, LH=9, rows=7, n=8, period=1.2):
    # flickering flame tongues along the floor: each column's height is periodic noise in time
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.3) for _ in range(6)]
    ncol = int(W // cw) + 1
    base = [max(0.0, math.sin(c * 0.21 + ph[4]) * 0.5 + math.sin(c * 0.067 + ph[5]) * 0.7) for c in range(ncol)]

    def cell(c, r, t):
        w = 2 * math.pi * t
        flick = (math.sin(c * .9 + ph[0] + w) * .5 + math.sin(c * .37 - 2 * w + ph[1]) * .35 +
                 math.sin(c * 1.7 + 3 * w + ph[2]) * .25)
        h = (base[c] * 0.9 + 0.35 + flick * 0.45) * rows      # tongue height in rows
        k = rows - 1 - r                                       # rows above the floor
        if k >= h or h < 0.8: return None
        f = k / h                                              # 0 at the base, 1 at the tip
        ch = '#' if f < .25 else '*' if f < .5 else '+' if f < .7 else ':' if f < .85 else '.'
        return ch, (G3 if f < .3 else G2 if f < .65 else G1)
    css, attr = frames_css('fl', n, period)
    fr = _band_frames(W, rows, cw, LH, n, cell, keep, H - rows * LH + LH * 0.4)
    body = [f'<g style="font-size:11px">'] + [f'<g{attr(k)}>{f}</g>' for k, f in enumerate(fr)] + ['</g>']
    # sparks drifting up
    for i in range(10):
        x = rnd.uniform(20, W - 20)
        if not free(x, H - 50, keep, 4): continue
        d = rnd.uniform(2.5, 4.5)
        css.append(f'.sk{i}{{animation:sk{i} {d:.1f}s ease-out -{rnd.uniform(0, d):.1f}s infinite}}'
                   f'@keyframes sk{i}{{0%{{transform:translate(0,0);opacity:0}}20%{{opacity:1}}100%{{transform:translate({rnd.uniform(-14, 14):.0f}px,-{rnd.uniform(40, 80):.0f}px);opacity:0}}}}')
        body.append(f'<text class="sk{i}" x="{x:.0f}" y="{H - rows * LH * 0.6:.0f}" fill="{G4}" style="font-size:9px">.</text>')
    return doc(W, H, css, body)


def grass(W, H, keep=(), seed=4, cw=7, LH=10, rows=4, n=10, period=2.4):
    rnd = random.Random(seed)
    height = [rnd.choice([1, 2, 2, 3, 3, 4]) for _ in range(int(W // cw) + 1)]

    def cell(c, r, t):
        top = rows - height[c]
        if r < top: return None
        gust = math.sin(2 * math.pi * t - c * 0.09) + 0.4 * math.sin(4 * math.pi * t - c * 0.23)
        lean = gust * (1 - (r - top) / max(height[c], 1) * 0.6)
        if r == top:
            ch = '/' if lean > .45 else '\\' if lean < -.75 else rnd_tip[c]
        else:
            ch = '/' if lean > .8 else '|' if lean > -.9 else '\\'
        return ch, (G2 if r == top else G1)
    rnd_tip = [rnd.choice("',|;.") for _ in range(int(W // cw) + 1)]
    css, attr = frames_css('gr', n, period)
    fr = _band_frames(W, rows, cw, LH, n, cell, keep, H - rows * LH + LH * 0.2)
    body = ['<g style="font-size:10px">'] + [f'<g{attr(k)}>{f}</g>' for k, f in enumerate(fr)] + ['</g>']
    # wind streaks drifting across
    for i in range(6):
        y = rnd.uniform(14, H - rows * LH - 10)
        if not free(W / 2, y, keep, 2) and rnd.random() < .5: y = rnd.uniform(H - rows * LH - 26, H - rows * LH - 12)
        d = rnd.uniform(5, 9)
        css.append(f'.wd{i}{{animation:wd {d:.1f}s linear -{rnd.uniform(0, d):.1f}s infinite}}')
        body.append(f'<text class="wd{i}" x="0" y="{y:.0f}" fill="{G2}" style="font-size:10px">{rnd.choice(["~ ~~", "- --~", "~~ -"])}</text>')
    css.append(f'@keyframes wd{{0%{{transform:translate(-60px,0);opacity:0}}15%,80%{{opacity:1}}100%{{transform:translate({W + 20}px,-6px);opacity:0}}}}')
    return doc(W, H, css, body)


def water(W, H, keep=(), seed=5, rows=6, cw=8, LH=10):
    # each row is a periodic wave string sliding at its own speed; together they interfere
    rnd, css, body = random.Random(seed), [], []
    y0 = H - rows * LH
    for r in range(rows):
        P = rnd.choice([14, 18, 22, 26])
        base = ''.join(rnd.choice('~~-~_ ~-~ ') for _ in range(P))
        cols = int(W // cw) + P + 2
        line = (base * (cols // P + 1))[:cols]
        d = rnd.uniform(3.5, 8) * (1 if r % 2 else -1)
        name = f'wv{r}'
        frm, to = (0, -P * cw) if d > 0 else (-P * cw, 0)
        css.append(f'.{name}{{animation:{name} {abs(d):.1f}s steps({P}) infinite}}'
                   f'@keyframes {name}{{from{{transform:translateX({frm}px)}}to{{transform:translateX({to}px)}}}}')
        col = [G1, G1, G2, G2, G3, G3][min(5, r)]
        body.append(f'<text class="{name}" x="0" y="{y0 + r * LH + LH * .8:.0f}" fill="{col}" '
                    f'textLength="{cols * cw}" style="font-size:11px">{html.escape(line)}</text>')
    # glints on the surface
    for i in range(12):
        x = rnd.uniform(0, W)
        css.append(f'.gl{i}{{opacity:0;animation:gl {rnd.uniform(2, 4):.1f}s ease-in-out -{rnd.uniform(0, 4):.1f}s infinite}}')
        body.append(f'<text class="gl{i}" x="{x:.0f}" y="{y0 + rnd.randrange(rows) * LH + LH * .8:.0f}" fill="{G4}" style="font-size:11px">*</text>')
    css.append('@keyframes gl{0%,100%{opacity:0}50%{opacity:.9}}')
    # keep text clear: the band runs under the card's own lines only where it is free
    mask = ['<mask id="wm"><rect width="100%" height="100%" fill="#fff"/>'] + \
           [f'<rect x="{x0 - 8}" y="{y0_ - 4}" width="{x1 - x0 + 16}" height="{y1 - y0_ + 8}" rx="4" fill="#000"/>' for x0, y0_, x1, y1 in keep] + ['</mask>']
    return doc(W, H, css, ['<defs>' + ''.join(mask) + '</defs><g mask="url(#wm)">'] + body + ['</g>'])


def smoke(W, H, keep=(), seed=6, n=16):
    rnd, css, body = random.Random(seed), [], []
    for i in range(n):
        x = rnd.uniform(16, W - 40)
        if not free(x, H - 20, keep, 10): continue
        d = rnd.uniform(6, 10); rise = rnd.uniform(H * .55, H * .9); sway = rnd.uniform(10, 26)
        css.append(f'.sm{i}{{animation:sm{i} {d:.1f}s ease-in-out -{rnd.uniform(0, d):.1f}s infinite}}'
                   f'@keyframes sm{i}{{0%{{transform:translate(0,0);opacity:0}}15%{{opacity:.9}}'
                   f'40%{{transform:translate({sway:.0f}px,-{rise * .4:.0f}px)}}70%{{transform:translate(-{sway * .6:.0f}px,-{rise * .7:.0f}px);opacity:.5}}'
                   f'100%{{transform:translate({sway * .4:.0f}px,-{rise:.0f}px);opacity:0}}}}')
        puff = rnd.choice([('.:.', ' ~ '), ('~:~', '.  '), (' .:', '~. '), (':~.', ' . ')])
        col = rnd.choice([G2, G2, G3])
        body.append(f'<g class="sm{i}" fill="{col}" style="font-size:11px">'
                    f'<text x="{x:.0f}" y="{H - 10:.0f}">{html.escape(puff[0])}</text>'
                    f'<text x="{x + 4:.0f}" y="{H - 21:.0f}">{html.escape(puff[1])}</text></g>')
    return doc(W, H, css, body)


def fireflies(W, H, keep=(), seed=8, n=18):
    rnd, css, body = random.Random(seed), [], []
    placed = 0
    while placed < n:
        x, y = rnd.uniform(12, W - 12), rnd.uniform(14, H - 10)
        if not free(x, y, keep, 18): continue
        placed += 1
        d, b = rnd.uniform(9, 16), rnd.uniform(2.2, 4.0)
        pts = [(rnd.uniform(-26, 26), rnd.uniform(-16, 16)) for _ in range(3)]
        css.append(f'.ff{placed}{{animation:ff{placed} {d:.1f}s ease-in-out -{rnd.uniform(0, d):.1f}s infinite}}'
                   f'@keyframes ff{placed}{{0%,100%{{transform:translate(0,0)}}'
                   + ''.join(f'{(j + 1) * 25}%{{transform:translate({px:.0f}px,{py:.0f}px)}}' for j, (px, py) in enumerate(pts)) + '}')
        body.append(f'<g class="ff{placed}"><text x="{x:.0f}" y="{y:.0f}" fill="#9a9a90" class="bl" '
                    f'style="animation-delay:-{rnd.uniform(0, b):.1f}s;animation-duration:{b:.1f}s;font-size:12px">•</text></g>')
    css.append('.bl{animation:bl 3s ease-in-out infinite}@keyframes bl{0%,100%{opacity:.1}45%,60%{opacity:1}}')
    return doc(W, H, css, body)


def snow(W, H, keep=(), seed=9, n=40):
    rnd, css, body = random.Random(seed), [], []
    for k, (d, sway) in enumerate(((9, 14), (12, 22), (15, 10))):
        css.append(f'.sn{k}{{animation:sn{k} {d}s linear infinite}}'
                   f'@keyframes sn{k}{{0%{{transform:translate(0,-20px)}}25%{{transform:translate({sway}px,{(H + 40) * .25 - 20:.0f}px)}}'
                   f'50%{{transform:translate(0,{(H + 40) * .5 - 20:.0f}px)}}75%{{transform:translate(-{sway}px,{(H + 40) * .75 - 20:.0f}px)}}'
                   f'100%{{transform:translate(0,{H + 20}px)}}}}')
    placed = 0
    while placed < n:
        x = rnd.uniform(6, W - 6)
        if not free(x, H / 2, [(k[0], -1e9, k[2], 1e9) for k in keep], 24): continue
        placed += 1
        k = rnd.randrange(3); d = (9, 12, 15)[k]
        ch, col = rnd.choice([('*', G3), ('.', G3), ('·', G4), ('+', G2), ('.', G2)])
        body.append(f'<text class="sn{k}" style="animation-delay:-{rnd.uniform(0, d):.1f}s;font-size:{rnd.choice([10, 12, 13])}px" '
                    f'x="{x:.0f}" y="0" fill="{col}">{ch}</text>')
    return doc(W, H, css, body)
