#!/usr/bin/env python3
"""Look at frames, and render the scenes.

  python3 render.py look [scene ...]           one contact sheet per scene in build/look, a frame after every cue
  python3 render.py frame scene:cue+1.2 out.jpg   one frame, full size
  python3 render.py video [scene ...] --budget 240   render scenes that changed; run again until it says all done
"""
import ast, hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from common import *

def look(film, names):
    sk = film.k.skia; os.makedirs(film.p.b('look'), exist_ok=True)
    for o in film.sc:
        if names and o['id'] not in names: continue
        ts = sorted(o['cues'].values()); D = o['n'] / film.fps; pts = []
        for i, a in enumerate(ts): pts.append(min(a + 1.1, (ts[i + 1] if i + 1 < len(ts) else D) - .06, D - .3) if (ts[i + 1] if i + 1 < len(ts) else D) - a > .5 else a + .4)
        pts = [p for i, p in enumerate(pts) if i == 0 or p - pts[i - 1] > .35] + [D - .35]; pts = sorted(set(round(p, 2) for p in pts))
        while len(pts) > 8: j = min(range(1, len(pts) - 1), key=lambda i: pts[i + 1] - pts[i - 1]); pts.pop(j)
        n = len(pts); cols = 2; rows = (n + 1) // 2; sf = sk.Surface(960 * cols, 540 * rows); c = sf.getCanvas(); c.clear(film.k.hx('#000000'))
        for i, p in enumerate(pts): c.drawImage(film.still(o['f0'] + int(p * film.fps), .497), 960 * (i % 2) + 2, 540 * (i // 2) + 1)
        f = film.p.b('look', o['id'] + '.jpg'); sf.makeImageSnapshot().save(f, sk.kJPEG, 88); print(f, 'at', pts, 'of', round(D, 1), 's', flush=True)

def codes(proj, T):
    """a fingerprint per scene, so only changed scenes are rendered again"""
    src = open(proj.p('scenes.py'), encoding='utf-8').read(); tree = ast.parse(src); own = {}; rest = []
    for nd in tree.body:
        s = ast.get_source_segment(src, nd) or ''
        if isinstance(nd, ast.FunctionDef) and any(getattr(d, 'id', '') == 'scene' for d in nd.decorator_list): own[nd.name] = s
        else: rest.append(s)
    here = os.path.dirname(os.path.abspath(__file__)); base = ''.join(rest) + ''.join(open(os.path.join(here, f), encoding='utf-8').read() for f in ('kit.py', 'kit_medical.py', 'frames.py')) + (open(proj.p('art.json'), encoding='utf-8').read() if os.path.exists(proj.p('art.json')) else ''); cfg = json.dumps({k: v for k, v in proj.cfg.items() if k in ('theme', 'colors', 'lang', 'width', 'height', 'captions', 'labels', 'title', 'end_line', 'crf')}, sort_keys=True); marks = json.dumps([T['chapters'], [o['f0'] for o in T['scenes']]])
    return lambda o: hashlib.md5((base + own.get(o['id'], '') + cfg + marks + json.dumps(o, sort_keys=True)).encode()).hexdigest()[:12]

def segment(film, sid, out):
    o = next(x for x in film.sc if x['id'] == sid); sk = film.k.skia; w, h = film.W, film.H
    p = subprocess.Popen([FFMPEG, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra' if sk.Surface(4, 4).imageInfo().colorType() == sk.kBGRA_8888_ColorType else 'rgba', '-s', f'{w}x{h}', '-r', str(film.fps), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(film.cfg['crf']), '-rc-lookahead', '20', '-tune', 'animation', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-g', str(film.fps * 10), '-threads', '1', out + '.tmp.mp4'], stdin=subprocess.PIPE)
    sf = sk.Surface(w, h); c = sf.getCanvas()
    for f in range(o['f0'], o['f0'] + o['n']): film.draw(c, f); p.stdin.write(sf.makeImageSnapshot().tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(out + '.tmp.mp4', out)
    else: sys.exit(1)

def main():
    a = sys.argv[1:]; mode = a.pop(0) if a else 'help'; budget = 240.
    if '--budget' in a: i = a.index('--budget'); budget = float(a[i + 1]); del a[i:i + 2]
    folder = next((x for x in a if os.path.isdir(x) and os.path.exists(os.path.join(x, 'project.json'))), '.'); a = [x for x in a if x != folder]; proj = Project(folder)
    from frames import Film
    if mode == 'look': look(Film(proj), a)
    elif mode == 'frame': film = Film(proj); out = os.path.abspath(a[1]) if len(a) > 1 else proj.b('frame.jpg'); film.still(film.when(a[0]), 1).save(out, film.k.skia.kJPEG, 92); print(out)
    elif mode == 'segment': segment(Film(proj), a[0], a[1])
    elif mode == 'video':
        film = Film(proj); fp = codes(proj, proj.timing()); os.makedirs(proj.b('seg'), exist_ok=True); L = [(o['id'], proj.b('seg', f'{o["id"]}-{fp(o)}.mp4'), o['n']) for o in film.sc]
        json.dump([os.path.basename(x[1]) for x in L], open(proj.b('segments.json'), 'w')); todo = sorted([x for x in L if not os.path.exists(x[1]) and (not a or x[0] in a)], key=lambda x: -x[2]); t0 = time.time(); bad = []; n = max(1, os.cpu_count() or 1); done = []
        def go(x):
            if time.time() - t0 > budget: return
            t1 = time.time(); r = subprocess.run([sys.executable, os.path.abspath(__file__), 'segment', proj.dir, x[0], x[1]], capture_output=True, text=True)
            if r.returncode or not os.path.exists(x[1]): bad.append((x[0], r.stderr.strip().splitlines()[-3:]))
            else: done.append((x[2], time.time() - t1)); print(f'{x[0]} ({x[2] / film.fps:.0f} s of video in {time.time() - t1:.0f} s)', flush=True)
        with ThreadPoolExecutor(n) as ex: list(ex.map(go, todo))
        left = [x for x in L if not os.path.exists(x[1])]
        for s, e in bad: print('FAILED', s, *e, sep='\n  ')
        if bad: sys.exit(1)
        if left and not a:
            rate = sum(d[0] for d in done) / max(1e-6, sum(d[1] for d in done)) * n if done else 0; print(f'{len(L) - len(left)} of {len(L)} scenes rendered. Run the same command again' + (f' (about {sum(x[2] for x in left) / rate / 60:.0f} more minutes).' if rate else '.')); sys.exit(3)
        if not left:
            keep = {x[1] for x in L}; [os.remove(proj.b('seg', f)) for f in os.listdir(proj.b('seg')) if proj.b('seg', f) not in keep]; print('All scenes rendered. Next: finish.py')
    else: print(__doc__)
if __name__ == '__main__': main()
