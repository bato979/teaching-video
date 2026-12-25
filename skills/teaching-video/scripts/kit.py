"""Drawing kit for the scenes. Everything is drawn on a 1920 x 1080 canvas, whatever the output size.

Safe area: x 110 to 1810, y 130 to 930. The chapter bar is above it and the captions are below it.
A scene is a function  f(c, t, q)  marked with @scene. c = canvas, t = seconds since the scene began, q = cues.
    q('cue')            0 to 1, eased, over .5 s from the moment the narrator reaches [cue]
    q('cue', .8, .3)    over .8 s, starting .3 s late
    q.pop('cue')        same with a small bounce      q.on('cue')   True once reached
    q.since('cue')      seconds since the cue         q.left('cue') seconds until it
    q.span('a', 'b')    1 between two cues, fading at both ends
    q.start(.4)         0 to 1 from the start of the scene
See references/drawing-guide.md for every component with an example.
"""
import math, os, random, functools, json, re
import common
import skia
import numpy as np

W, H = 1920, 1080; X0, X1, Y0, Y1 = 110, 1810, 130, 930
THEMES = {  # background (3 stops), card, card2, deep, text, soft, mute, key, good, bad, cool, extra, ink (text on accents), note, title font
 'plum':   ['#5A1428','#3A0B19','#1B040A','#5E1729','#6E1D32','#2B0710','#FFF3EA','#E9CFC2','#C99AA0','#FFBE5C','#6AD6CB','#FF7263','#7FC8E8','#B9A2F0','#2B0710','#3B2408','N600'],
 'ocean':  ['#14506E','#0B3046','#041622','#14445E','#1B5472','#06202E','#F1FAFF','#C9E0EA','#8DB4C6','#FFC95C','#63E2B7','#FF8370','#83CFFF','#C5ABFF','#06202E','#3A2B08','N600'],
 'forest': ['#22543F','#13382B','#071B14','#1E4D3B','#275E49','#0A241B','#F6FBEF','#D3E4CF','#97B9A2','#F9CC55','#8FE59A','#FF8A6B','#8ED6E8','#CDB4F2','#0A241B','#3A2F08','N600'],
 'night':  ['#34327A','#1F1E50','#0C0B22','#2A2965','#35347C','#12112F','#F5F4FF','#D2D0EE','#9E9BCB','#FFCB57','#66E3C4','#FF7F8E','#86C5FF','#D3A9FF','#12112F','#3B2C0C','S600'],
 'clay':   ['#6A3420','#452012','#1F0C06','#63321F','#754029','#2A1108','#FFF5EA','#EED3BF','#CDA08A','#FFD166','#7FDDB4','#FF8B78','#8FD0EA','#E3B0E8','#2A1108','#41300A','N600'],
 'paper':  ['#FFFDF8','#FBF4E8','#F0E4D1','#FFFFFF','#F7EBDB','#F1E3CF','#2A1B14','#5D483D','#8B7467','#A85A00','#0E7C68','#C2372B','#1B6FA8','#7446B8','#FFFFFF','#FFF0CC','N600'],
}
NAMES = ['BG1','BG2','BG3','CARD','CARD2','DEEP','TEXT','SOFT','MUTE','KEY','GOOD','BAD','COOL','EXTRA','INK','NOTE','TITLE']
def use_theme(name, over=None):
    v = dict(zip(NAMES, THEMES.get(name, THEMES['plum']))); v.update(over or {}); globals().update(v); return v
RTL = False; ART = {}; LOG = None      # LOG collects boxes for check.py
LABELS = {'en': {'quiz': 'Test yourself', 'question': 'Question {n} of {of}'}, 'ar': {'quiz': 'اختبر نفسك', 'question': 'السؤال {n} من {of}'}}; WORDS = dict(LABELS['en'])
def setup(cfg, folder):
    global RTL
    RTL = cfg['lang'] in ('ar', 'fa', 'ur', 'he'); WORDS.update(LABELS.get(cfg['lang'], {})); WORDS.update(cfg.get('labels') or {}); f = os.path.join(folder, 'art.json')
    if os.path.exists(f): ART.update(json.load(open(f, encoding='utf-8')))
use_theme(os.environ.get('TV_THEME', 'plum'))
try:  # the running project sets the theme before scenes.py copies the names
    _c = json.load(open('project.json', encoding='utf-8')); use_theme(_c.get('theme', 'plum'), _c.get('colors')); setup({'lang': _c.get('lang', 'en'), 'labels': _c.get('labels')}, '.')
except (OSError, ValueError): pass

# ---------------- cues and timing ----------------
SCENES = {}
def scene(f): SCENES[f.__name__] = f; return globals().get(f.__name__, f)   # a scene may share a component's name
clamp = lambda x, a=0., b=1.: a if x < a else b if x > b else x
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease2(x): x = clamp(x); return x * x * (3 - 2 * x)
def bounce(x): x = clamp(x); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2
lerp = lambda a, b, t: a + (b - a) * t
class Cues:
    def __init__(s, t, cues, D): s.t, s.cues, s.D = t, cues, D
    def at(s, n):
        if isinstance(n, (int, float)): return n
        if n not in s.cues: raise KeyError(f'cue [{n}] is not in the script of this scene. It has: {", ".join(s.cues) or "none"}')
        return s.cues[n]
    def __call__(s, n, d=.5, dl=0): return 1. if n is None else ease((s.t - s.at(n) - dl) / d)
    def pop(s, n, d=.55, dl=0): return 1. if n is None else (bounce((s.t - s.at(n) - dl) / d) if s.t > s.at(n) + dl else 0.)
    def on(s, n, d=0): return s.t >= s.at(n) + d
    def since(s, n): return s.t - s.at(n)
    def left(s, n): return s.at(n) - s.t
    def start(s, d=.4, dl=0): return ease((s.t - dl) / d)
    def span(s, a, b=None, d=.35): return s(a, d) * (1 - (s(b, d) if b is not None else 0))

# ---------------- colour, paint, type ----------------
def rgb(c): c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
def hx(c, a=1.): return skia.Color(*rgb(c), int(255 * clamp(a)))
def mix(a, b, t): return '#%02X%02X%02X' % tuple(int(lerp(x, y, clamp(t))) for x, y in zip(rgb(a), rgb(b)))
def P(col, a=1, style='f', w=1, cap=True):
    p = skia.Paint(AntiAlias=True, Color=hx(col, a))
    if style == 's':
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w)
        if cap: p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def shade(x, y, r, cols): return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial((x, y), max(r, 1), [hx(k) for k in cols]))
def shade_line(x1, y1, x2, y2, cols): return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(x1, y1), (x2, y2)], [hx(*k) if isinstance(k, tuple) else hx(k) for k in cols]))
@functools.lru_cache(None)
def face(n): return skia.Typeface.MakeFromFile(os.path.join(common.FONTS, n + '.ttf'))
@functools.lru_cache(4000)
def font(n, z): f = skia.Font(face(n), z); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
@functools.lru_cache(None)
def has(n, ch): return face(n).unicharToGlyph(ord(ch)) != 0
isr = lambda ch: '\u0590' <= ch <= '\u08FF' or '\uFB1D' <= ch <= '\uFEFC'
@functools.lru_cache(None)
def hbf(n):
    import uharfbuzz as hb
    return hb.Font(hb.Face(hb.Blob.from_file_path(os.path.join(common.FONTS, n + '.ttf'))))
def _runs(s, n):
    """split into (text, font, right-to-left) in reading order"""
    ar = 'A700' if n[1:] >= '600' else 'A500'; sym = 'X700' if n[1:] >= '600' else 'X500'; d = []
    for i, ch in enumerate(s): d.append('R' if isr(ch) and not ch.isdigit() else 'L' if ch.isalnum() else 'N')
    base = 'R' if (RTL and any(k == 'R' for k in d)) or ('R' in d and 'L' not in d) else 'L'
    for i, k in enumerate(d):
        if k == 'N':
            a = next((d[j] for j in range(i - 1, -1, -1) if d[j] != 'N'), base); b = next((d[j] for j in range(i + 1, len(d)) if d[j] != 'N'), base)
            m, o = i > 0 and s[i - 1].isdigit(), i + 1 < len(s) and s[i + 1].isdigit(); near = (m and o) if s[i] in '.,:/' else (m or o)
            d[i] = 'n' + ('L' if near and s[i] in '.,:%/+−-×' else a if a == b else base)
    out = []
    for ch, k in zip(s, d):
        k = k[-1]; f = n if has(n, ch) and k == 'L' else ar if k == 'R' and has(ar, ch) else n if has(n, ch) else sym if has(sym, ch) else ar if has(ar, ch) else n
        if out and out[-1][1] == f and out[-1][2] == (k == 'R'): out[-1][0] += ch
        else: out.append([ch, f, k == 'R'])
    if base == 'R': out.reverse()
    else:  # keep neighbouring right-to-left pieces in their own order
        i = 0
        while i < len(out):
            j = i
            while j < len(out) and out[j][2]: j += 1
            if j - i > 1: out[i:j] = out[i:j][::-1]
            i = max(j, i + 1)
    return out
@functools.lru_cache(6000)
def shape(s, n, z):
    """-> (picture of the text or None when plain drawing is enough, width)"""
    if all(has(n, ch) for ch in s) and not any(isr(ch) for ch in s): return None, font(n, z).measureText(s)
    import uharfbuzz as hb
    b = skia.TextBlobBuilder(); x = 0.
    for txt, f, r in _runs(s, n):
        buf = hb.Buffer(); buf.add_str(txt); buf.guess_segment_properties(); buf.direction = 'rtl' if r else 'ltr'; hb.shape(hbf(f), buf); k = z / hbf(f).face.upem; g, p = [], []
        for i, q in zip(buf.glyph_infos, buf.glyph_positions): g.append(i.codepoint); p.append(skia.Point(x + q.x_offset * k, -q.y_offset * k)); x += q.x_advance * k
        if g: b.allocRunPos(font(f, z), g, p)
    return b.make(), x
def tw(s, n='F600', z=44): return shape(s, n, round(z, 1))[1]
def fitsize(s, n, z, w, low=.6):
    k = tw(s, n, z); return z if k <= w else max(z * low, z * w / k)
_alpha = [1.]
def _note(kind, c, r, **k):
    m = c.getTotalMatrix().mapRect(skia.Rect.MakeLTRB(*r))
    LOG.append(dict(kind=kind, box=(m.left(), m.top(), m.right(), m.bottom()), **k))
def text(c, s, x, y, z=44, col=None, n='F600', al=None, a=1, w=None, free=False):
    """one line. y is the baseline. al: l, c, r. w: shrink to this width if needed. free=True: allowed to sit on other text"""
    if a <= 0.004 or not s: return 0
    s = str(s); col = col or TEXT; al = al or ('r' if RTL else 'l')
    if w: z = fitsize(s, n, z, w)
    z = round(z, 1); blob, k = shape(s, n, z)
    if al == 'c': x -= k / 2
    elif al == 'r': x -= k
    c.drawTextBlob(blob, x, y, P(col, a)) if blob else c.drawString(s, x, y, font(n, z), P(col, a))
    if LOG is not None and a * _alpha[-1] > .3: _note('text', c, (x, y - z * .72, x + k, y + z * .2), s=s, col=col, z=z, free=free, sc=abs(c.getTotalMatrix().getScaleX()))
    return k
def wrap(s, n, z, mw):
    out, cur = [], ''
    for part in str(s).split('\n'):
        for k in part.split():
            t = (cur + ' ' + k).strip()
            if tw(t, n, z) > mw and cur: out.append(cur); cur = k
            else: cur = t
        out.append(cur); cur = ''
    return out
def para(c, s, x, y, z=42, w=800, lh=1.28, n='F600', **k):
    L = wrap(s, n, z, w); [text(c, l, x, y + i * z * lh, z, n=n, w=w, **k) for i, l in enumerate(L)]; return len(L) * z * lh

# ---------------- shapes ----------------
def rr(c, x, y, w, h, r, p): c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, p)
def circ(c, x, y, r, p): c.drawCircle(x, y, max(r, 0), p)
def line(c, x1, y1, x2, y2, p): c.drawLine(x1, y1, x2, y2, p)
@functools.lru_cache(300)
def _shadow(w, h, r):
    sf = skia.Surface(w + 120, h + 120); p = P('#000000', .26); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18)); rr(sf.getCanvas(), 60, 60, w, h, r, p); return sf.makeImageSnapshot()
def panel(c, x, y, w, h, col=None, a=1, edge=None, ew=4, r=28, shadow=True):
    if a <= 0.004: return
    col = col or CARD
    if shadow: c.drawImage(_shadow(round(w), round(h), r), x - 60, y - 48, skia.SamplingOptions(), skia.Paint(Alphaf=clamp(a)))
    rr(c, x, y, w, h, r, P(col, a))
    if edge: rr(c, x, y, w, h, r, P(edge, a, 's', ew))
    if LOG is not None and a * _alpha[-1] > .3: _note('panel', c, (x, y, x + w, y + h), col=col)
def glow(c, x, y, r, col, a=1): circ(c, x, y, r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial((x, y), max(r, 1), [hx(col, a), hx(col, 0)])))
def blob(pts, closed=True):
    """smooth path through points: the easy way to draw organic shapes"""
    p = skia.Path(); n = len(pts); p.moveTo(*pts[0])
    for i in range(n if closed else n - 1):
        a, b, d, e = (pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]) if closed else (pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)])
        p.cubicTo(b[0] + (d[0] - a[0]) / 6, b[1] + (d[1] - a[1]) / 6, d[0] - (e[0] - b[0]) / 6, d[1] - (e[1] - b[1]) / 6, *d)
    if closed: p.close()
    return p
def poly(pts, closed=True):
    p = skia.Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]
    if closed: p.close()
    return p
def fill(c, path, col, a=1, edge=None, ew=5): c.drawPath(path, P(col, a)); edge and c.drawPath(path, P(edge, a, 's', ew))
def partial(path, t):
    """the first part of a path, for lines that draw themselves"""
    if t >= 1: return path
    out = skia.Path(); m = skia.PathMeasure(path, False)
    while True:
        m.getSegment(0, m.getLength() * clamp(t), out, True)
        if not m.nextContour(): return out
class at:
    """with at(c, x, y, scale, turn, alpha): draw around (0, 0)"""
    def __init__(s, c, x=0, y=0, k=1, r=0, a=1): s.v = (c, x, y, k, r, a)
    def __enter__(s):
        c, x, y, k, r, a = s.v; s.n = c.save(); _alpha.append(_alpha[-1] * clamp(a))
        if a < 1: c.saveLayerAlpha(None, int(255 * clamp(a)))
        c.translate(x, y)
        if r: c.rotate(r)
        if k != 1: c.scale(k, k)
        return c
    def __exit__(s, *z): s.v[0].restoreToCount(s.n); _alpha.pop()
def rise(c, a, d=30): return at(c, 0, d * (1 - a), 1, 0, a)     # fade in while moving up
class clip:
    def __init__(s, c, path): s.c, s.p = c, path
    def __enter__(s): s.n = s.c.save(); s.c.clipPath(s.p, True)
    def __exit__(s, *z): s.c.restoreToCount(s.n)
def rpath(x, y, w, h, r=24): p = skia.Path(); p.addRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r); return p
def arrow(c, x1, y1, x2, y2, col=None, w=8, t=1, a=1, head=26, bend=0, dash=False):
    """draws itself as t goes 0 to 1. bend: sideways curve in pixels"""
    if t <= 0.01 or a <= 0: return
    col = col or KEY; mx, my = (x1 + x2) / 2, (y1 + y2) / 2; L = math.hypot(x2 - x1, y2 - y1) or 1; mx += -(y2 - y1) / L * bend * 2; my += (x2 - x1) / L * bend * 2
    B = lambda u: ((1 - u) ** 2 * x1 + 2 * u * (1 - u) * mx + u * u * x2, (1 - u) ** 2 * y1 + 2 * u * (1 - u) * my + u * u * y2)
    ex, ey = B(t); px, py = B(max(0, t - .04)); an = math.atan2(ey - py, ex - px); k = min(1, t * L / head / 1.4); head *= k
    stop = max(0, t - head * .7 / L); p = P(col, a, 's', w)
    if dash: p.setPathEffect(skia.DashPathEffect.Make([w * 2, w * 2], 0))
    c.drawPath(poly([B(stop * i / 16) for i in range(17)], False), p)
    fill(c, poly([(ex, ey)] + [(ex - head * math.cos(an + s * .5), ey - head * math.sin(an + s * .5)) for s in (-1, 1)]), col, a)
def flow(c, x1, y1, x2, y2, t, col=None, n=5, r=7, a=1, speed=.5):
    """dots that keep moving along a line: current, blood, traffic, money"""
    for i in range(n): u = (t * speed + i / n) % 1; circ(c, lerp(x1, x2, u), lerp(y1, y2, u), r, P(col or KEY, a * math.sin(u * math.pi) ** .5))
def _mark(c, x, y, r, t):
    if LOG is not None and t > .6 and _alpha[-1] > .3: _note('mark', c, (x - r * .8, y - r * .8, x + r * .8, y + r * .8))
def ticked(c, x, y, r=30, t=1, col=None, a=1):
    _mark(c, x, y, r, t)
    circ(c, x, y, r * bounce(t), P(col or GOOD, a)); c.drawPath(partial(poly([(x - r * .42, y + r * .05), (x - r * .1, y + r * .36), (x + r * .46, y - r * .32)], False), ease(t * 1.6 - .5)), P(INK, a, 's', r * .2))
def crossed(c, x, y, r=30, t=1, col=None, a=1):
    _mark(c, x, y, r, t)
    circ(c, x, y, r * bounce(t), P(col or BAD, a)); d = r * .34 * ease(t * 1.6 - .5)
    for s in (-1, 1): line(c, x - d, y - d * s, x + d, y + d * s, P(INK, a, 's', r * .2))
def number(c, n, x, y, r=30, col=None, a=1): circ(c, x, y, r, P(col or KEY, a)); text(c, n, x, y + r * .4, r * 1.15, INK, 'F800', 'c', a, free=True)
def ring(c, x, y, r, left, total):
    circ(c, x, y, r, P(CARD2)); c.drawArc(skia.Rect.MakeLTRB(x - r, y - r, x + r, y + r), -90, -360 * clamp(left / total), False, P(KEY, 1, 's', 14)); text(c, max(1, math.ceil(left)), x, y + r * .3, r * .9, TEXT, 'F800', 'c')

# ---------------- pictures ----------------
_svg = {}
def svgdom(s):
    b = s.encode(); d = skia.SVGDOM.MakeFromStream(skia.MemoryStream.MakeCopy(b))
    if d: d.setContainerSize(skia.Size(100, 100))
    return d
def icon(c, name, x, y, size=120, a=1, col=None, k=1, r=0):
    """a picture saved with art.py, centred on x, y. col recolours one-colour icons"""
    if a <= 0 or k <= 0: return
    key = (name, col)
    if key not in _svg:
        if name not in ART: raise KeyError(f'No picture called {name}. Fetch it: python3 scripts/art.py get {name}')
        s = ART[name].replace('currentColor', col or TEXT); _svg[key] = svgdom(s)
    with at(c, x, y, size / 100 * k, r, a): c.translate(-50, -50); _svg[key] and _svg[key].render(c)
@functools.lru_cache(400)
def _math(s, z):
    from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties; import matplotlib
    matplotlib.rcParams['mathtext.fontset'] = 'stix'; tp = TextPath((0, 0), s if '$' in s else f'${s}$', size=z, prop=FontProperties(family='STIXGeneral')); p = skia.Path(); V = tp.vertices; C = tp.codes; i = 0
    while i < len(V):
        k = C[i]; v = V[i]
        if k == 1: p.moveTo(v[0], -v[1]); i += 1
        elif k == 2: p.lineTo(v[0], -v[1]); i += 1
        elif k == 3: p.quadTo(v[0], -v[1], V[i + 1][0], -V[i + 1][1]); i += 2
        elif k == 4: p.cubicTo(v[0], -v[1], V[i + 1][0], -V[i + 1][1], V[i + 2][0], -V[i + 2][1]); i += 3
        else: p.close(); i += 1
    return p, p.getBounds()
def formula(c, s, x, y, z=64, col=None, a=1, al='c'):
    """LaTeX-style formula: formula(c, r'F = \\frac{m v^2}{r}', 960, 500, 90)"""
    if a <= 0: return 0
    p, b = _math(s, z); x -= {'l': 0, 'c': b.width() / 2, 'r': b.width()}[al] + b.left(); q = skia.Path(p); q.offset(x, y); c.drawPath(q, P(col or TEXT, a))
    if LOG is not None and a * _alpha[-1] > .3: _note('text', c, (b.left() + x, b.top() + y, b.right() + x, b.bottom() + y), s=s, col=col or TEXT, z=z, free=False, sc=1)
    return b.width()
SKIN = ['#F7D3B5', '#E8B48C', '#C98A5E', '#8D5A3B']
def person(c, x, y, k=1, t=0, a=1, skin=1, hair='#3A2420', style='short', top=None, mood='calm', look=0):
    """head and shoulders, about 320 wide and 400 tall, centred. style: short, long, scarf, headdress, bald. mood: calm, happy, worried, thinking"""
    if a <= 0: return
    sk = SKIN[skin] if isinstance(skin, int) else skin; dk = mix(sk, '#7A2E1E', .35); top = top or COOL; bob = 4 * math.sin(t * 1.5)
    with at(c, x, y + bob * k, k, 0, a):
        if style == 'long': fill(c, blob([(-92, -100), (-70, -168), (0, -190), (70, -168), (92, -100), (104, 40), (70, 80), (-70, 80), (-104, 40)]), hair)
        fill(c, blob([(-160, 210), (-150, 110), (-90, 70), (0, 62), (90, 70), (150, 110), (160, 210), (0, 214)]), top); rr(c, -30, 10, 60, 74, 26, P(dk))
        if style == 'scarf': fill(c, blob([(-104, -70), (-80, -160), (0, -196), (80, -160), (104, -70), (112, 40), (128, 120), (0, 160), (-128, 120), (-112, 40)]), hair)
        if style == 'headdress': fill(c, blob([(-100, -80), (-70, -172), (0, -194), (70, -172), (100, -80), (132, 60), (120, 150), (84, 40), (-84, 40), (-120, 150), (-132, 60)]), '#FFFFFF')
        c.drawOval(skia.Rect.MakeLTRB(-72, -142, 72, 44), shade(-16, -70, 150, [mix(sk, '#FFFFFF', .25), sk]))
        if style in ('short', 'long'): fill(c, blob([(-78, -60), (-82, -120), (-40, -168), (20, -172), (72, -140), (80, -62), (58, -108), (10, -120), (-40, -108)]), hair)
        if style == 'scarf': c.drawPath(blob([(-72, -40), (-62, -112), (0, -142), (62, -112), (72, -40)], False), P(mix(hair, '#FFFFFF', .2), 1, 's', 16))
        if style == 'headdress': c.drawPath(blob([(-84, -110), (0, -150), (84, -110)], False), P('#1A1A1A', 1, 's', 15))
        shut = 1 if (t % 4.1) < .13 else 0; w = {'worried': 6, 'thinking': -3}.get(mood, 0)
        for m in (-1, 1):
            if shut: line(c, m * 28 - 9, -46, m * 28 + 9, -46, P('#2A1712', 1, 's', 5))
            else: circ(c, m * 28 + look * 7, -46, 8, P('#2A1712')); circ(c, m * 28 + look * 7 - 2, -49, 2.6, P('#FFFFFF'))
            line(c, m * 42, -72 + w * .6, m * 16, -74 - w, P(mix(hair if style in ('short', 'long') else '#3A2420', '#2A1712', .4), 1, 's', 6)); circ(c, m * 44, -16, 11, P('#E86F5A', .22))
        q = skia.Path(); d = {'happy': 16, 'worried': -9, 'thinking': 1}.get(mood, 7); q.moveTo(-20, 4 - d * .3); q.quadTo(0, 4 + d, 20, 4 - d * .3); c.drawPath(q, P('#8A2F2A', 1, 's', 5.5)); q = skia.Path(); q.moveTo(2, -34); q.quadTo(10, -18, -2, -16); c.drawPath(q, P(dk, 1, 's', 4))
def bubble(c, s, x, y, w, a=1, z=42, tail='l', col=None, tcol=None):
    """speech bubble, top left at x, y. Good for the wrong idea a learner has"""
    if a <= 0: return 0
    L = wrap(s, 'F600', z, w - 80); h = len(L) * z * 1.28 + 62; col = col or TEXT; tcol = tcol or CARD
    with rise(c, a):
        tx = x + 60 if tail == 'l' else x + w - 60; d = -46 if tail == 'l' else 46; fill(c, poly([(tx - 22, y + h - 4), (tx + 22, y + h - 4), (tx + d, y + h + 40)]), col); panel(c, x, y, w, h, col, 1)
        for i, l in enumerate(L): text(c, l, x + w / 2, y + 40 + z * .72 + i * z * 1.28 - 4, z, tcol, 'F600', 'c')
    return h

# ---------------- page furniture ----------------
def title(c, s, a=1, x=None, y=196, z=72, al=None, col=None, w=None):
    al = al or ('r' if RTL else 'l'); x = x if x is not None else {'l': X0, 'r': X1, 'c': W / 2}[al]; text(c, s, x, y - 14 * (1 - a), z, col, TITLE, al, a, w=w or X1 - X0)
def tag(c, s, a=1, star=True):
    """small gold badge in the top corner: a point the teacher stressed, or where a claim comes from"""
    if a <= 0: return
    w = tw(s, 'F700', 32) + (88 if star else 52); x = X0 if RTL else X1 - w
    with at(c, x, 66, 1, 0, a):
        rr(c, 0, 0, w, 56, 28, P(NOTE)); rr(c, 0, 0, w, 56, 28, P(KEY, 1, 's', 3)); sx = w - 36 if RTL else 36
        if star: fill(c, poly([(sx + math.cos(-math.pi / 2 + i * math.pi / 5) * (17 if i % 2 == 0 else 7.5), 28 + math.sin(-math.pi / 2 + i * math.pi / 5) * (17 if i % 2 == 0 else 7.5)) for i in range(10)]), KEY)
        text(c, s, (w - 64 if RTL else 64) if star else w / 2, 39, 32, KEY, 'F700', None if star else 'c')
def pill(c, s, x, y, z=40, bg=None, col=None, a=1, al='l', k=1):
    """rounded label. y is its top"""
    w = tw(s, 'F700', z) + 52; h = z * 1.62; x -= {'l': 0, 'c': w / 2, 'r': w}[al]
    if a > 0 and k > 0:
        with at(c, x + w / 2, y + h / 2, k, 0, a): rr(c, -w / 2, -h / 2, w, h, h / 2, P(bg or KEY)); text(c, s, 0, z * .35, z, col or INK, 'F700', 'c', free=True)
    return w
def chip(c, x, y, w, big, small=None, a=1, col=None, h=None, pic=None, edge=None, z=50, zs=36, bcol=None):
    """fact card: big words, small words under them, a picture on the side. pic(c, x, y) draws it"""
    if a <= 0: return
    h = h or (132 if small else 100); pad = 34 + (84 if pic else 0); ww = w - pad - 30
    with rise(c, a):
        panel(c, x, y, w, h, col, 1, edge); tx = x + w - pad if RTL else x + pad; pic and pic(c, x + w - 64 if RTL else x + 64, y + h / 2)
        if small: text(c, big, tx, y + h / 2 - 2, z, bcol, 'F800', w=ww); text(c, small, tx, y + h / 2 + zs * 1.2, zs, SOFT, 'F500', w=ww)
        else: text(c, big, tx, y + h / 2 + z * .35, z, bcol, 'F700', w=ww)
def note(c, x, y, w, head, body, a=1, z=38):
    """gold-edged box: a warning, a place where sources disagree, an exam trap. returns its height"""
    L = wrap(body, 'F600', z, w - 72); h = 92 + len(L) * z * 1.28 + 10
    if a > 0:
        with rise(c, a):
            panel(c, x, y, w, h, NOTE, 1, KEY, 4); tx = x + w - 36 if RTL else x + 36; text(c, head, tx, y + 58, 36, KEY, 'F800', w=w - 72)
            for i, l in enumerate(L): text(c, l, tx, y + 110 + i * z * 1.28, z)
    return h

# ---------------- timed components: items carry the cue that brings them in ----------------
def bullets(c, q, x, y, w, items, z=44, gap=28, dot=None):
    """items: (cue, 'text') or (cue, 'text', colour)"""
    for it in items:
        a = q(it[0]); L = wrap(it[1], 'F600', z, w - 50)
        with rise(c, a):
            circ(c, x + w - 12 if RTL else x + 12, y - z * .32, 8, P(it[2] if len(it) > 2 else dot or KEY)); [text(c, l, x + w - 44 if RTL else x + 44, y + i * z * 1.25, z) for i, l in enumerate(L)]
        y += len(L) * z * 1.25 + gap
    return y
def steps(c, q, x, y, w, items, h=None, gap=22, z=50, zs=38, cols=None):
    """numbered cards down the page. items: (cue, 'head', 'sub' or None)"""
    n = len(items); h = h or min(170, (Y1 - y - gap * (n - 1)) / n); cols = cols or [KEY, GOOD, COOL, BAD, EXTRA, KEY, GOOD]
    for i, (cu, head, sub) in enumerate(items):
        a = q(cu); yy = y + i * (h + gap)
        with rise(c, a):
            panel(c, x, yy, w, h); nx = x + w - 66 if RTL else x + 66; tx = x + w - 128 if RTL else x + 128; number(c, i + 1, nx, yy + h / 2, 32, cols[i % len(cols)])
            if sub: text(c, head, tx, yy + h / 2 - 6, z, None, 'F800', w=w - 160); text(c, sub, tx, yy + h / 2 + zs * 1.15, zs, SOFT, 'F500', w=w - 160)
            else: text(c, head, tx, yy + h / 2 + z * .35, z, None, 'F700', w=w - 160)
def columns(c, q, cols, y=246, h=670, gap=30, z=42):
    """side by side cards. each: dict(cue, head, col, sub, items=[(cue, text)], pic=f(c, x, y))"""
    n = len(cols); w = (X1 - X0 - gap * (n - 1)) / n
    for i, k in enumerate(cols):
        i_ = n - 1 - i if RTL else i; x = X0 + i_ * (w + gap); a = q(k['cue']); col = k.get('col') or [KEY, GOOD, BAD, COOL, EXTRA][i % 5]
        with rise(c, a):
            panel(c, x, y, w, h, None, 1, col, 5); tx = x + w - 40 if RTL else x + 40; text(c, k['head'], tx, y + 78, 56, col, 'F800', w=w - 80); yy = y + 130
            if k.get('sub'): yy += para(c, k['sub'], tx, yy, 38, w - 80, col=SOFT) + 8
            if k.get('pic'): k['pic'](c, x + w / 2, yy + k.get('ph', 210) / 2); yy += k.get('ph', 210) + 14
            its = k.get('items', []); zz = z
            while zz > 32 and sum(len(wrap(i[1], 'F600', zz, w - 122)) * zz * 1.25 + 24 for i in its) > y + h - yy - 46: zz -= 2
            bullets(c, q, x + 36, yy + 40, w - 72, its, zz, 24, dot=col)
def chain(c, q, nodes, y=520, r=104, z=42, x0=None, x1=None):
    """circles joined by arrows: causes, stages, a pathway. nodes: (cue, 'label', pic, 'words on the arrow after it' or None)"""
    n = len(nodes); x0 = x0 or X0 + r + 60; x1 = x1 or X1 - r - 60; X = [lerp(x0, x1, i / max(1, n - 1)) for i in range(n)]; cols = [KEY, COOL, GOOD, BAD, EXTRA, KEY]
    if RTL: X.reverse()
    for i, nd in enumerate(nodes):
        a = q.pop(nd[0])
        if i + 1 < n:
            u = q(nodes[i + 1][0], .6, -.5) if q.at(nodes[i + 1][0]) > .5 else q(nodes[i + 1][0]); s = 1 if X[i + 1] > X[i] else -1; arrow(c, X[i] + s * (r + 16), y, X[i + 1] - s * (r + 16), y, cols[i % 6], 9, u)
            if len(nd) > 3 and nd[3]: text(c, nd[3], (X[i] + X[i + 1]) / 2, y - 30, 36, SOFT, 'F700', 'c', u, w=abs(X[i + 1] - X[i]) - 2 * r - 20)
        if a <= 0: continue
        with at(c, X[i], y, a): circ(c, 0, 0, r, P(CARD2)); circ(c, 0, 0, r, P(cols[i % 6], 1, 's', 7)); nd[2] and nd[2](c, 0, 0)
        for j, l in enumerate(wrap(nd[1], 'F700', z, (x1 - x0) / max(1, n - 1) - 24 if n > 1 else 600)): text(c, l, X[i], y + r + 62 + j * z * 1.2, z, None, 'F700', 'c', clamp(a))
def bignum(c, s, x, y, a=1, label=None, sub=None, z=250, col=None):
    """one huge figure and what it means"""
    if a <= 0: return
    with at(c, x, y, .92 + .08 * a, 0, a): text(c, s, 0, 0, z, col or KEY, TITLE, 'c', w=1600); label and text(c, label, 0, z * .36, 56, None, 'F700', 'c', w=1600); sub and text(c, sub, 0, z * .36 + 62, 42, SOFT, 'F500', 'c', w=1600)
def bars(c, q, x, y, w, items, vmax=None, h=54, gap=46, z=42):
    """items: (cue, 'label', value, 'shown value', colour or None)"""
    vmax = vmax or max(i[2] for i in items)
    for i, it in enumerate(items):
        yy = y + i * (h + gap + z); a = q(it[0], .4); g = ease((q.since(it[0]) - .15) / .9) if it[0] is not None else 1; col = (it[4] if len(it) > 4 else None) or [KEY, GOOD, BAD, COOL][i % 4]
        with rise(c, a, 16):
            text(c, it[1], x + w if RTL else x, yy, z, None, 'F600', w=w * .74); text(c, it[3], x if RTL else x + w, yy, z * 1.1, col, 'F800', 'l' if RTL else 'r'); rr(c, x, yy + 18, w, h, h / 2, P(TEXT, .1)); b = max(h, w * it[2] / vmax * g); rr(c, x + w - b if RTL else x, yy + 18, b, h, h / 2, P(col))
    return y + len(items) * (h + gap + z)
def donut(c, q, x, y, r, parts, width=90, mid=None, mid2=None):
    """parts: (cue, percent, colour)"""
    circ(c, x, y, r, P(TEXT, .1, 's', width)); st = -90.
    for cu, p, col in parts:
        g = ease2(q.since(cu) / .9) if cu is not None else 1
        if g > 0: c.drawArc(skia.Rect.MakeLTRB(x - r, y - r, x + r, y + r), st + .8, max(.1, (p * 3.6 - 1.6) * g), False, P(col, 1, 's', width, False))
        st += p * 3.6
    mid and text(c, mid, x, y + (4 if mid2 else 20), 60, None, 'F800', 'c', w=2 * r - width - 30); mid2 and text(c, mid2, x, y + 58, 40, SOFT, 'F600', 'c', w=2 * r - width - 30)
def timeline(c, q, y, lo, hi, marks=(), spans=(), x0=200, x1=1720, cue=None):
    """marks: (cue, value, 'label', 'above' or 'below'). spans: (cue, from, to, 'label', colour)"""
    X = lambda v: lerp(x0, x1, (v - lo) / (hi - lo)) if not RTL else lerp(x1, x0, (v - lo) / (hi - lo)); g = q(cue, .8) if cue else q.start(.8); a_, b_ = (x0, lerp(x0, x1, g)) if not RTL else (lerp(x1, x0, g), x1); rr(c, a_, y - 20, max(1, b_ - a_), 40, 10, P(TEXT, .16))
    for cu, a, b, lab, col in spans:
        g = q(cu, .7)
        if g > 0: xa, xb = sorted((X(a), X(lerp(a, b, g)))); rr(c, xa, y - 20, max(2, xb - xa), 40, 6, P(col)); text(c, lab, (X(a) + X(b)) / 2, y - 48, 42, col, 'F800', 'c', g, w=max(260, abs(X(b) - X(a)) + 60))
    for cu, v, lab, pos in marks:
        a = q(cu); s = -1 if pos == 'above' else 1
        with rise(c, a, 16 * s): line(c, X(v), y - 34, X(v), y + 34, P(TEXT, 1, 's', 6)); text(c, lab, X(v), y + (92 if s > 0 else -118), 40, None, 'F700', 'c')
    return X
def plot(c, q, x, y, w, h, xr, yr, curves=(), xticks=(), yticks=(), xlabel='', ylabel='', dots=(), a=None):
    """curves: (cue, function or [(x, y)...], colour, 'label' or None). returns functions that map values to pixels"""
    X = lambda v: x + w * (v - xr[0]) / (xr[1] - xr[0]); Y = lambda v: y + h - h * (v - yr[0]) / (yr[1] - yr[0]); a = q.start(.5) if a is None else a
    with at(c, 0, 0, 1, 0, a):
        for v in yticks: val, lab = v if isinstance(v, tuple) else (v, str(v)); line(c, x, Y(val), x + w, Y(val), P(TEXT, .13, 's', 3)); text(c, lab, x - 18, Y(val) + 12, 34, MUTE, 'F600', 'r')
        for v in xticks: val, lab = v if isinstance(v, tuple) else (v, str(v)); text(c, lab, X(val), y + h + 48, 34, MUTE, 'F600', 'c')
        line(c, x, y + h, x + w, y + h, P(TEXT, .5, 's', 4)); line(c, x, y, x, y + h, P(TEXT, .5, 's', 4)); xlabel and text(c, xlabel, x + w, y + h + 96, 36, SOFT, 'F700', 'r'); ylabel and text(c, ylabel, x, y - 26, 36, SOFT, 'F700', 'l')
    used = []
    for k in curves:
        g = ease2(q.since(k[0]) / 1.4) if k[0] is not None else 1; pts = k[1] if not callable(k[1]) else [(lerp(*xr, i / 80), k[1](lerp(*xr, i / 80))) for i in range(81)]
        if g <= 0: continue
        with clip(c, rpath(x - 6, y - 10, w + 12, h + 16, 4)): c.drawPath(partial(poly([(X(u), Y(v)) for u, v in pts], False), g), P(k[2], 1, 's', 8))
        if len(k) > 3 and k[3]:
            u, v = pts[-1]; ly = clamp(Y(v), y + 34, y + h)
            while any(abs(ly - o) < 46 for o in used): ly += 46
            used.append(ly); text(c, k[3], x + w + 18 if min(X(u), x + w) > x + w - 40 else X(u) - 14, ly + (12 if min(X(u), x + w) > x + w - 40 else -24), 38, k[2], 'F800', 'l' if min(X(u), x + w) > x + w - 40 else 'r', ease(g * 3 - 2))
    for cu, u, v, col in dots: k = q.pop(cu); k > 0 and circ(c, X(u), Y(v), 14 * k, P(col))
    return X, Y
def table(c, q, x, y, widths, head, rows, rh=92, z=40, mark=None):
    """rows: (cue, [cells]). mark: index of the column to colour"""
    w = sum(widths); a = q.start(.4); order = range(len(widths))
    def cells(vals, yy, col, n):
        xx = x + w if RTL else x
        for i in order:
            xx -= widths[i] if RTL else 0; text(c, vals[i], xx + widths[i] - 26 if RTL else xx + 26, yy, z, (KEY if mark == i and col is None else col), n if i else 'F800', w=widths[i] - 40); xx += 0 if RTL else widths[i]
    with rise(c, a): panel(c, x, y, w, rh, CARD2); cells(head, y + rh / 2 + z * .35, KEY, 'F800')
    for i, (cu, vals) in enumerate(rows):
        with rise(c, q(cu)): panel(c, x, y + (i + 1) * (rh + 10), w, rh, None, 1, shadow=False, r=20); cells(vals, y + (i + 1) * (rh + 10) + rh / 2 + z * .35, None, 'F600')
def sums(c, q, x, y, w, rows, h=112, gap=20):
    """worked example, one line per step. rows: (cue, 'what', 'working', 'result')"""
    for i, (cu, what, work, res) in enumerate(rows):
        a = q(cu); last = i == len(rows) - 1; yy = y + i * (h + gap)
        with rise(c, a):
            panel(c, x, yy, w, h, None, 1, GOOD if last else None); number(c, i + 1, x + 62, yy + h / 2, 30); text(c, what, x + 116, yy + h / 2 + 14, 40, SOFT, 'F600', 'l', w=w * .32); text(c, work, x + w * .56, yy + h / 2 + 18, 50, None, 'F700', 'c', q(cu, .4, .3), w=w * .36); text(c, res, x + w - 36, yy + h / 2 + 19, 54, GOOD if last else KEY, 'F800', 'r', q(cu, .4, .9), w=w * .24)
def code(c, q, x, y, w, lines, z=38, focus=()):
    """lines of code. focus: (cue, first line, last line) lights those lines"""
    h = len(lines) * z * 1.5 + 60; a = q.start(.4); lit = [f for f in focus if q.on(f[0])]
    with rise(c, a):
        panel(c, x, y, w, h, DEEP)
        for i, l in enumerate(lines):
            on = not lit or lit[-1][1] <= i + 1 <= lit[-1][2]
            if lit and on: rr(c, x + 14, y + 26 + i * z * 1.5, w - 28, z * 1.5, 8, P(KEY, .16))
            text(c, l.lstrip(), x + 40 + tw(' ', 'M600', z) * (len(l) - len(l.lstrip())), y + 34 + z + i * z * 1.5, z, TEXT if on else MUTE, 'M600', 'l')
    return h
def quiz(c, q, head, items, ask='go', label=None):
    """pause and recall. The script has the question, [[4.5]] of silence, then one cue per answer.
    items: (cue, 'answer', 'short explanation' or None)"""
    text(c, label or WORDS['quiz'], W / 2, 196, 72, KEY, TITLE, 'c', q.start()); text(c, head, W / 2, 282, 54, None, 'F600', 'c', q(ask), w=1640)
    n = len(items); y0 = 336; gap = 20; h = min(132, (Y1 - y0 - gap * (n - 1)) / n); cols = [KEY, GOOD, BAD, COOL, EXTRA, KEY]; first = items[0][0]; x, w = 380, 1000
    for i, (cu, s, sub) in enumerate(items):
        y = y0 + i * (h + gap); a = q(ask, .4, .1 * i); r = q(cu, .4); rr(c, x, y, w, h, 24, P(CARD, a)); LOG is not None and a > .5 and _note('panel', c, (x, y, x + w, y + h), col=CARD)
        if r <= 0: p = P(MUTE, .6 * a, 's', 4); p.setPathEffect(skia.DashPathEffect.Make([18, 14], 0)); rr(c, x, y, w, h, 24, p)
        text(c, i + 1, x + w - 56 if RTL else x + 56, y + h / 2 + 18, 50, MUTE if r <= 0 else cols[i % 6], 'F800', 'c', a); tx = x + w - 116 if RTL else x + 116
        if r > 0:
            with at(c, 0, 0, 1, 0, r): text(c, s, tx, y + h / 2 + (-2 if sub else 18), 50, cols[i % 6], 'F800', w=w - 150); sub and text(c, sub, tx, y + h / 2 + 40, 36, SOFT, 'F600', w=w - 150)
    think = min(q.left(first), 9); total = min(q.at(first) - q.at(ask), 9)
    if 0 < think and q.on(ask) and think < 6: ring(c, 1590, 600, 96, think, min(6, total))
def mnemonic(c, q, word, items, ask=None, head=None, pic=None, pause=False):
    """a word whose letters hold a list. items: (cue, 'H', 'Hemolysis', 'red cells burst' or None). The letters come at [ask], each meaning at its cue.
    pic(c, x, y): a picture beside it, about 480 wide. pause=True: letters first, then a countdown until the first meaning (script: [word] ... [[5]] [m1] ...)"""
    n = len(items); a0 = q.start() if ask is None else q(ask); title(c, head or word, q.start(), col=KEY if not head else None); y0 = 246; gap = 16; h = min(128, (Y1 - y0 - gap * (n - 1)) / n); side = pic or pause; w = 1130 if side else X1 - X0; x = X1 - w if RTL else X0
    y0 += max(0, (Y1 - y0 - n * h - gap * (n - 1)) * .28); cols = [KEY, GOOD, BAD, COOL, EXTRA]; tilew = max(h, max(tw(i[1], 'F800', h * .62) for i in items) + 44); seen = [i for i, it in enumerate(items) if q.on(it[0])]; last = items[-1][0]
    hot = seen[-1] if seen and q.since(last) < 1.6 else int((q.since(last) - 1.6) / .8) % n if seen else -1   # when all are there, the light walks down the word: say it along
    for i, (cu, let, s, sub) in enumerate(items):
        y = y0 + i * (h + gap); a = ease((a0 * (1 + .12 * n) - .12 * i)) if a0 < 1 else 1.; r = q(cu, .4); col = cols[i % 5]; tx = x + w - tilew if RTL else x; bx = x if RTL else x + tilew + 14; bw = w - tilew - 14
        if a <= 0: continue
        with rise(c, a):
            if r > 0: panel(c, bx, y, bw, h, CARD, r, col if hot == i else None, 4, 22)
            else: p = P(MUTE, .5, 's', 4); p.setPathEffect(skia.DashPathEffect.Make([18, 14], 0)); rr(c, bx, y, bw, h, 22, p)
            k = 1 + (.07 if hot == i else 0) * (.6 + .4 * math.sin(q.t * 5))
            with at(c, tx + tilew / 2, y + h / 2, k): rr(c, -tilew / 2, -h / 2, tilew, h, 22, P(col)); text(c, let, 0, h * .22, h * .62, INK, 'F800', 'c', free=True)
            if r > 0:
                two = sub and h >= 104; z = min(50, h * .5); zs = min(38, max(32, h * .34)); m = bw - 56; e = bx + bw - 28 if RTL else bx + 28; yy = y + h / 2 + (-4 if two else z * .35)
                with at(c, 0, 0, 1, 0, r):
                    if sub and not two: z = min(z, z * m * .6 / max(1, tw(s, 'F800', z)))
                    z = fitsize(s, 'F800', z, m); full = tw(s, 'F800', z); at_ = [m_.start() for m_ in re.finditer(r'\w+', s)][:len(let)]
                    lit = set(at_) if ''.join(s[k] for k in at_).lower() == let.lower() else set(range(len(let))) if s.lower().startswith(let.lower()) else set()   # light the letters that make the word
                    if RTL or not lit: text(c, s, e, yy, z, None, 'F800')
                    else:
                        cut = sorted({0, len(s)} | lit | {k + 1 for k in lit})
                        for k0, k1 in zip(cut, cut[1:]): text(c, s[k0:k1], e + tw(s[:k0] + '|', 'F800', z) - tw('|', 'F800', z), yy, z, col if k0 in lit else None, 'F800')
                    if two: text(c, sub, e, y + h / 2 + zs * 1.12, zs, SOFT, 'F600', w=m)
                    elif sub: text(c, sub, e - full - 26 if RTL else e + full + 26, yy, zs, SOFT, 'F600', w=m - full - 26)
    sx = X0 + 270 if RTL else X1 - 270; first = items[0][0]; left = q.left(first)
    if pic: pic(c, sx, y0 + (n * h + gap * (n - 1)) / 2)
    if pause and a0 > 0 and 0 < left < 6: ring(c, sx, y0 + (n * h + gap * (n - 1)) / 2, 104, left, 6)
def mcq(c, q, n, of, stem, options, answer, why, ask='q', reveal='a'):
    """exam question. script: [q] question... [[4]] [a] answer. answer = index of the right option"""
    num = WORDS['question'].format(n=n, of=of); tx = X1 if RTL else X0; text(c, num, tx, 176, 44, KEY, 'F800', a=q.start()); L = wrap(stem, TITLE, 60, 1660); [text(c, l, tx, 258 + i * 74, 60, None, TITLE, a=q(ask, .5)) for i, l in enumerate(L)]
    y0 = 258 + len(L) * 74 - 14; R = q(reveal); k = len(options); gap = min(132, (Y1 - y0) / k); h = gap - 20; ow = 1150; ox = X1 - ow if RTL else X0; letters = 'أبجده' if RTL else 'ABCDE'
    for i, o in enumerate(options):
        z = q(ask, .4, .5 + i * .3); ok = i == answer; f = R if ok else 0; y = y0 + i * gap
        with rise(c, z * (1 if ok or R <= 0 else 1 - .55 * R)):
            panel(c, ox, y, ow, h, mix(CARD, GOOD, f), r=24); tc = INK if f > .5 else TEXT; text(c, letters[i], ox + ow - 56 if RTL else ox + 56, y + h / 2 + 18, 50, INK if f > .5 else KEY, 'F800', 'c'); text(c, o, ox + ow - 112 if RTL else ox + 112, y + h / 2 + 17, 46, tc, 'F700', w=ow - 210)
        if ok and R > 0: ticked(c, ox + 60 if RTL else ox + ow - 60, y + h / 2, 30, R, TEXT)
    left = q.left(reveal); sx = X0 if RTL else 1300
    if 0 < left < 5: ring(c, sx + 260, 560, 104, left, 5)
    if R > 0:
        LL = wrap(why, 'F600', 40, 440); hh = 66 + len(LL) * 52
        with rise(c, R): panel(c, sx, y0, 510, hh, CARD2, 1, GOOD, 4, 26); [text(c, l, sx + 510 - 34 if RTL else sx + 34, y0 + 64 + i * 52, 40) for i, l in enumerate(LL)]
def recap(c, q, head, items):
    """the whole lesson in one breath. items: (cue, 'head', 'sub', pic)"""
    title(c, head, q.start(), al='c'); n = len(items); gap = 24; w = min(400, (X1 - X0 - gap * (n - 1)) / n); x = W / 2 - (w * n + gap * (n - 1)) / 2; cols = [KEY, GOOD, BAD, COOL, EXTRA, KEY]
    for i, (cu, h1, sub, pic) in enumerate(items):
        a = q(cu); xx = x + (n - 1 - i if RTL else i) * (w + gap); hot = 1 - q(items[i + 1][0]) if i + 1 < n else 1
        with rise(c, a):
            panel(c, xx, 250, w, 600, CARD2, 1, cols[i % 6] if hot > .5 and a > 0 else None, 5); pic and pic(c, xx + w / 2, 430)
            y = 640
            for l in wrap(h1, 'F800', 42, w - 40): text(c, l, xx + w / 2, y, 42, cols[i % 6], 'F800', 'c', w=w - 30); y += 50
            for l in wrap(sub or '', 'F600', 36, w - 44): text(c, l, xx + w / 2, y + 8, 36, None, 'F600', 'c', w=w - 30); y += 46
