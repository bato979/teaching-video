#!/usr/bin/env python3
"""Prove that nothing was missed: python3 coverage.py [folder]

Compares points.json (every point of the sources) with the narration, the drawings and summary.html. See references/summary-guide.md.
"""
import html, json, os, re, sys, unicodedata
from common import *
from narrate import read_script

def plain(s):
    s = unicodedata.normalize('NFKC', html.unescape(s)).lower(); s = re.sub(r'[\u064b-\u0652\u0640]', '', s); s = re.sub('[أإآ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه'); s = s.replace('−', '-').replace('–', '-').replace('’', "'"); return re.sub(r'\s+', ' ', re.sub(r"(?<!\d),|,(?!\d)|[^\w%.,+\-/×÷=' ]", ' ', s))
def holds(must, hay):
    """'a|b' means either. Words match from their start, so 'antibod' finds antibody and antibodies"""
    return any(re.search(r'(?<![\w.])' + re.escape(plain(m).strip(' .')) + (r'(?![\d]|\.\d)' if m.strip()[-1:].isdigit() else ''), hay) for m in must.split('|') if m.strip())
def nums(s): return set(x.rstrip('.') for x in re.findall(r'(?<![\w.])\d+(?:[.,]\d+)*', s.replace('٫', '.')))
def pages(w):
    out = set()
    for a, b in re.findall(r'(?:p\.?|pp\.?|page|pages|slide|slides|,|and)\s*(\d+)(?:\s*(?:-|to)\s*(\d+))?', w.lower()): out |= set(range(int(a), int(b or a) + 1))
    return out

def main():
    proj = project_arg(); L = json.load(open(proj.p('points.json'), encoding='utf-8')); P = L['points']; bad = []; warn = []
    try: ch, sc = read_script(proj)
    except (SystemExit, FileNotFoundError) as e: ch, sc = [], []; warn.append(f'no usable script.md yet ({e})')
    src = open(proj.p('scenes.py'), encoding='utf-8').read() if os.path.exists(proj.p('scenes.py')) else ''; draw = {}
    for m in re.finditer(r'^@scene\s*\ndef (\w+)\(.*?(?=^@scene|\Z)', src, re.M | re.S): draw[m[1]] = ' '.join(a or b for a, b in re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", m[0]))
    say = {i: plain(re.sub(r'\{([^|}]*)\|([^}]*)\}', r'\1 \2', re.sub(r'\[\[?[^\]]*\]\]?', ' ', t))) + ' ' + plain(draw.get(i, '')) for i, _, t in sc}
    sf = proj.p('summary.html'); summ = plain(re.sub(r'<[^>]+>', ' ', re.sub(r'<(style|script)[\s\S]*?</\1>|<!--[\s\S]*?-->', ' ', open(sf, encoding='utf-8').read()))) if os.path.exists(sf) else None
    if summ is None: warn.append('no summary.html yet, so the summary was not checked')
    n = dict(core=0, detail=0, aside=0); v = s_ = 0; ids = set()
    for p in P:
        i = p['id']; w = p.get('weight', 'detail'); n[w] = n.get(w, 0) + 1; must = p.get('must') or []; vid = p.get('video') or ''; insum = p.get('summary', True); vid = [vid] if isinstance(vid, str) and vid else vid or []
        if i in ids: bad.append(f'{i}: this id is used twice')
        ids.add(i)
        if not must: bad.append(f'{i}: no "must" words, so it cannot be checked ({p["point"][:60]})')
        if p.get('left_out'): 
            if w == 'core': bad.append(f'{i}: a core point may not be left out')
            continue
        if w == 'core' and not vid: bad.append(f'{i}: core point, not in the video ({p["point"][:60]})')
        if not vid and not insum: bad.append(f'{i}: in neither the video nor the summary, and no reason given')
        for sid in vid:
            if sid not in say: bad.append(f'{i}: scene "{sid}" does not exist'); continue
            m = [x for x in must if not holds(x, say[sid])]
            if m: bad.append(f'{i}: scene {sid} never says or shows {", ".join(m)}')
        v += bool(vid)
        if insum:
            s_ += 1; m = [x for x in must if summ is not None and not holds(x, summ)]
            if m: bad.append(f'{i}: the summary is missing {", ".join(m)} ({p["point"][:60]})')
        elif w == 'core': bad.append(f'{i}: core point, not in the summary')
    known = {x['id'] for x in L.get('sources', [])}; [bad.append(f'{p["id"]}: unknown source {p.get("source")}') for p in P if p.get('source') not in known]
    for x in L.get('sources', []):
        if x.get('pages'):
            seen = set().union(*[pages(p.get('where', '')) for p in P if p.get('source') == x['id']] or [set()]); skip = {int(k) for k in (x.get('empty_pages') or {})}; miss = [k for k in range(1, x['pages'] + 1) if k not in seen and k not in skip]
            if miss: bad.append(f'{x["name"]}: no point taken from page(s) {", ".join(map(str, miss))}. Read them again, or list them in empty_pages with the reason')
    pool = nums(' '.join([p['point'] + ' ' + ' '.join(p.get('must') or []) for p in P] + [json.dumps(c, ensure_ascii=False) for c in L.get('conflicts', [])] + [str(k) for k in L.get('own_numbers', [])]))
    for i, _, t in sc:
        x = nums(re.sub(r'\[\[?[^\]]*\]\]?', ' ', re.sub(r'\{([^|}]*)\|[^}]*\}', r'\1', t))) - pool
        if x: warn.append(f'scene {i} says number(s) no point has: {", ".join(sorted(x))}. Check them, or add them to own_numbers if they belong to a made-up example')
    if summ is not None:
        x = {k for k in nums(summ) - pool if len(k) > 1 or '.' in k}
        if x: warn.append('the summary has number(s) no point has: ' + ', '.join(sorted(x, key=lambda k: float(k.replace(',', '') if k.count('.') < 2 else 0))))
        for c in L.get('conflicts', []):
            m = [k for k in (c.get('must') or []) if not holds(k, summ)]
            if m or not c.get('must'): bad.append(f'conflict "{c.get("about", "?")}": the summary does not show it' + (f' (missing {", ".join(m)})' if m else ' (add must words)'))
    M = L.get('mnemonics') or []; raw = {i: t for i, _, t in sc}; flat = lambda x: re.sub(r'[^\w]', '', plain(x))
    for m in M:
        name = m.get('word') or '?'; let = m.get('letters') or []; j = flat(''.join(a for a, _ in let)); ini = ''.join(flat(k)[:1] for k in name.split())
        if len(let) < 2: bad.append(f'mnemonic {name}: list its letters with what each stands for'); continue
        if j != flat(name) and j != ini: bad.append(f'mnemonic {name}: the letters spell "{j}", not the word (or the first letters of the sentence)')
        for a, b in let:
            initials = ''.join(flat(k)[:1] for k in b.split())
            if not flat(b).startswith(flat(a)) and not initials.startswith(flat(a)): bad.append(f'mnemonic {name}: "{b}" does not start with {a}')
            if m.get('scene') in say and not holds(b, say[m['scene']]): bad.append(f'mnemonic {name}: scene {m["scene"]} never says or shows "{b}"')
            if summ is not None and not holds(b, summ): bad.append(f'mnemonic {name}: the summary is missing "{b}"')
        if m.get('scene') not in say: bad.append(f'mnemonic {name}: scene "{m.get("scene")}" does not exist')
        if not m.get('from'): bad.append(f'mnemonic {name}: say where it comes from in "from" (a page, a source, or "made for this lesson")')
        g = m.get('again')
        if not g: warn.append(f'mnemonic {name} is never asked for again. Bring it back later with only the letters and a pause ("again": "scene")')
        elif g not in raw: bad.append(f'mnemonic {name}: scene "{g}" in "again" does not exist')
        elif not any(float(z) >= 3 for z in re.findall(r'\[\[([\d.]+)\]\]', raw[g])): bad.append(f'mnemonic {name}: scene {g} should ask for it with a pause of 3 seconds or more')
    if not M and not L.get('no_mnemonics'): bad.append('no mnemonics. Add 1 to 4 for the lists people must recall, or give the reason in "no_mnemonics"')
    if len(M) > 4: warn.append(f'{len(M)} mnemonics are too many to keep apart. Keep the best 4')
    q = sum(1 for _, _, t in sc for z in re.findall(r'\[\[([\d.]+)\]\]', t) if float(z) >= 3)
    if sc and q < 2: warn.append(f'only {q} thinking pause(s) in the video. Recall is what makes it stick: aim for one every 4 minutes or so, plus questions at the end')
    out = sum(1 for p in P if p.get('left_out')); print(f'{len(P)} points: {n["core"]} core, {n["detail"]} detail, {n["aside"]} aside. In the video {v}, in the summary {s_}, left out on purpose {out}. Conflicts {len(L.get("conflicts", []))}. Thinking pauses {q}. Mnemonics {len(M)}.')
    [print('  FIX  ', b) for b in bad]; [print('  look ', w) for w in warn]; [print(f'  left out: {p["id"]} {p["point"][:70]} ({p["left_out"]})') for p in P if p.get('left_out')]
    print('Every point is accounted for.' if not bad else f'{len(bad)} to fix.'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
