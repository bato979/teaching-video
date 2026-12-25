"""Draws one frame: background, chapter bar, the scene, captions."""
import re, importlib.util, json, math, os, sys
from common import *

class Film:
    def __init__(s, proj):
        s.p = proj; s.cfg = proj.cfg; os.chdir(proj.dir); os.environ['TV_THEME'] = s.cfg['theme']
        import kit; s.k = kit; kit.use_theme(s.cfg['theme'], s.cfg.get('colors')); kit.setup(s.cfg, proj.dir)
        spec = importlib.util.spec_from_file_location('scenes', proj.p('scenes.py')); m = importlib.util.module_from_spec(spec); sys.modules['scenes'] = m; spec.loader.exec_module(m)
        T = proj.timing(); s.fps = T['fps']; s.ch = T['chapters']; s.sc = T['scenes']; tot = sum(o['n'] for o in s.sc)
        miss = [o['id'] for o in s.sc if o['id'] not in kit.SCENES]
        if miss: sys.exit('scenes.py has no @scene function for: ' + ', '.join(miss))
        if 'end' not in {o['id'] for o in s.sc}:
            s.sc.append(dict(id='end', ch=len(s.ch) - 1, f0=tot, n=int(5 * s.fps), cues={}, words=[])); tot += int(5 * s.fps); kit.SCENES.setdefault('end', s.end)
        s.total = tot; s.edges = [min(o['f0'] for o in s.sc if o['ch'] == k) for k in range(len(s.ch))] + [tot]
        for o in s.sc: o['cap'] = s.chunks(o['words'])
        s.W, s.H = s.cfg['width'], s.cfg['height']; s.copy = kit.skia.Paint(BlendMode=kit.skia.BlendMode.kSrc); s.bg = s.background()
    def end(s, c, t, q):
        k = s.k; line = s.cfg.get('end_line') or ('غطِّ الملخص، وقل الدرس بكلماتك' if s.cfg['lang'] == 'ar' else 'Now cover the summary, and say it back')
        k.glow(c, 960, 470, 620, k.KEY, .10 + .03 * math.sin(t * 1.5)); L = k.wrap(s.cfg['title'], k.TITLE, 104, 1500); y = 500 - (len(L) - 1) * 60
        for i, l in enumerate(L): k.text(c, l, 960, y + i * 122, 104, k.TEXT, k.TITLE, 'c', q.start(.6))
        k.text(c, line, 960, y + len(L) * 122 + 10, 50, k.KEY, 'F600', 'c', q.start(.6, .5)); a = q.start(1.2, .7); k.line(c, 960 - 260 * a, y + len(L) * 122 + 62, 960 + 260 * a, y + len(L) * 122 + 62, k.P(k.KEY, .5, 's', 4))
    def background(s):
        k = s.k; sk = k.skia; sf = sk.Surface(s.W, s.H); c = sf.getCanvas(); c.scale(s.W / 1920, s.H / 1080); c.drawRect(sk.Rect.MakeWH(1920, 1080), sk.Paint(Shader=sk.GradientShader.MakeRadial((820, 420), 1300, [k.hx(k.BG1), k.hx(k.BG2), k.hx(k.BG3)])))
        for x, y, r in ((1750, 60, 520), (120, 1060, 460), (1200, 1180, 380)): k.circ(c, x, y, r, k.P(k.TEXT, .018))
        import numpy as np   # a trace of fixed noise hides the rings a smooth gradient gets in video
        px = sf.toarray(colorType=sk.kRGBA_8888_ColorType).astype('int16'); px[:, :, :3] += np.random.default_rng(1).integers(-2, 3, (s.H, s.W, 1), 'int16'); c.resetMatrix(); c.drawImage(sk.Image.fromarray(np.clip(px, 0, 255).astype('uint8').copy(), colorType=sk.kRGBA_8888_ColorType), 0, 0); return sf.makeImageSnapshot()
    def chunks(s, ws):
        """captions of about one line, broken at natural places"""
        out, S = [], {}; tw = s.k.tw
        for w in ws: S.setdefault(w[3], []).append(w)
        for L in S.values():
            tot = tw(' '.join(x[0] for x in L)); n = max(1, math.ceil(tot / 1180)); cur = []; done = 0
            for i, w in enumerate(L):
                cur.append(w); cw = tw(' '.join(x[0] for x in L[:i + 1])); left = len(L) - i - 1
                if done < n - 1 and left > 1 and (cw >= tot * (done + 1) / n - 20 or (w[0][-1] in ',:،؛;' and cw >= tot * (done + 1) / n - 230)) and w[0].lower() not in ('a', 'an', 'the', 'is', 'of', 'and', 'to', 'or', 'in', 'as'): out.append(cur); cur = []; done += 1
            if cur: out.append(cur)
        return out
    def scene_at(s, f): return [o for o in s.sc if o['f0'] <= f][-1]
    def draw(s, c, f, furniture=True):
        k = s.k; c.drawImage(s.bg, 0, 0, k.skia.SamplingOptions(), s.copy); n0 = c.save(); c.scale(s.W / 1920, s.H / 1080); o = s.scene_at(f); t = (f - o['f0']) / s.fps; D = o['n'] / s.fps
        al = min(1, (t + .04) / .28, max(0, D - t) / .2) if o['id'] != 'end' else min(1, t / .3); n = c.save()
        if al < 1: c.saveLayerAlpha(None, int(255 * max(0, al)))
        k.SCENES[o['id']](c, t, k.Cues(t, o['cues'], D)); c.restoreToCount(n)
        if furniture:
            m = len(s.ch); gap = 8; w = 1700 - gap * (m - 1); x = 1810 if k.RTL else 110; P, rr = k.P, k.rr
            for i in range(m):
                ww = w * (s.edges[i + 1] - s.edges[i]) / s.total; x0 = x - ww if k.RTL else x; rr(c, x0, 44, ww, 8, 4, P(k.TEXT, .16)); g = k.clamp((f - s.edges[i]) / max(1, s.edges[i + 1] - s.edges[i])); b = max(8, ww * g)
                if g > 0: rr(c, x0 + ww - b if k.RTL else x0, 44, b, 8, 4, P(k.KEY, 1 if i == o['ch'] else .55))
                x += -(ww + gap) if k.RTL else ww + gap
            if o['id'] != 'end': k.text(c, s.ch[o['ch']], 1810 if k.RTL else 110, 98, 32, k.MUTE, 'F700')
            if s.cfg['captions']: s.caption(c, o, t)
        c.restoreToCount(n0)
    def caption(s, c, o, t):
        k = s.k; sp = k.tw('a a') - 2 * k.tw('a'); dark = sum(k.rgb(k.BG2)) < 380
        for ch in o['cap']:
            if ch[0][1] - .05 <= t <= ch[-1][2] + .25:
                W = [k.tw(w[0]) for w in ch]; full = sum(W) + sp * (len(W) - 1); log, k.LOG = k.LOG, None; k.rr(c, 960 - full / 2 - 34, 962, full + 68, 78, 22, k.P('#0C0408' if dark else '#2A1B14', .72 if dark else .86)); x = 960 + full / 2 if k.RTL else 960 - full / 2
                for w, ww in zip(ch, W): on = w[1] <= t < w[2]; e = re.fullmatch(r'([^\u0590-\u08FF]+?)([.,:;!]+)', w[0]) if k.RTL else None; k.text(c, e[2] + e[1] if e else w[0], x, 1016, 44, ('#FFC95C' if not dark else k.KEY) if on else '#FFF9F2', 'F600', 'r' if k.RTL else 'l'); x += -(ww + sp) if k.RTL else ww + sp
                k.LOG = log; break
    def when(s, spec):
        """'scene', 'scene:12.5' or 'scene:cue+1.2' -> frame number"""
        a, _, u = spec.partition(':'); o = next((x for x in s.sc if x['id'] == a), None) or sys.exit(f'No scene called {a}')
        if not u: t = o['n'] / s.fps - .35
        elif u[0].isdigit(): t = float(u)
        else: n, _, d = u.partition('+'); t = o['cues'][n] + float(d or 1)
        return o['f0'] + min(o['n'] - 1, max(0, int(t * s.fps)))
    def still(s, f, scale=.5):
        sk = s.k.skia; w0, h0, bg = s.W, s.H, s.bg; s.W, s.H = int(1920 * scale), int(1080 * scale); s.bg = s.background(); sf = sk.Surface(s.W, s.H); s.draw(sf.getCanvas(), f); s.W, s.H, s.bg = w0, h0, bg; return sf.makeImageSnapshot()
