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


def _fish_frame(t, amp=1.0, droop=0.0, trail=0.0, flutter=1.0):
    """t in [0,1): one tail-beat. Returns {(cx, cy): (cls, coverage)}.

    amp: body-wave effort (1 = full stroke, ~0.3 = gliding); droop: how far the soft fins
    sag under gravity when not driven; trail: fins swept back and streamlined by the flow;
    flutter: how hard the fin fringes ripple.

    Carangiform swimming: a travelling wave runs head to tail along the spine with a
    quadratic amplitude envelope (head almost still, tail swinging most); fins and the fan
    tail ride that wave and add their own lagging flutter (follow-through)."""
    w = 2 * math.pi * t
    shapes = []   # (cls, test) painted in order, later wins
    # fan tail: rays from the tail root, spread to the left, waving along their length
    root = (13.0, 12.0)
    rays = 11
    for i in range(rays):
        a0 = math.radians(180 + (112 + i * (136 / (rays - 1)) - 180) * (1 - 0.22 * trail))   # flow folds the fan
        ln = 11.0 + 2.2 * math.sin(i * 2.3) + 0.9 * math.sin(w - 1.2 + i * 0.9) - 2.0 * abs(i - rays / 2) / rays
        pts_l, pts_r, streak = [], [], []
        for s_ in range(9):
            f = s_ / 8
            ang = a0 + 0.30 * flutter * f * math.sin(w - 1.5 - f * 2.6 + i * 0.35)   # lags the body wave
            r = f * ln
            px, py = root[0] + r * math.cos(ang), root[1] - r * math.sin(ang) + droop * 2.6 * f * f   # soft fringe sags
            hw = 0.35 + 0.8 * f ** 0.8 * (1 - 0.5 * f ** 4)   # widens, then frays at the fringe
            nx, ny = math.sin(ang), math.cos(ang)
            pts_l.append((px + nx * hw, py + ny * hw)); pts_r.append((px - nx * hw, py - ny * hw))
            if s_: streak.append((root[0] + r * 0.8 * math.cos(ang), root[1] - r * 0.8 * math.sin(ang) + droop * 1.7 * f * f))
        poly = pts_l + pts_r[::-1]
        shapes.append((WHITE, lambda x, y, p=poly: _in_poly(x, y, p)))
        shapes.append((PEACH, lambda x, y, s=streak: any((x - sx) ** 2 + (y - sy) ** 2 < 0.28 for sx, sy in s)))
    # dorsal fin, swaying at the tip a beat behind the body
    tip = (16.0 - 1.6 * trail + 1.4 * flutter * math.sin(w - 0.9), -0.2 + 1.6 * droop + 0.4 * math.cos(w - 0.9))
    dors = [(14.0, 8.0), (14.6, 3.0), tip, (19.5, 2.4 + 0.5 * math.sin(w - .5)), (22.0, 7.5)]
    shapes.append((WHITE, lambda x, y: _in_poly(x, y, dors)))
    shapes.append((PEACH, lambda x, y: _in_poly(x, y, dors) and y < 5.0))
    # lower fins, two lobes trailing and swinging out of phase
    for bx, ln, ph in ((15.5, 7.5, -1.1), (21.0, 5.5, 0.6)):
        sw = 1.6 * flutter * math.sin(w + ph) - 1.4 * trail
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
        return amp * (0.08 + 0.35 * s_ + 1.25 * s_ * s_) * math.sin(w - 2 * math.pi * 0.85 * s_)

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


def _swim(waypoints, seed, thrust=95.0, drag=0.85, burst=(1.8, 3.2), coast=(1.2, 2.4), sink=5.0, dt=0.05):
    """Integrate one journey through the water. Returns samples (t, x, y, facing, pitch, effort).

    Burst-and-coast: the fish beats for a few strokes, effort (and so thrust) ramps up, then it
    coasts: thrust stops, linear drag bleeds the speed off, and being slightly heavier than water
    it sinks a little until the next burst. Steering is a spring-damper on yaw, so a turn has
    momentum: the body keeps sliding the old way while it rolls round, then settles."""
    rnd = random.Random(seed)
    x, y = waypoints[0]
    yaw = 0.0 if waypoints[1][0] > x else math.pi
    vx, vy = 55 * math.cos(yaw), 0.0
    yawv, pitch, pitchv, effort = 0.0, 0.0, 0.0, 0.6
    mode, left = 'burst', rnd.uniform(*burst)
    wi, t, out = 1, 0.0, []
    while t < 90:
        tx, ty = waypoints[wi]
        dx, dy = tx - x, ty - y
        if math.hypot(dx, dy) < 70:
            if wi == len(waypoints) - 1: break
            wi += 1; continue
        # yaw: underdamped spring toward the side the target is on (zeta ~0.7)
        want = 0.0 if dx > 0 else math.pi
        yawv += (2.4 * (want - yaw) - 2.2 * yawv) * dt
        yaw += yawv * dt
        facing = math.cos(yaw)
        # burst / coast schedule; effort eases in over ~0.6 s and out over ~0.4 s
        left -= dt
        if left <= 0:
            mode = 'coast' if mode == 'burst' else 'burst'
            left = rnd.uniform(*(coast if mode == 'coast' else burst))
        effort += ((1.0 if mode == 'burst' else 0.0) - effort) * dt / (0.6 if mode == 'burst' else 0.4)
        T = thrust * effort
        steer = max(-0.55, min(0.55, dy / 220))
        ax = T * facing - drag * vx
        ay = T * steer * 0.7 - drag * vy + sink * (1 - effort)      # heavier than water when idle
        vx += ax * dt; vy += ay * dt
        x += vx * dt; y += vy * dt
        # body pitch follows the velocity, through its own damped spring
        tp = math.atan2(vy, abs(vx) + 25)
        tp = max(-0.32, min(0.32, tp))
        pitchv += (9.0 * (tp - pitch) - 5.0 * pitchv) * dt
        pitch += pitchv * dt
        out.append((t, x, y, facing, pitch, effort))
        t += dt
    return out


def goldfish(W, H, keep=(), cell=10, seed=7):
    rnd = random.Random(seed)
    NB, NC = 16, 8                       # frames per stroke while bursting / per ripple while coasting
    sets = {'s': [_fish_frame(k / NB, amp=1.15, trail=0.8, flutter=1.0) for k in range(NB)],
            'c': [_fish_frame(k / NC, amp=0.28, droop=1.0, flutter=0.45) for k in range(NC)]}
    css = [f'.stroke{{opacity:0;animation:stroke 1s step-end infinite}}@keyframes stroke{{0%{{opacity:1}}{100 / NB:.3f}%,100%{{opacity:0}}}}',
           f'.coast{{opacity:0;animation:coast 1s step-end infinite}}@keyframes coast{{0%{{opacity:1}}{100 / NC:.3f}%,100%{{opacity:0}}}}']
    body = ['<defs>']
    for name in ('goldfish', 'bluefin'):
        for key, frames in sets.items():
            for k, f in enumerate(frames):
                body.append(f'<g id="{name}{key}{k}">{_render_fish(f, cell, SPECIES[name])}</g>')
    body.append('</defs>')

    # the whole school sways with one slow current
    css.append('.cur{animation:cur 13s ease-in-out infinite}'
               '@keyframes cur{0%,100%{transform:translate(0,0)}30%{transform:translate(7px,-2px)}'
               '55%{transform:translate(2px,2px)}80%{transform:translate(-6px,-1px)}}')
    body.append('<g class="cur">')

    off = FW * cell
    # (name, species, waypoints, seed, depth, opacity, stroke s, ripple s, start offset s, rest s)
    FISH = [
        ('fa', 'goldfish', [(-off, H * .30), (W * .30, H * .22), (W * .62, H * .42), (W + off, H * .30)], 11, 1.00, 1.0, 0.95, 2.6, 0.0, 6),
        ('fb', 'goldfish', [(W + off, H * .72), (W * .66, H * .62), (W * .30, H * .74), (-off, H * .58)], 23, 0.80, .78, 1.15, 3.0, 17.0, 9),
        ('fc', 'bluefin', [(-off, H * .64), (W * .55, H * .66), (W * .80, H * .52), (W * .50, H * .26), (-off, H * .30)], 5, 0.88, 1.0, 0.85, 2.3, 8.0, 7),
    ]
    half_w, half_h = FW * cell / 2, FH * cell / 2
    for name, sp, wps, sd, depth, op, stroke, ripple, start, rest in FISH:
        sim = _swim(wps, sd)
        period = round(sim[-1][0] + rest, 1)
        step = max(1, round(0.2 / 0.05))                     # a keyframe every 0.2 s
        kf, kfs = [], []
        ph = rnd.uniform(0, 6.3)
        for t, x, y, facing, pitch, eff in sim[::step] + [sim[-1]]:
            pc = t / period * 100
            bob = 2.5 * math.sin(2 * math.pi * t / 4.7 + ph)   # near-neutral buoyancy: a slow bob
            sc = depth
            kf.append(f'{pc:.2f}%{{transform:translate({x:.1f}px,{y + bob:.1f}px) rotate({math.degrees(pitch) * facing:.1f}deg) scale({facing * sc:.3f},{sc:.3f})}}')
            on = max(0.0, min(1.0, (eff - 0.25) / 0.5))
            kfs.append(f'{pc:.2f}%{{opacity:{on:.2f}}}')
        x, y = sim[-1][1], sim[-1][2]
        kf.append(f'100%{{transform:translate({x:.1f}px,{y:.1f}px) scale({sim[-1][3] * depth:.3f},{depth:.3f})}}')
        css.append(f'.{name}{{animation:{name} {period}s linear -{start}s infinite}}@keyframes {name}{{{"".join(kf)}}}')
        css.append(f'.{name}e{{animation:{name}e {period}s linear -{start}s infinite}}@keyframes {name}e{{{"".join(kfs)}}}')
        strokes = ''.join(f'<use href="#{sp}s{k}" class="stroke" style="animation-duration:{stroke}s;'
                          f'animation-delay:-{stroke * ((NB - k) % NB) / NB:.3f}s"/>' for k in range(NB))
        ripples = ''.join(f'<use href="#{sp}c{k}" class="coast" style="animation-duration:{ripple}s;'
                          f'animation-delay:-{ripple * ((NC - k) % NC) / NC:.3f}s"/>' for k in range(NC))
        # coasting frames sit underneath; the stroke frames fade in over them with effort
        body.append(f'<g class="{name}" opacity="{op}"><g transform="translate({-half_w},{-half_h})">'
                    f'<g>{ripples}</g><g class="{name}e">{strokes}</g></g></g>')

        # bubbles: let out at the mouth at the start of a burst, then they rise with buoyancy,
        # speeding up toward a terminal rise rate and wobbling wider as they go
        starts = [s_ for i, s_ in enumerate(sim[1:], 1) if s_[5] > 0.5 >= sim[i - 1][5]]
        for j, (t0, x0, y0, facing, _, _) in enumerate(starts[:10]):
            for q in range(rnd.choice([1, 2, 2, 3])):
                bt = t0 + q * rnd.uniform(0.15, 0.4)
                mx, my = x0 + facing * half_w * 0.78 * depth, y0 - 4 * depth
                life = rnd.uniform(3.2, 4.6)
                pts, vyb, yy = [], 0.0, my
                for k in range(9):
                    tt = life * k / 8
                    vyb = 70 * (1 - math.exp(-tt / 1.4))
                    yy = my - (70 * tt - 70 * 1.4 * (1 - math.exp(-tt / 1.4)))
                    xx = mx + (1.5 + 3.5 * tt) * math.sin(tt * 5.2 + q)
                    pts.append(((bt + tt) / period * 100, xx, yy, 0 if k in (0, 8) else (0.9 if k < 6 else 0.5)))
                if pts[-1][0] >= 100: continue
                bn = f'{name}b{j}{q}'
                frames_ = ''.join(f'{pc:.2f}%{{opacity:{o};transform:translate({xx:.1f}px,{yy:.1f}px)}}' for pc, xx, yy, o in pts)
                css.append(f'.{bn}{{opacity:0;animation:{bn} {period}s linear -{start}s infinite}}'
                           f'@keyframes {bn}{{0%{{opacity:0;transform:translate({pts[0][1]:.0f}px,{pts[0][2]:.0f}px)}}{frames_}100%{{opacity:0}}}}')
                col = '#7fc8e0' if sp == 'bluefin' else rnd.choice([G3, G4])
                body.append(f'<text class="{bn}" x="0" y="0" fill="{col}" style="font-size:{rnd.choice([8, 9, 11])}px">{rnd.choice("o°o.")}</text>')

    # motes suspended in the water, rising slowly
    for i in range(18):
        x, y0 = rnd.uniform(0, W), rnd.uniform(H * 0.3, H + 20)
        rise, dur = rnd.uniform(60, 160), rnd.uniform(8, 15)
        css.append(f'.b{i}{{animation:b{i} {dur:.1f}s linear -{rnd.uniform(0, dur):.1f}s infinite}}'
                   f'@keyframes b{i}{{0%{{transform:translate(0,0);opacity:0}}15%,70%{{opacity:1}}'
                   f'50%{{transform:translate({rnd.uniform(-8, 8):.0f}px,-{rise / 2:.0f}px)}}100%{{transform:translate(0,-{rise:.0f}px);opacity:0}}}}')
        body.append(f'<text class="b{i}" x="{x:.0f}" y="{y0:.0f}" fill="{rnd.choice([G2, G3, G3])}" style="font-size:{rnd.choice([9, 10])}px">{rnd.choice("..·°")}</text>')
    body.append('</g>')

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
