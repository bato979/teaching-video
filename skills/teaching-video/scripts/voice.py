"""The narrator. Turns script text into sound and gives the start time of every word.

Text marks:  [cue]            a moment the drawing can wait for (letters, digits, underscore)
             {shown|spoken}   the caption shows one thing, the voice says another:  {OSCE|oskee}
             {shown|/IPA/}    exact sounds for a hard word:  {Kleihauer|/klˈaɪhaʊɚ/}
             [[1.5]]          1.5 seconds of silence
Engines: Kokoro (English and a few more), Supertonic 3 (Arabic and 30 languages), eSpeak (robotic, last resort),
         silent (captions only). Everything runs on this computer.
"""
import difflib, hashlib, json, os, re, sys
import numpy as np
from common import *

KLANG = {'a': 'en-us', 'b': 'en-gb', 'e': 'es', 'f': 'fr-fr', 'h': 'hi', 'i': 'it', 'p': 'pt-br'}
RTL = ('ar', 'fa', 'ur', 'he')
norm = lambda w: re.sub(r"[^\w']", '', w.lower())

def ready(engine):
    d = os.path.join(VOICE, engine)
    return os.path.exists(os.path.join(d, 'model.onnx')) if engine == 'kokoro' else os.path.exists(os.path.join(d, 'vocoder.onnx')) if engine == 'supertonic' else True
def choose(cfg):
    e = cfg.get('engine')
    if e: return e
    if cfg['lang'] in ('en', 'es', 'fr', 'it', 'pt', 'hi') and ready('kokoro'): return 'kokoro'
    if ready('supertonic'): return 'supertonic'
    return 'espeak'

def widen(src, dst):
    """The voice file stores 16-bit numbers. Some sentences overflow 16-bit arithmetic and come out as noise or nothing,
    so do the sums in 32 bits. Also let the model report how long each sound lasts, which gives exact word times."""
    import onnx
    from onnx import numpy_helper as nh, TensorProto as T
    m = onnx.load(src); g = m.graph
    def fix(t): return nh.from_array(nh.to_array(t).astype('float32'), t.name) if t.data_type == T.FLOAT16 else t
    for i, t in enumerate(g.initializer):
        if t.data_type == T.FLOAT16: g.initializer[i].CopyFrom(fix(t))
    for n in g.node:
        for a in n.attribute:
            if n.op_type == 'Cast' and a.name == 'to' and a.i == T.FLOAT16: a.i = T.FLOAT
            elif a.type == onnx.AttributeProto.TENSOR and a.t.data_type == T.FLOAT16: a.t.CopyFrom(fix(a.t))
    for v in list(g.input) + list(g.output) + list(g.value_info):
        if v.type.tensor_type.elem_type == T.FLOAT16: v.type.tensor_type.elem_type = T.FLOAT
    g.output.append(onnx.helper.make_tensor_value_info('/encoder/Clip_output_0', T.FLOAT, None))
    onnx.save(m, dst + '.tmp'); os.replace(dst + '.tmp', dst)

class Narrator:
    def __init__(s, proj):
        s.cfg = proj.cfg; s.engine = choose(s.cfg); s.cache = proj.b('voice'); os.makedirs(s.cache, exist_ok=True); s._k = s._t = None; s.notes = []
        s.sayre = re.compile(r'(?<![\w])(' + '|'.join(re.escape(k) for k in sorted(s.cfg['say'], key=len, reverse=True)) + r')(?![\w])') if s.cfg['say'] else None
    # ---- text ----
    def parse(s, text):
        """-> sentences [(shown, spoken, [cues before])], floats for pauses, ('tail', cues)"""
        out, cur, pend = [], [], []
        for t in re.findall(r'\[\[[\d.]+\]\]|\[\w+\]|[^\s{}\[\]]*\{[^}]*\}[^\s\[\]]*|[^\s\[\]]+', text):
            if t.startswith('[['):
                if cur: out.append(cur); cur = []
                out.append(float(t[2:-2])); continue
            m = re.fullmatch(r'\[(\w+)\]', t)
            if m: pend.append(m[1]); continue
            m = re.fullmatch(r'([^{]*)\{([^|}]*)\|([^}]*)\}(.*)', t)
            if m: sh, sp = m[1] + m[2] + m[4], (m[1] + ' ' if m[1] else '') + m[3] + m[4]
            else: sh = sp = t
            cur.append((sh, sp, pend)); pend = []
            if re.search(r'[.?!؟…]["”)]?$', sh) and not re.search(r'\b(Dr|Mr|Mrs|Ms|vs|etc|e\.g|i\.e|St|No)\.$', sh): out.append(cur); cur = []
        if cur: out.append(cur)
        if pend: out.append(('tail', pend))
        return out
    def spoken(s, word):
        if '/' in word and re.search(r'/[^/]+/', word): return word
        return s.sayre.sub(lambda m: s.cfg['say'][m[1]], word) if s.sayre else word
    # ---- engines: each returns (sound, [start of each word]) ----
    def synth(s, words, voice, speed):
        words = [s.spoken(w) for w in words]; key = hashlib.md5(json.dumps([s.engine, words, voice, speed, 3]).encode()).hexdigest(); f = os.path.join(s.cache, key)
        if os.path.exists(f + '.npy'): return np.load(f + '.npy'), json.load(open(f + '.json'))
        a, t = getattr(s, '_' + s.engine)(words, voice, speed); np.save(f + '.npy', a.astype('float32')); json.dump(t, open(f + '.json', 'w')); return a, t
    def _tok(s):
        if s._t is None:
            from kokoro_onnx.tokenizer import Tokenizer
            s._t = Tokenizer()
        return s._t
    def phonemes(s, words, lang='en-us'):
        """sounds of the sentence and, for every sound, the word it belongs to"""
        tk = s._tok(); out = ''; own = []; run = []
        def flush():
            nonlocal out
            if not run: return
            txt = ' '.join(w for _, w in run); ph = tk.phonemize(txt, lang); single = ''; so = []
            for i, w in run: x = tk.phonemize(w, lang); single += x + ' '; so += [i] * (len(x) + 1)
            o = [None] * len(ph)
            for b in difflib.SequenceMatcher(None, single, ph, autojunk=False).get_matching_blocks():
                for k in range(b.size): o[b.b + k] = so[b.a + k]
            last = run[0][0]
            for j in range(len(o)): last = o[j] = last if o[j] is None else max(last, o[j])
            if out: out += ' '; own.append(own[-1])
            out += ph; own.extend(o); run.clear()
        for i, w in enumerate(words):
            m = re.search(r'/([^/]+)/', w)
            if m:
                flush(); pre, post = w[:m.start()], w[m.end():]; x = m[1] + re.sub(r'[^.,!?;:]', '', post)
                if out: out += ' '; own.append(own[-1])
                out += x; own.extend([i] * len(x))
            else: run.append((i, w))
        flush(); return out, own
    def _kokoro(s, words, voice, speed):
        if s._k is None:
            import onnx, onnxruntime as ort
            f = os.path.join(VOICE, 'kokoro', 'timed32.onnx')
            if not os.path.exists(f): widen(os.path.join(VOICE, 'kokoro', 'model.onnx'), f)
            o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get('TV_THREADS', '0')); o.log_severity_level = 3
            s._k = ort.InferenceSession(f, o, providers=['CPUExecutionProvider'])
        ph, own = s.phonemes(words, KLANG.get(voice[0], 'en-us')); V = s._tok().vocab
        keep = [i for i, c in enumerate(ph) if c in V]
        if len(keep) > 500: raise SystemExit('A sentence is too long for the voice. Split it: ' + ' '.join(words)[:80])
        style = np.fromfile(os.path.join(VOICE, 'kokoro', voice + '.bin'), 'float32').reshape(-1, 256)[len(keep)][None]
        a, d = s._k.run(None, {'input_ids': np.array([[0] + [V[ph[i]] for i in keep] + [0]], 'int64'), 'style': style, 'speed': np.array([speed], 'float32')})
        a = a.reshape(-1).astype('float32')
        if not np.isfinite(a).all(): raise SystemExit('The voice failed on: ' + ' '.join(words)[:80])
        d = np.asarray(d, 'float64').reshape(-1); edge = np.cumsum(np.concatenate([[0], d])) * 600 / SR
        st = {}
        for j, i in enumerate(keep):
            if ph[i] not in ' ,.;:!?—…': st.setdefault(own[i], edge[j + 1])
        return s._trim(a, [st.get(i) for i in range(len(words))])
    def _supertonic(s, words, voice, speed):
        import sherpa_onnx as so
        if s._k is None:
            p = lambda n: os.path.join(VOICE, 'supertonic', n)
            s._k = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=so.OfflineTtsSupertonicModelConfig(duration_predictor=p('duration_predictor.onnx'), text_encoder=p('text_encoder.onnx'), vector_estimator=p('vector_estimator.onnx'), vocoder=p('vocoder.onnx'), tts_json=p('tts.json'), unicode_indexer=p('unicode_indexer.bin'), voice_style=p('voice.bin')), num_threads=2, provider='cpu')))
        g = so.GenerationConfig(); g.sid = int(voice) if str(voice).isdigit() else 0; g.speed = float(speed); g.num_steps = 8; g.extra = {'lang': s.cfg['lang']}
        r = s._k.generate(' '.join(re.sub(r'/', '', w) for w in words), g); a = np.asarray(r.samples, 'float32')
        if r.sample_rate != SR: n = int(len(a) * SR / r.sample_rate); a = np.interp(np.arange(n) * r.sample_rate / SR, np.arange(len(a)), a).astype('float32')
        a, _ = s._trim(a, []); return a, s._guess(a, words)
    def _espeak(s, words, voice, speed):
        import subprocess, tempfile, espeakng_loader as el, ctypes, soundfile as sf
        lib = ctypes.CDLL(el.get_library_path()); buf = []
        CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p); cb = CB(lambda w, n, e: (buf.append(np.ctypeslib.as_array(w, (n,)).copy()) if w and n > 0 else None, 0)[1])
        rate = lib.espeak_Initialize(1, 0, el.get_data_path().encode(), 0); lib.espeak_SetSynthCallback(cb); lib.espeak_SetVoiceByName({'en': 'en-us'}.get(s.cfg['lang'], s.cfg['lang']).encode()); lib.espeak_SetParameter(1, int(160 * speed), 0)
        t = ' '.join(re.sub(r'/', '', w) for w in words).encode(); lib.espeak_Synth(t, len(t) + 1, 0, 1, 0, 1, None, None); lib.espeak_Synchronize()
        a = np.concatenate(buf).astype('float32') / 32768; a = np.interp(np.arange(int(len(a) * SR / rate)) * rate / SR, np.arange(len(a)), a).astype('float32'); a, _ = s._trim(a, []); return a, s._guess(a, words)
    def _silent(s, words, voice, speed):
        L = [len(w) + 1.5 for w in words]; t = np.cumsum([0] + L) * 0.068 / speed; return np.zeros(int((t[-1] + .3) * SR), 'float32'), [float(x) for x in t[:-1]]
    # ---- helpers ----
    def _trim(s, a, st):
        e = np.convolve(np.abs(a), np.ones(480) / 480, 'same'); ix = np.where(e > 0.004)[0]
        if not len(ix): return a, [0.0 for _ in st]
        i0 = max(0, ix[0] - 600); a = a[i0:ix[-1] + 1200]; d = len(a) / SR; out = []; prev = 0.0
        for x in st: prev = max(prev, min(d - .02, x - i0 / SR)) if x is not None else prev; out.append(round(prev, 4))
        return a, out
    def _guess(s, a, words):
        """no exact times from this voice: spread words by length over the voiced parts, and pin them to the pauses at commas"""
        e = np.convolve(np.abs(a), np.ones(480) / 480, 'same')[::240]; loud = e > max(0.006, .06 * np.percentile(e, 95)); d = len(a) / SR
        gaps = []; i = 0
        while i < len(loud):
            if not loud[i]:
                j = i
                while j < len(loud) and not loud[j]: j += 1
                if j - i >= 12 and i > 5 and j < len(loud) - 5: gaps.append((i * .01, j * .01))
                i = j
            else: i += 1
        L = np.cumsum([0] + [len(norm(w)) + 1.2 for w in words]); com = [i + 1 for i, w in enumerate(words[:-1]) if re.search(r'[,،;:؛—]$', w)]
        kx, ky = [0], [0.02]; used = -1
        for c in com:
            want = L[c] / L[-1] * d; best = min((g for k, g in enumerate(gaps) if k > used), key=lambda g: abs(g[1] - want), default=None)
            if best and abs(best[1] - want) < .2 * d + .25: used = gaps.index(best); kx.append(L[c]); ky.append(best[1])
        kx.append(L[-1]); ky.append(d - .03); return [round(float(x), 4) for x in np.interp(L[:-1], kx, ky)]
    # ---- a whole scene ----
    def scene(s, text, gap=.40, lead=.25, tail=.45):
        """-> sound, {cue: time}, [[shown, start, end, sentence]]"""
        au = [np.zeros(int(lead * SR), 'f')]; t = lead; cues = {}; words = []; si = 0; voice, speed = s.cfg['voice'], s.cfg['speed']
        for z in s.parse(text):
            if isinstance(z, float): au.append(np.zeros(int(z * SR), 'f')); t += z; continue
            if isinstance(z, tuple):
                for c in z[1]: cues[c] = t
                continue
            a, ts = s.synth([w[1] for w in z], voice, speed); d = len(a) / SR
            for i, w in enumerate(z):
                words.append([w[0], round(t + ts[i], 3), round(t + (ts[i + 1] if i + 1 < len(z) else d - .03), 3), si])
                for c in w[2]: cues[c] = round(t + ts[i], 3)
            n = int(gap * SR); au += [a, np.zeros(n, 'f')]; t += (len(a) + n) / SR; si += 1
        au.append(np.zeros(int(tail * SR), 'f')); return np.concatenate(au), cues, words
