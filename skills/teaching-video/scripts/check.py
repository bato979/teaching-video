#!/usr/bin/env python3
"""Find drawing mistakes before rendering: python3 check.py [folder] [scene ...]

Looks at every half second of every scene for: words outside the safe area or under the captions, words on top of
each other, words running out of their card or hidden behind something, tiny or low-contrast words, a nearly empty
screen, and a picture that stands still too long. It cannot judge beauty or meaning, so also look at the contact sheets.
"""
import os, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from common import *

def lum(h):
    v = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]; v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]; return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
def contrast(a, b): x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)

def scan(args):
    try: return _scan(args)
    except SystemExit as e: return args[1], [('ERROR', str(e), 0)]
    except Exception as e:
        import traceback; tb = [x for x in traceback.extract_tb(e.__traceback__) if x.filename.endswith('scenes.py')]; return args[1], [('ERROR', f'{type(e).__name__}: {e}' + (f' (scenes.py line {tb[-1].lineno})' if tb else ''), 0)]
def _scan(args):
    folder, sid = args; import numpy as np; from frames import Film
    film = Film(Project(folder)); k = film.k; sk = k.skia; film.W, film.H = 384, 216; film.bg = film.background(); o = next(x for x in film.sc if x['id'] == sid); sf = sk.Surface(384, 216); c = sf.getCanvas(); issues = {}; dim = set(); S = 5.  # 1920 / 384
    base = None; prev = None; still = 0; empty = 0; worst = (0, 0); worst_e = (0, 0); step = max(1, film.fps // 2)
    c.drawImage(film.bg, 0, 0); base = sf.toarray(colorType=sk.kRGBA_8888_ColorType)[:, :, :3].astype(int)
    def add(kind, what, t): issues.setdefault((kind, what), t)
    for f in range(o['f0'] + step, o['f0'] + o['n'] - step // 2, step):
        t = (f - o['f0']) / film.fps; k.LOG = []; film.draw(c, f, False); L, k.LOG = k.LOG, None; px = sf.toarray(colorType=sk.kRGBA_8888_ColorType)[:, :, :3].astype(int)
        T = []; panels = []; marks = []
        for i, e in enumerate(L):
            b = [v * S for v in e['box']]; {'panel': panels, 'text': T, 'mark': marks}[e['kind']].append((i, b, e))
        for i, b, e in T:
            s = e['s'][:46]
            if b[0] < 40 or b[2] > 1880 or b[1] < 20: add('outside the screen edge', s, t)
            elif b[3] > 950: add('under the captions', s, t)
            if e['z'] * e['sc'] * S < 27: add('too small to read on a phone', f'{s} ({e["z"] * e["sc"] * S:.0f} px)', t)
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; home = [p for p in panels if p[1][0] <= cx <= p[1][2] and p[1][1] <= cy <= p[1][3] and p[0] < i]
            if home:
                p = home[-1]; q = p[1]
                if b[0] < q[0] + 4 or b[2] > q[2] - 4 or b[1] < q[1] - 4 or b[3] > q[3] + 6: add('runs out of its card', s, t)
                if contrast(e['col'], p[2]['col']) < 3 and not e['free']: (add('low contrast', f'{s} ({contrast(e["col"], p[2]["col"]):.1f})', t) if s in dim else dim.add(s))
            for j, q, r in marks:
                if not e['free'] and min(b[2], q[2]) - max(b[0], q[0]) > 8 and min(b[3], q[3]) - max(b[1], q[1]) > 8: add('a tick or cross sits on the words', s, t)
            for j, q, r in panels:
                if j > i:
                    ox = min(b[2], q[2]) - max(b[0], q[0]); oy = min(b[3], q[3]) - max(b[1], q[1])
                    if ox > 12 and oy > 10: add('hidden behind a card', s, t)
        for x in range(len(T)):
            for y in range(x + 1, len(T)):
                a, b = T[x][1], T[y][1]
                if T[x][2]['free'] or T[y][2]['free']: continue
                ox = min(a[2], b[2]) - max(a[0], b[0]); oy = min(a[3], b[3]) - max(a[1], b[1])
                if ox > 6 and oy > 6 and ox * oy > .1 * min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])): add('words on top of each other', f'{T[x][2]["s"][:34]}  |  {T[y][2]["s"][:34]}', t)
        full = (np.abs(px - base).max(2) > 14).mean(); empty = empty + .5 if full < .035 else 0; worst_e = max(worst_e, (empty, t))
        if prev is not None: still = still + .5 if (np.abs(px - prev).max(2) > 8).sum() < 6 else 0; worst = max(worst, (still, t))
        prev = px
    if worst[0] >= 7: add('picture stands still', f'{worst[0]:.0f} s. Add movement or another cue', worst[1])
    if worst_e[0] >= 3: add('screen almost empty', f'{worst_e[0]:.0f} s. Bring the first picture in earlier', worst_e[1])
    return sid, [(a, b, t) for (a, b), t in issues.items()]

def main():
    proj = project_arg(); names = [a for a in sys.argv[1:] if not os.path.isdir(a)]; ids = [o['id'] for o in proj.timing()['scenes'] if not names or o['id'] in names]; n = 0
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        for sid, L in ex.map(scan, [(proj.dir, i) for i in ids]):
            for kind, what, t in L: n += 1; print(f'{sid:12} {t:5.1f}s  {kind}: {what}')
    print(f'{n} thing(s) to look at in {len(ids)} scenes' if n else f'No drawing mistakes found in {len(ids)} scenes'); sys.exit(1 if n else 0)
if __name__ == '__main__': main()
