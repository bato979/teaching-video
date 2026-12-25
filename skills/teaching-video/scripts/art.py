#!/usr/bin/env python3
"""Free pictures for the scenes, thousands of them, from open icon sets.

  python3 art.py find "airplane" [--set fluent-emoji-flat]     names that match, with a preview sheet in build/art.jpg
  python3 art.py get fluent-emoji-flat:airplane healthicons:heart-organ     save them in this project (art.json)
Then in scenes.py:  icon(c, 'fluent-emoji-flat:airplane', x, y, 200)
"""
import json, os, re, sys
from common import *
SETS = {'fluent-emoji-flat': ('1.2.6', 'MIT', 'colour objects, animals, food, places, people'), 'noto': ('1.2.10', 'Apache-2.0', 'colour emoji, another style'),
        'healthicons': ('1.2.19', 'MIT', 'medicine, one colour'), 'tabler': ('1.2.54', 'MIT', 'lines: technology, business, everything'), 'ph': ('1.2.2', 'MIT', 'Phosphor: clean lines and solids'), 'fluent-color': ('1.2.21', 'MIT', 'soft colour interface symbols')}
def load(name):
    d = os.path.join(HOME, 'art'); os.makedirs(d, exist_ok=True); f = os.path.join(d, name + '.json')
    if not os.path.exists(f):
        from setup import npm
        b = npm('@iconify-json/' + name, SETS[name][0]).extractfile('package/icons.json').read(); open(f, 'wb').write(b)
    return json.load(open(f, encoding='utf-8'))
def svg(D, n):
    A = D.get('aliases', {}); i = D['icons'].get(n) or D['icons'].get(A.get(n, {}).get('parent', ''))
    if not i: return None
    w = i.get('width', D.get('width', 16)); h = i.get('height', D.get('height', 16)); return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="{i.get("left", 0)} {i.get("top", 0)} {w} {h}" width="100" height="100">{i["body"]}</svg>'
def main():
    a = sys.argv[1:]
    if len(a) < 2: return print(__doc__, '\nSets:\n' + '\n'.join(f'  {k:20} {v[2]} ({v[1]})' for k, v in SETS.items()))
    if a[0] == 'find':
        only = a[a.index('--set') + 1] if '--set' in a else None; words = re.split(r'\s+', a[1].lower()); hits = []
        for s in ([only] if only else SETS):
            D = load(s); L = [n for n in D['icons'] if all(re.search(r'(^|-)' + re.escape(w), n) for w in words)]; hits += [(s, n, D) for n in sorted(L, key=lambda n: (not all(w in n.split('-') for w in words), len(n)))[:16]]
        if not hits: return print('Nothing called that. Try a simpler or neighbouring word.')
        import kit; sk = kit.skia; hits = hits[:48]; cols = 8; S = sk.Surface(cols * 200, (len(hits) + 7) // 8 * 200); c = S.getCanvas(); c.clear(kit.hx(kit.CARD))
        for i, (s, n, D) in enumerate(hits):
            kit.ART[f'{s}:{n}'] = svg(D, n); x, y = i % cols * 200 + 100, i // cols * 200 + 84; kit.icon(c, f'{s}:{n}', x, y, 120); kit.text(c, n, x, y + 88, 20, al='c', w=190); kit.text(c, i + 1, x - 86, y - 60, 22, kit.KEY, al='l')
        os.makedirs('build', exist_ok=True); S.makeImageSnapshot().save('build/art.jpg', sk.kJPEG); [print(i + 1, f'{s}:{n}') for i, (s, n, _) in enumerate(hits)]; print('Preview: build/art.jpg')
    elif a[0] == 'get':
        A = json.load(open('art.json', encoding='utf-8')) if os.path.exists('art.json') else {}
        for full in a[1:]:
            s, _, n = full.partition(':'); v = svg(load(s), n) if s in SETS else None
            print(('saved ' if v else 'NOT FOUND ') + full + (f' ({SETS[s][1]})' if v else ''))
            if v: A[full] = v
        json.dump(A, open('art.json', 'w', encoding='utf-8'))
if __name__ == '__main__': main()
