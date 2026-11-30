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
    """t in [0,1): one phase of the fin wave. Returns {(cx, cy): (cls, coverage)}."""
    w = 2 * math.pi * t
    shapes = []   # (cls, test) painted in order, later wins
    # fan tail: rays from the tail root, spread to the left, waving along their length
    root = (13.0, 12.0)
    rays = 11
    for i in range(rays):
        a0 = math.radians(112 + i * (136 / (rays - 1)))
        ln = 11.0 + 2.2 * math.sin(i * 2.3) + 0.9 * math.sin(w + i * 0.9) - 2.0 * abs(i - rays / 2) / rays
        pts_l, pts_r = [], []
        for s in range(9):
            f = s / 8
            ang = a0 + 0.32 * f * math.sin(w - f * 2.6 + i * 0.55)
            r = f * ln
            px, py = root[0] + r * math.cos(ang), root[1] - r * math.sin(ang)
            hw = 0.35 + 0.8 * f ** 0.8 * (1 - 0.5 * f ** 4)   # widens, then frays at the fringe
            nx, ny = math.sin(ang), math.cos(ang)
            pts_l.append((px + nx * hw, py + ny * hw)); pts_r.append((px - nx * hw, py - ny * hw))
        poly = pts_l + pts_r[::-1]
        shapes.append((WHITE, lambda x, y, p=poly: _in_poly(x, y, p)))
        streak = [(root[0] + f / 8 * ln * 0.8 * math.cos(a0 + 0.32 * f / 8 * math.sin(w - f / 8 * 2.6 + i * .55)),
                   root[1] - f / 8 * ln * 0.8 * math.sin(a0 + 0.32 * f / 8 * math.sin(w - f / 8 * 2.6 + i * .55))) for f in range(1, 9)]
        shapes.append((PEACH, lambda x, y, s=streak: any((x - sx) ** 2 + (y - sy) ** 2 < 0.28 for sx, sy in s)))
    # dorsal fin, swaying at the tip
    tip = (16.0 + 1.6 * math.sin(w + 1.0), -0.2 + 0.4 * math.cos(w))
    dors = [(14.0, 8.0), (14.6, 3.0), tip, (19.5, 2.4 + 0.5 * math.sin(w + .4)), (22.0, 7.5)]
    shapes.append((WHITE, lambda x, y: _in_poly(x, y, dors)))
    shapes.append((PEACH, lambda x, y: _in_poly(x, y, dors) and y < 5.0))
    # lower fins, two lobes trailing and swinging
    for bx, ln, ph in ((15.5, 7.5, 0.0), (21.0, 5.5, 1.8)):
        sw = 1.8 * math.sin(w + ph)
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

    out, SS = {}, 4
    for cy in range(FH):
        for cx in range(FW):
            hits = {}
            for sy in range(SS):
                for sx in range(SS):
                    x, y = cx + (sx + .5) / SS, cy + (sy + .5) / SS
                    c = 0
                    for cls, test in shapes:
                        if test(x, y): c = cls
                    if c: hits[c] = hits.get(c, 0) + 1
            if hits:
                cov = sum(hits.values()) / SS / SS
                if cov >= 0.3:
                    out[(cx, cy)] = (max(hits, key=hits.get), cov)
    return out


TILE_FILL = {WHITE: ['#ecebe4', '#e2e0d8', '#f3f2ec'], PEACH: ['#f0c39c', '#eab48a'],
             ORANGE: ['#ec6a2c', '#f07a36', '#e35f25'], DEEP: ['#d9521f', '#cf4a1b'], EYE: ['#111111']}
GLYPH = {ORANGE: ('%$XS#&', '#9c3a14'), DEEP: ('%$X#', '#8a2f10'), PEACH: ('%:+', '#c4855a')}
SPECKS = ['#e58fb5', '#8fcf9c', '#8fb2e5', '#c7a0e8', '#9a9a94']


def _render_fish(frame, cell, rnd):
    by_fill, glyphs = {}, {}
    for (cx, cy), (cls, cov) in sorted(frame.items()):
        x, y = cx * cell, cy * cell
        fill = rnd.choice(TILE_FILL[cls])
        if cov < 0.6 and cls != EYE:    # soft edge: a dimmer tile
            fill = {WHITE: '#8e8d87', PEACH: '#9a7a62', ORANGE: '#9a4a26', DEEP: '#8a3f1e'}[cls]
        by_fill.setdefault(fill, []).append(f'M{x} {y}h{cell - 1}v{cell - 1}h-{cell - 1}z')
        ch, col = None, None
        if cls in GLYPH and rnd.random() < 0.85:
            chars, col = GLYPH[cls]; ch = rnd.choice(chars)
        elif cls == WHITE and rnd.random() < 0.07:
            ch, col = rnd.choice('@#%*'), rnd.choice(SPECKS)
        if ch:
            glyphs.setdefault((col, y), []).append((x, ch))
    out = [f'<path fill="{f}" d="{"".join(d)}"/>' for f, d in by_fill.items()]
    fs = cell * 0.95
    for (col, y), cells in glyphs.items():
        xs = ' '.join(f'{x + cell * 0.2:.0f}' for x, _ in cells)
        out.append(f'<text x="{xs}" y="{y + cell * 0.8:.1f}" fill="{col}" style="font-size:{fs:.1f}px">'
                   f'{html.escape("".join(c for _, c in cells))}</text>')
    return ''.join(out)


def goldfish(W, H, keep=(), cell=10, period=26.0, nframes=10, fin=1.7, seed=7):
    rnd = random.Random(seed)
    frames = [_fish_frame(k / nframes) for k in range(nframes)]
    css, fr = frames_css('fin', nframes, fin)
    body = ['<defs>']
    for k, f in enumerate(frames):
        body.append(f'<g id="fish{k}">{_render_fish(f, cell, rnd)}</g>')
    body.append('</defs>')

    cols, rows = int(W // cell), int(H // cell)

    def swim(name, y0, amp, direction, start, dur):
        # snapped to whole tiles, 10 steps a second; parked off-screen when not crossing
        steps, kf = int(period * 10), []
        for s in range(steps + 1):
            t = s / steps * period
            u = ((t - start) % period) / dur
            if u <= 1:
                x = -FW - 2 + u * (cols + FW + 4)
                if direction < 0: x = cols - x - FW
                y = y0 + amp * math.sin(2 * math.pi * u * 1.5) + 1.2 * math.sin(2 * math.pi * u * 4.0)
            else:
                x, y = -FW - 8, y0
            kf.append(f'{s / steps * 100:.2f}%{{transform:translate({round(x) * cell}px,{round(y) * cell}px)}}')
        css.append(f'.{name}{{animation:{name} {period}s step-end infinite}}@keyframes {name}{{{"".join(kf)}}}')

    swim('swimA', rows * 0.10, rows * 0.10, 1, 0.0, period * 0.62)
    swim('swimB', rows * 0.36, rows * 0.08, -1, period * 0.5, period * 0.62)
    for name, mirror, lag in (('swimA', False, 0), ('swimB', True, 0.6)):
        inner = ''.join(f'<use href="#fish{k}" class="fin" style="animation-delay:-{(fin * (nframes - k) / nframes + lag) % fin:.3f}s"/>'
                        for k in range(nframes))
        flip = f' transform="translate({FW * cell},0) scale(-1,1)"' if mirror else ''
        body.append(f'<g class="{name}"><g{flip}>{inner}</g></g>')

    # bubbles and drifting specks: the water around them
    for i in range(26):
        x, y0 = rnd.uniform(0, W), rnd.uniform(H * 0.3, H + 20)
        rise, dur = rnd.uniform(60, 160), rnd.uniform(6, 13)
        ch = rnd.choice('o°..·')
        col = rnd.choice([G2, G3, G3, G4])
        css.append(f'.b{i}{{animation:b{i} {dur:.1f}s linear -{rnd.uniform(0, dur):.1f}s infinite}}'
                   f'@keyframes b{i}{{0%{{transform:translate(0,0);opacity:0}}15%,70%{{opacity:1}}'
                   f'50%{{transform:translate({rnd.uniform(-8, 8):.0f}px,-{rise / 2:.0f}px)}}100%{{transform:translate(0,-{rise:.0f}px);opacity:0}}}}')
        body.append(f'<text class="b{i}" x="{x:.0f}" y="{y0:.0f}" fill="{col}" style="font-size:{rnd.choice([9, 10, 12])}px">{html.escape(ch)}</text>')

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
