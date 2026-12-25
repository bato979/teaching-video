#!/usr/bin/env python3
"""Join the rendered scenes, add the voice, soft ticks in the thinking pauses, chapters and subtitles.

  python3 finish.py [folder] [--out DIR]
Makes  "<title>.mp4"  (full HD, chapters inside; the scenes are joined as they are, never compressed again) and  "<title>.srt".
"""
import json, os, re, subprocess, sys
import numpy as np
from common import *

def run(a): 
    r = subprocess.run([FFMPEG, '-y', '-hide_banner', '-loglevel', 'error'] + a, capture_output=True, text=True)
    if r.returncode: sys.exit('Video maker error: ' + r.stderr[-600:])
def info(f):
    e = subprocess.run([FFMPEG, '-hide_banner', '-i', f], capture_output=True, text=True).stderr; d = re.search(r'Duration: (\d+):(\d+):([\d.]+)', e); return int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), len(re.findall(r'Chapter #', e)), 'Audio:' in e, (re.search(r', (\d{3,4}x\d{3,4})', e) or [0, '?'])[1]
def stamp(t): return f'{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(t % 1 * 1000):03d}'

def clarity(film, mp4):
    """compare frames of the finished file with the drawings themselves: a soft or smeared video is caught here"""
    sk = film.k.skia; got = []; L = film.sc[::max(1, len(film.sc) // 10)]
    for o in L:
        f = o['f0'] + int(o['n'] * .6); r = subprocess.run([FFMPEG, '-loglevel', 'error', '-ss', f'{(f - .4) / film.fps:.4f}', '-i', mp4, '-frames:v', '1', '-vf', 'scale=in_color_matrix=bt709:in_range=tv', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True).stdout
        if len(r) != film.W * film.H * 4: continue
        a = np.frombuffer(r, 'uint8').reshape(film.H, film.W, 4)[:, :, :3].astype('f'); s = sk.Surface(film.W, film.H); film.draw(s.getCanvas(), f); b = s.toarray(colorType=sk.kRGBA_8888_ColorType)[:, :, :3].astype('f'); got.append((10 * np.log10(65025 / max(1e-9, float(((a - b) ** 2).mean()))), o['id']))
    if not got: return print('  Clarity could not be measured. Look at frames of the file yourself.')
    lo = min(got); print(f'  Clarity: {sum(g[0] for g in got) / len(got):.0f} dB on average, lowest {lo[0]:.0f} dB in "{lo[1]}" (38 or more is clear HD)')
    if lo[0] < 38 or film.H < 1080: print('  WARNING: this is not clear HD. Keep "crf" at 16 and the size at 1920 x 1080 in project.json, then render again.')

def main():
    import soundfile as sf
    proj = project_arg(); arg = sys.argv; out = os.path.abspath(arg[arg.index('--out') + 1]) if '--out' in arg else proj.p('output'); os.makedirs(out, exist_ok=True); os.chdir(proj.dir)
    segs = json.load(open(proj.b('segments.json'))); miss = [s for s in segs if not os.path.exists(proj.b('seg', s))]
    if miss: sys.exit(f'{len(miss)} scenes are not rendered yet. Run: render.py video')
    from frames import Film
    film = Film(proj); fps = film.fps; a, sr = sf.read(proj.b('voice.wav'), dtype='float32'); a = np.concatenate([a, np.zeros(max(0, int(film.total / fps * sr) - len(a)), 'f')])
    def add(t, x): i = int(t * sr); a[i:i + len(x)] += x[:max(0, len(a) - i)]
    def tone(fs, d, g, k): n = np.arange(int(d * sr)) / sr; return (g * sum(np.sin(2 * np.pi * f * n) for f in fs) / len(fs) * np.exp(-n * k) * np.minimum(1, n / .004)).astype('f')
    from narrate import read_script
    text = {s[0]: s[2] for s in read_script(proj)[1]}
    for o in film.sc:   # a pause of 3 s or more is a thinking pause: tick each second, then a small chime with the answer
        for m in re.finditer(r'\[\[([\d.]+)\]\]\s*\[(\w+)\]', text.get(o['id'], '')):
            p, t = float(m[1]), o['f0'] / fps + o['cues'][m[2]]
            if p >= 3:
                for k in range(int(min(p, 6))): add(t - k - 1 + .02, tone([1250], .09, .045, 55))
                add(t - .08, tone([523.25, 784, 1046.5], 1.4, .07, 3.2))
    sf.write(proj.b('mix.wav'), a, sr); name = re.sub(r'[\\/:*?"<>|]+', '', proj.cfg['file_name'] or proj.cfg['title']).strip() or 'lesson'; mp4 = os.path.join(out, name + '.mp4')
    open(proj.b('list.txt'), 'w').write(''.join(f"file '{proj.b('seg', s)}'\n" for s in segs)); esc = lambda s: re.sub(r'([=;#\\])', r'\\\1', s)
    meta = f';FFMETADATA1\ntitle={esc(proj.cfg["title"])}\n' + ''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(film.edges[i] / fps * 1000)}\nEND={int(film.edges[i + 1] / fps * 1000)}\ntitle={esc(c)}\n' for i, c in enumerate(film.ch)); open(proj.b('meta.txt'), 'w', encoding='utf-8').write(meta)
    snd = ['-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000', '-c:a', 'aac', '-b:a', '96k', '-ac', '1']; base = ['-f', 'concat', '-safe', '0', '-i', proj.b('list.txt'), '-i', proj.b('mix.wav'), '-i', proj.b('meta.txt'), '-map', '0:v', '-map', '1:a', '-map_metadata', '2', '-map_chapters', '2']
    tail = ['-movflags', '+faststart']; run(base + ['-c:v', 'copy'] + snd + tail + [mp4])
    n = 0
    with open(os.path.join(out, name + '.srt'), 'w', encoding='utf-8') as f:
        for o in film.sc:
            for ch in o['cap']: n += 1; f.write(f'{n}\n{stamp(o["f0"] / fps + ch[0][1])} --> {stamp(o["f0"] / fps + ch[-1][2])}\n{" ".join(w[0] for w in ch)}\n\n')
    d, nc, au, res = info(mp4); want = film.total / fps; print(f'{mp4}\n  {int(d // 60)}:{int(d % 60):02d}, {res}, {os.path.getsize(mp4) / 1e6:.1f} MB, {nc} chapters, sound: {"yes" if au else "MISSING"}')
    if abs(d - want) > .5: print(f'  WARNING: expected {want:.1f} s')
    clarity(film, mp4)
if __name__ == '__main__': main()
