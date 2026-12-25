from kit import *
import functools

# ---------- real airflow around a wing section (potential flow, Joukowski profile) ----------
MU = complex(-.09, .10); R = abs(1 - MU); BETA = math.asin(MU.imag / R)
@functools.lru_cache(None)
def outline(al):
    th = np.linspace(-BETA, 2 * math.pi - BETA, 160); z = MU + R * np.exp(1j * th); w = (z + 1 / z) * np.exp(-1j * al); return [(p.real, -p.imag) for p in w]
@functools.lru_cache(None)
def track(y0, al, n=940, dt=.01):
    """path of one bit of air, one point every dt: true speeds, so faster air really is faster"""
    G = 4 * math.pi * R * math.sin(al + BETA); rot = np.exp(1j * al); z0 = complex(-3.5, y0) * rot; s = np.sqrt(z0 * z0 - 4 + 0j); a, b = (z0 + s) / 2, (z0 - s) / 2; ze = a if abs(a - MU) > abs(b - MU) else b
    def v(q):
        d = q - MU; w = np.exp(-1j * al) - R * R * np.exp(1j * al) / d ** 2 + 1j * G / (2 * math.pi * d); J = 1 - 1 / q ** 2; return np.conj(w / J) / J
    out = []
    for _ in range(n):
        p = (ze + 1 / ze) / rot; out.append((p.real, -p.imag)); k1 = v(ze); k2 = v(ze + dt / 2 * k1); ze = ze + dt * k2
        if abs(ze - MU) < R * 1.0005: ze = MU + (ze - MU) / abs(ze - MU) * R * 1.0005
    return np.array(out)
def foil(c, x, y, k, al=.0, col=None, a=1, edge=None):
    p = poly([(x + u * k, y + v * k) for u, v in outline(al)]); c.drawPath(p, shade_line(x, y - .5 * k, x, y + .4 * k, [mix(col or SOFT, '#FFFFFF', .35), mix(col or SOFT, DEEP, .35)]) if a >= 1 else P(col or SOFT, a)); c.drawPath(p, P(edge or TEXT, a, 's', 5))
YS = (-1.35, -1.0, -.7, -.45, -.25, -.08, .12, .35, .65, 1.0)
def stream(c, x, y, k, al, t, a=1, col=None, dots=True, u=1, ys=YS):
    for i, y0 in enumerate(ys):
        T = track(y0, al); pts = [(x + px * k, y + py * k) for px, py in T[::9]]; pts = [q for q in pts if q[0] < x + 3.5 * k]; c.drawPath(partial(poly(pts, False), u), P(col or COOL, .34 * a, 's', 4))
        if dots and u >= 1:
            for j in range(4): m = int(((t * .22 + j / 4 + i * .037) % 1) * 690); px, py = T[m]; e = min(1, m / 60, (690 - m) / 60); circ(c, x + px * k, y + py * k, 7, P(col or COOL, a * max(0, e)))
def cloud(c, x, y, k, a=1): [circ(c, x + u * k, y + v * k, r * k, P('#FFFFFF', a)) for u, v, r in ((0, 0, 34), (38, -14, 42), (82, 0, 32), (40, 12, 34))]
def window(c, x, y, w, h, t, climb=0, wing=0, flap=0):
    p = rpath(x, y, w, h, 150)
    with clip(c, p):
        c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), shade_line(x, y, x, y + h, ['#5FB4E8', '#CDEBFA'])); g = y + h * .66 + climb * 420; c.drawRect(skia.Rect.MakeXYWH(x, g, w, 900), P('#6FA05B')); c.drawRect(skia.Rect.MakeXYWH(x, g + 30, w, 60), P('#5B616B'))
        for i in range(6): xx = x + w - ((t * 700 + i * 170) % (w + 170)); rr(c, xx, g + 54, 90, 10, 4, P('#FFFFFF', .9))
        for i in range(3): cloud(c, x + w - ((t * 60 + i * 260) % (w + 300)), y + 120 + i * 90 + climb * 60, .9, .9)
        if wing > 0:
            with at(c, x + w * .5, y + h * .72, 1, 0, wing): fill(c, poly([(-420, 160), (300, -30), (330, -14), (-160, 190)]), '#DCE6EC', 1, '#8FA6B3', 4); fill(c, poly([(-300 - 30 * flap, 168 + 26 * flap), (60 - 10 * flap, 84 + 26 * flap), (70, 74), (-280, 152)]), '#B9CAD4', 1, '#8FA6B3', 3)
    c.drawPath(p, P(SOFT, 1, 's', 26)); c.drawPath(p, P(CARD2, 1, 's', 8))
def lina(c, x, y, k, t, mood='worried', a=1, look=0): person(c, x, y, k, t, a, 1, '#5A2E55', 'scarf', EXTRA, mood, look)
def plane(c, x, y, s, r=0, a=1): icon(c, 'fluent-emoji-flat:airplane', x, y, s, a, r=r + 45)

# ---------- 1 the question ----------
@scene
def seat(c, t, q):
    window(c, 150, 170, 560, 740, t, q('lift', 3.5), 1); lina(c, 1010, 610 + 5 * math.sin(t * 9) * q('roar') * (1 - q('lift', 1, 1)), 1.35, t, 'worried', q.start(.6, .3), -1 if q.on('roar') else 0)
    chip(c, 1290, 210, 520, 'Seat 12A', 'by the window', q.start(.5)); chip(c, 1290, 374, 520, 'Lina', 'does not like flying', q('lina')); chip(c, 1290, 538, 520, '73 tonnes', 'leaves the ground', q('lift', .5, .2), CARD2, edge=KEY, bcol=KEY); pill(c, 'three questions', 1550, 724, 46, a=q('ask'), al='c')
@scene
def three(c, t, q):
    lina(c, 400, 560, 1.7, t, 'worried', q.start(.3), 1)
    for i, (cu, s) in enumerate((('q1', 'What is holding us up?'), ('q2', 'Why does the wing slide open?'), ('q3', 'Can it stop working?'))):
        a = q(cu)
        with rise(c, a): panel(c, 800, 200 + i * 200, 1010, 164, CARD2 if a < 1 or not q.on('pr') else CARD, 1, KEY if q.on(cu) and not q.on('pr') else None); number(c, i + 1, 880, 282 + i * 200, 40, [KEY, GOOD, BAD][i]); text(c, s, 950, 300 + i * 200, 56, None, 'N600', w=740)
        if q.on('pr'): ticked(c, 1748, 282 + i * 200, 30, q('pr', .5, .5 + i * .3))

# ---------- 2 the wrong answer ----------
AL = math.radians(7)
@scene
def myth(c, t, q):
    title(c, 'The answer you may have heard', q.start()); x, y, k = 960, 610, 235; w = q('wing', .7); n = q('no', .4)
    if w > 0:
        with at(c, 0, 0, 1, 0, w * (1 - .35 * n)): foil(c, x, y, k)
        O = [(x + u * k, y + v * k) for u, v in outline(0)]; top = O[:82]; bot = O[80:]
        c.drawPath(partial(poly(top[::-1], False), q('wing', 1.6, 1.6)), P(KEY, 1 - n * .5, 's', 12))
        if q.on('two'):
            u = ease2(q.since('race') / 3.2) if q.on('race') else 0
            for P_, col, m in ((top[::-1], BAD, 0), (bot, COOL, 1)):
                j = u * (len(P_) - 1); a, b = P_[int(j)], P_[min(len(P_) - 1, int(j) + 1)]; px, py = lerp(a[0], b[0], j % 1), lerp(a[1], b[1], j % 1); circ(c, px - 14, py + (-26 if m == 0 else 26), 20, P(col, q('two') * (1 - n * .5)))
    text(c, 'longer path', x, y - 210, 48, KEY, 'F800', 'c', q('wing', .5, 1.8) * (1 - n)); text(c, 'shorter path', x, y + 150, 44, COOL, 'F700', 'c', q('wing', .5, 2.4) * (1 - n))
    for i, (s, dl) in enumerate((('Faster on top', 0), ('Lower pressure', .7), ('Up you go', 1.5))):
        a = q('fast', .4, dl) * (1 - .6 * n); pill(c, s, 420 + i * 540, 840, 44, [KEY, COOL, GOOD][i], a=a, al='c')
        if i < 2: arrow(c, 420 + i * 540 + 190, 876, 420 + (i + 1) * 540 - 200, 876, SOFT, 7, q('fast', .3, dl + .5), a)
    if n > 0: crossed(c, 960, 560, 130, q('no', .6)); pill(c, 'Wrong', 960, 716, 60, BAD, a=q('no', .4, .3), al='c')
@scene
def test(c, t, q):
    title(c, 'Let’s test it', q.start()); f = q('flat', .4); x, y, k = 760, 560, 185; a = 1 - f
    if a > 0:
        with at(c, 0, 0, 1, 0, a):
            foil(c, x, y, k, AL); g = q.start(.5, .3); stream(c, x, y, k, AL, t, g * .6, MUTE, False)
            if q.on('go'):
                go_, top_ = q.at('see') + .3, q.at('top') + .9; tt = q.t; e = lerp(1.0, 5.05, clamp((tt - go_) / (top_ - go_))) if tt < top_ else min(6.6, 5.05 + (tt - top_) * .5)
                for y0 in np.linspace(-1.3, 1.1, 40):
                    T = track(round(float(y0), 3), AL); mid = T[int(np.argmin(abs(T[:, 0])))][1]; on = T[min(len(T) - 1, int(e / .01))]
                    if on[0] < 3.2: circ(c, x + on[0] * k, y + on[1] * k, 9, P(KEY if mid < -.05 else COOL, q('go')))
            text(c, 'top', x + 330, y - 230, 44, KEY, 'F800', 'c', q('go')); text(c, 'bottom', x + 330, y + 250, 44, COOL, 'F800', 'c', q('go'))
            chip(c, 1450, 300, 360, 'Smoke test', 'wind tunnel, Cambridge', q.start(.5, .8), z=44, zs=30); chip(c, 1450, 470, 360, 'Top is first', 'it does not wait', q('top'), CARD2, z=44, zs=30, edge=KEY)
    if f > 0:
        with at(c, 0, 0, 1, 0, f):
            u = q('fly', 5); px, py = lerp(420, 1440, u), 470 + 70 * math.sin(u * 7 + t * .8)
            with at(c, px, py, 2.5, -6 + 6 * math.cos(u * 7 + t)): fill(c, poly([(120, 0), (-90, -44), (-60, 0)]), '#FFFFFF'); fill(c, poly([(120, 0), (-60, 0), (-84, 30)]), '#C9DCE6'); fill(c, poly([(120, 0), (-60, 0), (-50, 40)]), '#9DB9C8')
            text(c, 'Flat wings: same distance, top and bottom', 960, 760, 50, None, 'F700', 'c'); pill(c, 'It still flies', 960, 804, 50, GOOD, a=q('fly', .4, .4), al='c')

# ---------- 3 what really happens ----------
def hand(c, x, y, k, r):
    with at(c, x, y, k, r):
        fill(c, blob([(-420, -30), (-150, -34), (-120, -40), (-20, -44), (120, -30), (196, -14), (200, 6), (120, 22), (-20, 36), (-120, 40), (-150, 36), (-420, 34)]), SKIN[1], 1, mix(SKIN[1], '#7A2E1E', .35), 5); rr(c, -470, -48, 220, 98, 20, P(EXTRA)); c.drawPath(blob([(-60, -40), (-10, -72), (50, -58), (70, -44)], False), P(SKIN[1], 1, 's', 30))
        for i in (-1, 1): line(c, 70, i * 8, 176, i * 5, P(mix(SKIN[1], '#7A2E1E', .35), 1, 's', 3))
@scene
def tilt(c, t, q):
    title(c, 'Your hand is a wing', q.start()); u = q('tilt', .7); r = -20 * u; y = 600 - 150 * bounce(q.since('tilt') / .9 - .2) if q.on('tilt') else 600
    for i in range(7):
        yy = 330 + i * 78; col = COOL
        for j in range(4): xx = 1810 - ((t * 620 + j * 430 + i * 97) % 1720); near = abs(yy - y) < 130 and xx < 1040; line(c, xx, yy + (u * 90 * clamp((1040 - xx) / 600) if near else 0), xx + 74, yy + (u * 90 * clamp((1040 - xx - 74) / 600) if near else 0), P(col, .55 * clamp((1810 - xx) / 200, 0, 1) * clamp((xx - 90) / 200), 's', 5))
    hand(c, 860, y, 1.25, r)
    if u > 0:
        arrow(c, 1010, y + 130, 960, y + 290, BAD, 12, q('down', .6)); text(c, 'air goes down', 1060, y + 250, 46, BAD, 'F800', 'l', q('down', .4, .2)); arrow(c, 860, y - 90, 860, y - 250, GOOD, 14, q('down', .6, 1.6)); text(c, 'hand goes up', 900, y - 190, 46, GOOD, 'F800', 'l', q('down', .4, 1.8))
    n = q('name')
    if n > 0:
        with at(c, 1400, 470, 1, 0, n): line(c, 0, 0, 380, 0, P(SOFT, .8, 's', 5)); line(c, 0, 0, 356, -130, P(KEY, 1, 's', 8)); c.drawArc(skia.Rect.MakeLTRB(-230, -230, 230, 230), 0, -20 * n, False, P(KEY, 1, 's', 8)); text(c, 'Angle of attack', 190, 80, 50, KEY, 'F800', 'c')
@scene
def turn(c, t, q):
    title(c, 'The wing throws air down', q.start()); x, y, k = 740, 560, 195; al = math.radians(11); u = q('air', 1.6) if q.on('air') else 0; foil(c, x, y, k, al); stream(c, x, y, k, al, t, 1, COOL, True, max(.02, u))
    b = q('bend', .5, .6); arrow(c, x + 520, y + 60, x + 640, y + 190, BAD, 12, b); text(c, 'leaves downward', x + 640, y + 262, 46, BAD, 'F800', 'c', b)
    s = q('both')
    if s > 0:
        for y0, col in ((.35, KEY), (.12, KEY), (-.45, KEY)): T = track(y0, al); c.drawPath(partial(poly([(x + p[0] * k, y + p[1] * k) for p in T[:640:8]], False), q('both', 1.6, .8)), P(col, .95, 's', 7))
        chip(c, 1390, 262, 420, 'Both sides turn it', 'top and bottom', s, z=44, zs=34, edge=KEY)
    chip(c, 1390, 426, 420, 'Push air down', 'air pushes you up', q('newton'), z=44, zs=34); L = q('lift', .7); arrow(c, x - 60, y - 60, x - 60, y - 300, GOOD, 18, L, head=40); text(c, 'LIFT', x - 30, y - 250, 60, GOOD, 'F800', 'l', L); pill(c, 'Newton’s third law', 1600, 590, 38, a=q('newton', .4, 3.2), al='c')
@scene
def pressure(c, t, q):
    title(c, 'How air pushes: pressure', q.start()); x, y, k = 740, 570, 190; al = math.radians(8); O = [(x + u * k, y + v * k) for u, v in outline(al)]; lo, hi = q('low', .8), q('high', .8)
    if lo > 0: glow(c, x - 110, y - 130, 330, COOL, .5 * lo)
    if hi > 0: glow(c, x - 60, y + 120, 280, BAD, .30 * hi)
    stream(c, x, y, k, al, t, q.start(.5) * (1 - q('press', .8))); foil(c, x, y, k, al); n = 22
    for i in range(n):
        j = int((i + .5) / n * len(O)); px, py = O[j]; a, b = O[j - 2], O[(j + 2) % len(O)]; nx, ny = (b[1] - a[1]), -(b[0] - a[0]); m = math.hypot(nx, ny) or 1; nx, ny = -nx / m, -ny / m
        top = ny < 0; s = 95 * (1 - .62 * lo if top else 1 + .22 * hi); w = 5 * math.sin(t * 5 + i); g = q('press', .5, .02 * i); col = COOL if top else BAD
        if g > 0: arrow(c, px + nx * (s + 16 + w), py + ny * (s + 16 + w), px + nx * 14, py + ny * 14, col, 7, 1, g, 20)
    chip(c, 1330, 250, 480, 'Top: lower', 'air bends around it', q('low'), z=46, zs=34, bcol=COOL); chip(c, 1330, 410, 480, 'Below: a bit higher', None, q('high'), z=44, bcol=BAD); D = q('diff'); arrow(c, x - 40, y + 330, x - 40, y + 190, GOOD, 18, D, head=40); text(c, 'more push from below', x + 10, y + 300, 44, GOOD, 'F800', 'l', D * (1 - q('speed')))
    h = q('speed'); note(c, 1330, 540, 480, 'Cause and effect', 'Low pressure pulls the air, so it speeds up. Not the other way round.', h, 36)
    if h > 0: T = track(.12, al); m = int((t * 190) % 640); [circ(c, x + T[min(m + d * 12, 759)][0] * k, y + T[min(m + d * 12, 759)][1] * k, 11 - d, P(KEY, h * (1 - d * .12))) for d in range(6)]
@scene
def camps(c, t, q):
    title(c, 'So who is right?', q.start(), al='c'); b = q('both')
    for i, (cu, h, s, col, w) in enumerate((('n', 'Newton’s side', 'The wing throws air down', KEY, 1), ('b', 'Bernoulli’s side', 'Pressure is lower on top', COOL, -1))):
        x = 110 + i * 870; a = q(cu)
        with rise(c, a):
            panel(c, x, 250, 830, 430, None, 1, GOOD if b > .5 else col, 5); text(c, h, x + 415, 330, 56, col, 'F800', 'c'); foil(c, x + 415, 480, 100, math.radians(9))
            if i == 0: [arrow(c, x + 610 + j * 44, 470 + j * 8, x + 640 + j * 44, 560 + j * 8, KEY, 8, clamp(.6 + .4 * math.sin(t * 3 + j))) for j in range(3)]
            else: glow(c, x + 380, 420, 150, COOL, .5); [arrow(c, x + 300 + j * 80, 610, x + 300 + j * 80, 540 - 8 * math.sin(t * 3 + j), BAD, 8) for j in range(4)]
            text(c, s, x + 415, 654, 42, None, 'F600', 'c')
    if b > 0: ticked(c, 960, 465, 62, b); pill(c, 'Both. Two ways to measure one push', 960, 740, 54, GOOD, a=q('both', .5, .4), al='c')
@scene
def size(c, t, q):
    title(c, 'How big is the push?', q.start()); plane(c, 470, 490 + 10 * math.sin(t * 1.4), 520, -8, q.start(.5)); chip(c, 110, 780, 350, '73 tonnes', 'weight', q('w'), z=52); chip(c, 490, 780, 350, '122 m²', 'wing area', q('a'), z=52)
    e = q('each')
    with rise(c, e): panel(c, 930, 236, 880, 260, CARD2, 1, KEY); text(c, '600 kg', 975, 390, 130, KEY, 'N600', 'l'); text(c, 'on every square meter', 975, 456, 42, None, 'F600', 'l'); sq = 150 + 6 * math.sin(t * 3); rr(c, 1560, 280, sq, sq, 10, P(KEY, .25)); rr(c, 1560, 280, sq, sq, 10, P(KEY, 1, 's', 6)); text(c, '1 m²', 1560 + sq / 2, 280 + sq / 2 + 16, 46, KEY, 'F800', 'c')
    p = q('pct')
    if p > 0:
        with rise(c, p): panel(c, 930, 540, 880, 372); text(c, 'Air pressure around you', 975, 614, 42, SOFT, 'F600', 'l'); rr(c, 975, 646, 790, 70, 20, P(COOL, .85)); g = q('pct', .9, .8); rr(c, 975, 646, 790 * .058 * g + 4, 70, 8, P(KEY)); text(c, 'about 6%', 975, 820, 92, KEY, 'N600', 'l', g); text(c, 'is all the wing needs', 975, 876, 42, None, 'F600', 'l', g)
@scene
def quiz1(c, t, q): quiz(c, q, 'What is holding us up?', [('r1', 'The wing turns air down', None), ('r2', 'Lower pressure on top', 'and higher below'), ('r3', 'The air pushes the wing up', None)])

# ---------- 4 more lift ----------
def dial(c, x, y, r, u, col): circ(c, x, y, r, P(DEEP)); c.drawArc(skia.Rect.MakeLTRB(x - r + 12, y - r + 12, x + r - 12, y + r - 12), 150, 240, False, P(TEXT, .2, 's', 12)); c.drawArc(skia.Rect.MakeLTRB(x - r + 12, y - r + 12, x + r - 12, y + r - 12), 150, 240 * clamp(u), False, P(col, 1, 's', 12)); an = math.radians(150 + 240 * u); line(c, x, y, x + math.cos(an) * r * .6, y + math.sin(an) * r * .6, P(TEXT, 1, 's', 8)); circ(c, x, y, 10, P(TEXT))
@scene
def four(c, t, q):
    title(c, 'Four things change the lift', q('k1', .5, -1)); e = q.start(.4) * (1 - q('k1', .4, -.6)); s = q('sq')
    if e > 0: plane(c, 960, 520 + 6 * math.sin(t * 3), 420, 0, e); arrow(c, 960, 320, 960, 180, GOOD, 14, q.start(.8, 1.2) * e, e, 34); arrow(c, 960, 720, 960, 860, BAD, 14, q.start(.8, .3) * e, e, 34); text(c, 'weight: fixed', 1000, 830, 50, BAD, 'F800', 'l', e); text(c, 'lift: ?', 1000, 230, 50, GOOD, 'F800', 'l', e * q.start(.4, 1.6))
    wob = lambda w: .5 + .4 * math.sin(t * w)
    P4 = [('k1', 'Speed', KEY, lambda c, x, y: dial(c, x, y, 105, wob(1.3), KEY)), ('k2', 'Angle', GOOD, lambda c, x, y: foil(c, x, y, 58, .05 + .25 * wob(1.5))), ('k3', 'Wing size, shape', COOL, lambda c, x, y: plane(c, x, y, 200 + 34 * wob(1.7))), ('k4', 'Thickness of air', EXTRA, lambda c, x, y: [circ(c, x - 90 + (i * 53) % 180, y - 80 + (i * 37) % 160 + 5 * math.sin(t * 2 + i), 7, P(EXTRA, 1 if i < 12 + 14 * wob(1.2) else .1)) for i in range(26)])]
    for i, (cu, h, col, pic) in enumerate(P4):
        x = 110 + i * 432; a = q(cu)
        with rise(c, a): panel(c, x, 260, 404, 440, CARD2 if i == 0 and s > 0 else None, 1, KEY if i == 0 and s > 0 else None, 6); pic(c, x + 202, 440); number(c, i + 1, x + 56, 314, 28, col); text(c, h, x + 202, 640, 46, col, 'F800', 'c', w=370)
    pill(c, 'counts twice', 312, 740, 52, a=s, al='c', k=q.pop('sq'))
@scene
def speed(c, t, q):
    title(c, 'Double the speed', q.start()); n = q('no')
    for i, (cu, kt, col) in enumerate((('one', 100, COOL), ('two', 200, KEY))):
        y = 270 + i * 300; a = q(cu); v = (i + 1) * 330
        with rise(c, a):
            panel(c, 110, y, 1700, 264, None, 1); text(c, f'{kt} knots', 160, y + 84, 60, col, 'F800', 'l')
            for j in range(3 + i * 3): xx = 520 - ((t * v + j * 150 / (1 + i)) % 400); line(c, xx, y + 130 + (j * 37) % 100, xx + 90, y + 130 + (j * 37) % 100, P(col, .5 * clamp((xx - 110) / 80), 's', 5))
            plane(c, 660, y + 140 + 5 * math.sin(t * 3), 190); g = q(cu, .8, .6) if i == 0 else q('no', 1.0, .5); m = 1 if i == 0 else 4
            for j in range(m): h = ease(g * m - j) if m > 1 else g; rr(c, 850 + j * 172, y + 104, 160 * max(.02, h), 116, 14, P(col, .95 if h > 0 else 0)); text(c, '20 t', 930 + j * 172, y + 178, 46, INK, 'F800', 'c', ease(h * 3 - 2), free=True)
            text(c, '20 tonnes' if i == 0 else '80 tonnes', 1770, y + 84, 60, col, 'F800', 'r', g); (i == 1) and text(c, 'twice the lift?', 1240, y + 180, 54, SOFT, 'N600', 'c', q('two', .4, 1.4) * (1 - n))
    e = q('why') * (1 - q('eq')); text(c, 'twice as much air', 700, 900, 46, COOL, 'F700', 'c', e); text(c, '×', 960, 900, 56, None, 'F800', 'c', q('why2') * (1 - q('eq'))); text(c, 'thrown twice as hard', 1230, 900, 46, BAD, 'F700', 'c', q('why2') * (1 - q('eq'))); formula(c, r'L=\frac{1}{2}\,\rho\,V^{2}\,S\,C_L', 960, 896, 60, KEY, q('eq', .5, .3))
@scene
def runway(c, t, q):
    title(c, 'The takeoff', q.start()); r = clamp(q.since('run') / 6.) if q.on('run') else 0; u = q('up', 2.4); gx = 330 + 760 * ease2(r); gy = 742 - 300 * u; H = q('hot', .5)
    c.drawRect(skia.Rect.MakeXYWH(110, 780, 1160, 14), P(SOFT, .8)); [rr(c, 110 + (i * 150 - gx * 0) % 1160, 812, 80, 8, 4, P(SOFT, .35)) for i in range(8)]; plane(c, gx, gy, 230, -12 * q('rot') - 6 * u)
    L = (r ** 2) * 1.0 + .35 * q('rot'); arrow(c, gx, gy - 80, gx, gy - 80 - 210 * min(1.25, L), GOOD, 14, 1 if L > .06 else 0, head=34); arrow(c, gx, gy + 60, gx, gy + 60 + 170, BAD, 14, q('run'), 1 - u * .3, 34) if u > .3 else None
    text(c, 'lift', gx + 30, gy - 90 - 150 * min(1.25, L), 44, GOOD, 'F800', 'l', clamp(L * 4 - .3)); text(c, 'weight', gx + 34, gy + 200, 44, BAD, 'F800', 'l', clamp(u * 3 - 1.5))
    steps(c, q, 1330, 250, 480, [('run', 'Run', 'lift grows with speed²'), ('rot', 'Nose up', 'the angle grows'), ('up', 'Lift beats weight', None)], h=130, z=44, zs=33); 
    if H > 0: icon(c, 'fluent-emoji-flat:sun', 200, 330, 130, H); icon(c, 'fluent-emoji-flat:snow-capped-mountain', 370, 335, 130, H)
    chip(c, 1330, 720, 480, 'Hot or high', 'thin air: more speed needed', H, CARD2, z=46, zs=34, edge=KEY)
@scene
def flaps(c, t, q):
    title(c, 'Why the wing opens', q.start()); x, y, k = 700, 520, 200; al = math.radians(6); f = q('flap', 1.6) * (1 - q('drag', 1.4, 1.6)); g = q('flap', 1.4, 1.2) * (1 - q('drag', 1.4, 1.6)); a0 = q.start(.5)
    with at(c, 0, 0, 1, 0, a0):
        for i in range(8):
            y0 = -236 + i * 78; pts = []
            for j in range(40): u = j / 39; px = x - 640 + u * 1360; d = 1 / (1 + (abs(y0 + 20) / 150) ** 2); pts.append((px, y + y0 - 70 * d * math.exp(-((u - .42) / .16) ** 2) * (1 if y0 < 60 else -.2) + (60 + 210 * f) * d * clamp((u - .55) / .45) ** 1.5))
            c.drawPath(poly(pts, False), P(COOL, .32, 's', 4)); [circ(c, *pts[int(((t * (.16 + .0) + m / 3 + i * .07) % 1) * 39)], 7, P(COOL, .9)) for m in range(3)]
        O = [(x + u * k, y + v * k) for u, v in outline(al)]
        with at(c, x + 330 + 70 * f, y + 66 + 50 * f, 1, 34 * f): fill(c, blob([(-120, -26), (0, -20), (130, 8), (0, 22), (-110, 18)]), KEY, 1, TEXT, 4)
        with at(c, x - 385 - 36 * g, y - 40 + 34 * g, 1, -26 * g): fill(c, blob([(-46, 20), (-30, -26), (40, -62), (30, -26), (-6, 26)]), GOOD, 1, TEXT, 4)
        foil(c, x, y, k, al)
    text(c, 'flap', x + 440, y + 290, 50, KEY, 'F800', 'c', q('flap', .4, .3) * (1 - q('drag', .5, 1.4))); text(c, 'slat', x - 470, y + 160, 50, GOOD, 'F800', 'c', q('flap', .4, 1.4) * (1 - q('drag', .5, 1.4)))
    chip(c, 1390, 250, 420, 'Slow', 'means less lift', q('slow'), z=48); chip(c, 1390, 410, 420, 'Bigger, curvier', 'turns more air', q('big'), z=48, edge=GOOD); chip(c, 1390, 570, 420, 'More drag', 'so fold them away', q('drag'), z=48, bcol=BAD); pill(c, 'That noise? The wing changing shape', 700, 836, 46, a=q('calm'), al='c')

# ---------- 5 when it stops ----------
CL = lambda d: 1.6 * d / 16 if d < 13 else 1.3 + .25 * math.sin((d - 13) / 4 * math.pi / 2) if d < 17 else max(.75, 1.55 - .2 * (d - 17))
@scene
def stall(c, t, q):
    title(c, 'Too steep', q.start()); d = 4 + 11 * q('more', 3.4) + 7 * q('sep', 1.2); x, y = 560, 580; s = q('sep', .8, .4); al = math.radians(d); k = 175
    for i, y0 in enumerate((-1.2, -.85, -.55, -.3, .5, .85, 1.2)):
        T = track(y0, math.radians(8)); up = y0 > -.1; pts = []
        for px, py in T[:700:14]: 
            lift = s * 120 * clamp((px + .9) / 2) if up else 0; pts.append((x + px * k, y + py * k - lift))
        pts = [p for p in pts if p[0] < 1120]; c.drawPath(poly(pts, False), P(COOL, .4, 's', 4)); m = int(((t * .25 + i * .13) % 1) * (len(pts) - 1)); circ(c, *pts[m], 7, P(COOL))
    foil(c, x, y, k, al)
    if s > 0:
        for i in range(9): an = t * 5 + i * 1.7; px, py = x + 40 + (i % 5) * 95 + 14 * math.sin(an), y - 80 + (i % 3) * 52 - (i % 5) * 6; c.drawPath(partial(blob([(px + math.cos(an + j * .8) * (6 + j * 4), py + math.sin(an + j * .8) * (6 + j * 4)) for j in range(8)], False), 1), P(BAD, .85 * s, 's', 5))
    X, Y = plot(c, q, 1270, 300, 520, 440, (0, 24), (0, 1.9), [], [(0, '0°'), (8, '8°'), (16, '16°'), (24, '24°')], [], 'angle', 'lift'); m = d; c.drawPath(poly([(X(v), Y(CL(v))) for v in np.linspace(0, m, 60)], False), P(BAD if m > 17.5 else GOOD, 1, 's', 9)); circ(c, X(m), Y(CL(m)), 15, P(KEY)); z = q('crit'); 
    if z > 0: rr(c, X(16), 300, X(20) - X(16), 440, 0, P(BAD, .22 * z)); text(c, '16° to 20°', X(18), 290, 40, BAD, 'F800', 'c', z)
    pill(c, 'Stall: the air lets go', 560, 826, 50, BAD, a=q('fall'), al='c')
@scene
def notengine(c, t, q):
    title(c, 'A stall is not an engine problem', q.start()); n = q('no')
    with rise(c, q('wrong')): bubble(c, '“The engine stopped.”', 130, 270, 660, 1, 46); crossed(c, 770, 280, 46, n) if n > 0 else None
    lina(c, 300, 640, 1.05, t, 'thinking', q('wrong'), 1)
    chip(c, 900, 250, 910, 'Engine at full power?', 'It can still stall', n, z=50, edge=BAD); chip(c, 900, 412, 910, 'Flying fast?', 'It can still stall', q('any'), z=50, edge=BAD); i_ = q('is') 
    pill(c, 'It’s the angle', 670, 540, 50, BAD, a=i_ * (1 - q('fix')), al='c')
    f = q('fix', 1.6, 1.2)
    with rise(c, q('fix')): panel(c, 900, 590, 910, 320, CARD2, 1, GOOD, 5); text(c, 'The cure: nose down', 950, 664, 52, GOOD, 'F800', 'l'); plane(c, 1130, 790, 200, -26 + 34 * f); arrow(c, 1290, 720, 1300, 850, GOOD, 12, f, bend=-20); foil(c, 1560, 800, 68, math.radians(22 - 17 * f), GOOD if f > .7 else BAD)
@scene
def engines(c, t, q):
    title(c, 'If the engines stop', q.start()); u = clamp((t - .3) / 8.5); x0, y0, x1, y1 = 260, 350, 1560, 700; c.drawPath(partial(poly([(x0, y0), (x1, y1)], False), u), P(KEY, .5, 's', 6)); plane(c, lerp(x0, x1, u), lerp(y0, y1, u) + 4 * math.sin(t * 3), 210, 12); g = q('glide')
    for i in range(6): xx = 1810 - ((t * 200 + i * 330) % 1900); cloud(c, xx, 300 + (i * 97) % 420, .8, .14)
    c.drawRect(skia.Rect.MakeXYWH(110, 850, 1700, 10), P(GOOD, .7)); arrow(c, 180, 380, 180, 820, COOL, 10, q('glide', .8, 2.2)); text(c, 'height', 214, 640, 44, COOL, 'F800', 'l', q('glide', .4, 2.4)); chip(c, 1130, 240, 680, 'It becomes a glider', 'air still flows, so the wing still lifts', g, z=50, edge=GOOD); text(c, 'speed', lerp(x0, x1, u) + 110, lerp(y0, y1, u) - 90, 44, KEY, 'F800', 'l', q('glide', .4, 2.8) * (1 - g * 0), w=200)
@scene
def quiz2(c, t, q): quiz(c, q, 'Name the four things that change lift', [('r1', 'Speed', 'squared'), ('r2', 'Angle of attack', None), ('r3', 'Wing size and shape', 'flaps change it'), ('r4', 'Air density', 'thin when hot or high')])

# ---------- 6 back in the seat ----------
@scene
def answers(c, t, q):
    window(c, 130, 190, 400, 560, t * .5, 1, 1); lina(c, 740, 610, 1.3, t, 'happy' if q.on('smile') else 'calm', q.start(.4), -1 if q.on('smile') else 0)
    for i, (cu, h, s, col) in enumerate((('a1', 'What holds us up?', 'Air turned down, pressure up', KEY), ('a2', 'Why does it open?', 'Enough lift at low speed', GOOD), ('a3', 'Can it stop?', 'Only if the angle is too steep', BAD))):
        y = 200 + i * 210; a = q(cu)
        with rise(c, a): panel(c, 1000, y, 810, 184); text(c, h, 1044, y + 74, 50, col, 'F800', 'l'); text(c, s, 1044, y + 138, 44, None, 'F600', 'l', q(cu, .4, 1.4), w=640); ticked(c, 1748, y + 92, 30, q(cu, .5, 2.2))
@scene
def mcq1(c, t, q): mcq(c, q, 1, 3, 'Two bits of air split at the front of a wing. What happens at the back?', ['They meet again', 'The top one arrives first', 'The bottom one arrives first', 'They stick to the wing'], 1, 'No rule says they must meet. Low pressure speeds up the air on top.')
@scene
def mcq2(c, t, q): mcq(c, q, 2, 3, 'From 100 to 300 knots, same angle. The lift becomes...', ['3 times bigger', '6 times bigger', '9 times bigger', 'The same'], 2, 'Speed is squared: 3 × 3 = 9.')
@scene
def mcq3(c, t, q): mcq(c, q, 3, 3, 'Nose high, engine at full power, the wing stalls. What first?', ['Add more power', 'Pull the nose up', 'Fold the flaps', 'Lower the nose'], 3, 'Too steep an angle caused it. Lower the angle and the air follows the wing again.')
@scene
def recap(c, t, q):
    recap(c, q, 'How planes stay up, in one breath', [('r1', 'Air down', 'a tilted wing turns it', lambda c, x, y: (foil(c, x - 10, y, 64, .18), arrow(c, x + 96, y + 20, x + 120, y + 96, KEY, 9))), ('r2', 'Pressure up', 'lower on top', lambda c, x, y: (glow(c, x, y - 40, 120, COOL, .6), foil(c, x, y, 64, .1), arrow(c, x, y + 120, x, y + 50, GOOD, 10))), ('r3', '2 × speed', '4 × the lift', lambda c, x, y: dial(c, x, y, 100, .3 + .6 * q('r3', 1.4), BAD)), ('r4', 'Too steep', 'it stalls', lambda c, x, y: foil(c, x, y, 64, .5, BAD)), ('r5', 'Nose down', 'it flies again', lambda c, x, y: plane(c, x, y, 190, 14))])
