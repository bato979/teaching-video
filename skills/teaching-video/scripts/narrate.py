#!/usr/bin/env python3
"""Turn script.md into the voice track and the timing of every word.

  python3 narrate.py [folder]             make the voice (cached per sentence, so a rerun only redoes what changed)
  python3 narrate.py [folder] --plan      estimate the length without making the voice
  python3 narrate.py [folder] --sounds    list how the voice will say the hard words, to check before rendering
  --budget 240                            stop starting new work after this many seconds; run again to go on
"""
import json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from common import *

def read_script(proj):
    """-> chapters [title], scenes [(id, chapter index, text)]"""
    ch, sc, cur = [], [], None
    for ln in open(proj.p('script.md'), encoding='utf-8'):
        if ln.startswith('//') or ln.startswith('<!--'): continue
        if ln.startswith('## '):
            cur = [ln[3:].strip(), len(ch) - 1, []]; sc.append(cur)
            if not re.fullmatch(r'[a-z]\w*', cur[0]): sys.exit(f'Scene name "{cur[0]}" must be one word of small letters, digits or _')
        elif ln.startswith('# '): ch.append(ln[2:].strip()); cur = None
        elif ln.strip():
            if cur is None: sys.exit('Text before the first scene: ' + ln[:60])
            cur[2].append(ln.strip())
    if not ch or not sc: sys.exit('script.md needs "# Chapter" lines and "## scene_name" lines.')
    ids = [s[0] for s in sc]; dup = {i for i in ids if ids.count(i) > 1}
    if dup: sys.exit('Two scenes share a name: ' + ', '.join(dup))
    return ch, [(a, max(b, 0), ' '.join(t)) for a, b, t in sc]
def job(a):
    import voice
    folder, sid, text, thr = a; os.environ['TV_THREADS'] = str(thr); global _n
    try: _n
    except NameError: _n = voice.Narrator(Project(folder))
    return (sid,) + _n.scene(text)
def estimate(text, lang):
    p = sum(float(x) for x in re.findall(r'\[\[([\d.]+)\]\]', text)); t = re.sub(r'\[\[?[^\]]*\]\]?', ' ', re.sub(r'\{([^|}]*)\|[^}]*\}', r'\1', text)); w = len(t.split()); s = len(re.findall(r'[.?!؟]', t))
    return w, w / (222 if lang == 'en' else 165) * 60 + .4 * s + p + .7
def advise(scenes, cfg):
    for sid, _, t in scenes:
        t = re.sub(r'\{([^|}]*)\|[^}]*\}', r'\1', re.sub(r'\[\[?[^\]]*\]\]?', ' ', t))
        for s in re.split(r'(?<=[.?!؟])\s+', t):
            if len(s.split()) > 24: print(f'  long sentence in {sid} ({len(s.split())} words): {s[:90]}...')

def main():
    proj = project_arg(); cfg = proj.cfg; ch, sc = read_script(proj); os.chdir(proj.dir); arg = sys.argv
    est = [estimate(t, cfg['lang']) for _, _, t in sc]; tot = sum(e[1] for e in est) / 60
    if '--plan' in arg:
        print(f'{len(ch)} chapters, {len(sc)} scenes, {sum(e[0] for e in est)} words, about {tot:.1f} minutes (target {cfg["target_minutes"]}, limit {cfg["max_minutes"]})')
        for k, c in enumerate(ch): print(f'  {sum(e[1] for e, s in zip(est, sc) if s[1] == k) / 60:4.1f} min  {c}')
        for e, s in zip(est, sc):
            if e[1] > 55: print(f'  scene {s[0]} runs about {e[1]:.0f} s: split it, a picture should not have to last that long')
        return advise(sc, cfg)
    import voice
    eng = voice.choose(cfg)
    if eng == 'supertonic' and not str(cfg['voice']).isdigit(): cfg['voice'] = '1'
    if '--sounds' in arg:
        n = voice.Narrator(proj); seen = {}
        if eng != 'kokoro': sys.exit('This voice works from spelling, so there are no sound symbols to list. Write hard words the way they sound.')
        for _, _, t in sc:
            for z in n.parse(t):
                if isinstance(z, list):
                    for j, (sh, sp, _) in enumerate(z):
                        w = n.spoken(sp).strip('.,!?;:"')
                        if (len(w) >= 9 or sh != sp or w not in sp or re.search(r"[A-Z].*[A-Z]|\d|/", w) or (j and re.match(r'[A-Z]\w', w))) and w not in seen: seen[w] = n.phonemes([w])[0]
        [print(f'{w:28} {p}') for w, p in sorted(seen.items(), key=lambda x: x[0].lower())]; return
    print('Voice:', eng, cfg['voice']); 
    if eng == 'espeak': print('WARNING: this is the robotic fallback voice. Tell the user, and offer to redo the voice when the natural one can be downloaded.')
    cores = os.cpu_count() or 1; nw = max(1, min(4, cores, len(sc))) if eng != 'silent' else 1; budget = float(arg[arg.index('--budget') + 1]) if '--budget' in arg else 1e9; t0 = time.time(); R = {}; todo = [s for s in sc]
    if eng == 'kokoro' and not os.path.exists(os.path.join(VOICE, 'kokoro', 'timed32.onnx')): voice.widen(os.path.join(VOICE, 'kokoro', 'model.onnx'), os.path.join(VOICE, 'kokoro', 'timed32.onnx'))
    with ProcessPoolExecutor(nw) as ex:
        run = {}
        while todo or run:
            while todo and len(run) < nw and time.time() - t0 < budget: s = todo.pop(0); run[ex.submit(job, (proj.dir, s[0], s[2], max(1, cores // nw)))] = s[0]
            if not run: break
            f = next(as_completed(run)); r = f.result(); R[r[0]] = r[1:]; run.pop(f)
    if todo: print(f'{len(R)} of {len(sc)} scenes have a voice. Run the same command again to go on.'); sys.exit(3)
    import soundfile as sf
    fps = cfg['fps']; T = 0; out = []; au = []
    for sid, c, _ in sc:
        a, cues, words = R[sid]; n = int(round(len(a) / SR * fps)); m = int(round((T + n) * SR / fps)) - int(round(T * SR / fps)); a = np.concatenate([a, np.zeros(max(0, m - len(a)), 'f')])[:m]
        out.append(dict(id=sid, ch=c, f0=T, n=n, cues=cues, words=words)); T += n; au.append(a)
    sf.write(proj.b('voice.wav'), np.concatenate(au), SR); json.dump(dict(chapters=ch, fps=fps, engine=eng, scenes=out), open(proj.b('timing.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    mins = T / fps / 60; nwds = sum(len(o['words']) for o in out); print(f'Length {int(mins)}:{int(mins % 1 * 60):02d}, {nwds} words, {nwds / mins:.0f} words a minute, {len(ch)} chapters, {len(sc)} scenes')
    if mins > cfg['max_minutes']: print(f'TOO LONG: the limit is {cfg["max_minutes"]} minutes. Cut examples and side facts from the video and keep them in the summary.')
    for o in out: print(f'  {o["f0"] / fps:7.1f}s  {o["n"] / fps:5.1f}s  {o["id"]}')
    advise(sc, cfg)
if __name__ == '__main__': main()
