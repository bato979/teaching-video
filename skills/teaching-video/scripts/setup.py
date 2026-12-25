#!/usr/bin/env python3
"""Get this computer ready to make a teaching video. Safe to run again: finished parts are skipped.

  python3 setup.py                 libraries + English voice
  python3 setup.py --arabic        also the multilingual voice (Arabic and 30 other languages)
  python3 setup.py --check         report only

Everything it fetches is free. Voice files are checked against a fixed SHA-256, so a changed or
broken copy is refused. Nothing is uploaded anywhere.
"""
import base64, glob, hashlib, importlib.util, io, json, os, re, shutil, subprocess, sys, sysconfig, tarfile, tempfile, time, urllib.request

HOME = os.environ.get('TEACHING_VIDEO_HOME') or os.path.expanduser('~/.teaching-video')
VOICE = os.path.join(HOME, 'voice'); LIB = os.path.join(HOME, 'lib')
PIP = [('numpy', 'numpy'), ('PIL', 'pillow'), ('soundfile', 'soundfile'), ('onnxruntime', 'onnxruntime'), ('onnx', 'onnx'),
       ('skia', 'skia-python'), ('uharfbuzz', 'uharfbuzz'), ('kokoro_onnx', 'kokoro-onnx'),
       ('espeakng_loader', 'espeakng-loader'), ('phonemizer', 'phonemizer'), ('matplotlib', 'matplotlib')]
K_SHA = 'ba4527a874b42b21e35f468c10d326fdff3c7fc8cac1f85e9eb6c0dfc35c334a'   # Kokoro-82M v1.0, 16-bit, Apache-2.0
K_HF = 'https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/onnx/model_fp16.onnx'
# Supertonic 3 (Supertone, OpenRAIL-M), 8-bit files as converted by the sherpa-onnx project
S_SHA = {'duration_predictor.onnx': 'c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db',
         'text_encoder.onnx': 'c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff',
         'vector_estimator.onnx': '20cd86fa5c6effedfda0e7cffe5b0569ca401c440a0c3a1d72bf39286c0db3fd',
         'vocoder.onnx': 'e923d60f53f95eb1ce235f1dc33ec56d9c057823c96fa6f8acf98f32b0da6152',
         'tts.json': '42078d3aef1cd43ab43021f3c54f47d2d75ceb4e75f627f118890128b06a0d09',
         'unicode_indexer.bin': '8402ca48e5189a8950138580b0fff64db6f072f24ac07cd54ba8b2fbb9883b30',
         'voice.bin': '67d5209b0ee8ce6c74105ffbe12fe6a7628aea3b4ba2fcb308a4a67938a93ce8'}
problems = []

def say(*a): print(*a, flush=True)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def fetch(url, tries=3, timeout=240):
    err = None
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'teaching-video-setup'}), timeout=timeout).read()
        except Exception as e:
            err = e
            if getattr(e, 'code', 0) in (401, 403, 404): break
            time.sleep(2 + 3 * i)
    raise RuntimeError(f'{url.split("/")[2]}: {err}')

def npm(name, ver):
    """Download one npm package as plain files. Its code is never installed or run.
    Some sandboxes (ChatGPT for example) only reach npm through their own mirror. The npm program knows
    the way there, so it is asked first when a mirror is set, and second everywhere else."""
    mirror = any(k.lower() == 'npm_config_registry' for k in os.environ); err = None
    for way in ((_npm_pack, _npm_direct) if mirror else (_npm_direct, _npm_pack)):
        try: return way(name, ver)
        except Exception as e: err = err or e
    raise err
def _npm_pack(name, ver):
    exe = shutil.which('npm')
    if not exe: raise RuntimeError('npm is not installed')
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([exe, 'pack', f'{name}@{ver}', '--ignore-scripts', '--silent', '--pack-destination', d], capture_output=True, text=True, cwd=d, timeout=600)
        f = glob.glob(os.path.join(d, '*.tgz'))
        if not f: raise RuntimeError('npm pack: ' + (r.stderr.strip().splitlines() or ['no file'])[-1][:160])
        return tarfile.open(fileobj=io.BytesIO(open(f[0], 'rb').read()))
def _npm_direct(name, ver):
    d = json.loads(fetch(f'https://registry.npmjs.org/{name.replace("/", "%2f")}/{ver}', timeout=40))
    b = fetch(d['dist']['tarball'])
    if d['dist'].get('integrity', '').split('-', 1)[-1] != base64.b64encode(hashlib.sha512(b).digest()).decode(): raise RuntimeError(name + ': damaged download')
    return tarfile.open(fileobj=io.BytesIO(b))

def pip_install(names):
    base = [sys.executable, '-m', 'pip', 'install', '-q', '--disable-pip-version-check']
    r = None
    for extra in ([], ['--break-system-packages'], ['--user', '--break-system-packages']):
        r = subprocess.run(base + extra + names, capture_output=True, text=True)
        if r.returncode == 0: return True
    problems.append('Could not install ' + ', '.join(names) + ': ' + (r.stderr.strip().splitlines() or ['?'])[-1][:200]); return False

def try_import(mod):
    r = subprocess.run([sys.executable, '-c', f'import {mod}'], capture_output=True, text=True, env=env())
    return r.returncode == 0, r.stderr
def env():
    e = dict(os.environ); e['LD_LIBRARY_PATH'] = LIB + (':' + e['LD_LIBRARY_PATH'] if e.get('LD_LIBRARY_PATH') else ''); return e

def libraries():
    miss = [p for m, p in PIP if importlib.util.find_spec(m) is None]
    if miss: say('Installing', ', '.join(miss)); pip_install(miss) or [pip_install([m]) for m in miss]
    ok, err = try_import('skia')
    if not ok and 'cannot open shared object' in err: graphics(err); ok, err = try_import('skia')
    if not ok: problems.append('The drawing engine (skia-python) does not start: ' + (err.strip().splitlines() or ['?'])[-1][:200])
    return ok

def graphics(err):
    """skia links to the screen libraries libEGL and libGL but never uses them when it draws to memory.
    Where they are missing, empty stand-ins are enough. If there is no C compiler, use the system package."""
    os.makedirs(LIB, exist_ok=True)
    so = (glob.glob(os.path.join(sysconfig.get_paths()['platlib'], 'skia*.so')) + glob.glob(os.path.join(sysconfig.get_paths()['purelib'], 'skia*.so')) + glob.glob(os.path.expanduser('~/.local/lib/python3*/site-packages/skia*.so')))
    if shutil.which('gcc') and so:
        syms = sorted(set(re.findall(rb'\x00((?:egl|glX|gl)[A-Z][A-Za-z0-9]+)(?=\x00)', open(so[0], 'rb').read())))
        code = b'\n'.join(b'void *%s(void){return 0;}' % s for s in syms)
        for _ in range(2):
            m = re.search(r'(lib(?:EGL|GL|GLX|OpenGL)\.so\.\d+)', err)
            if not m: break
            subprocess.run(['gcc', '-shared', '-fPIC', '-w', '-x', 'c', '-', '-Wl,-soname,' + m[1], '-o', os.path.join(LIB, m[1])], input=code)
            ok, err = try_import('skia')
            if ok: say('Drawing engine ready (stand-in screen libraries)'); return
    if shutil.which('apt-get'):
        pre = [] if os.geteuid() == 0 else ['sudo', '-n']
        subprocess.run(pre + ['apt-get', 'update', '-qq'], capture_output=True); subprocess.run(pre + ['apt-get', 'install', '-y', '-qq', 'libegl1', 'libgl1'], capture_output=True)

def kokoro():
    d = os.path.join(VOICE, 'kokoro'); f = os.path.join(d, 'model.onnx'); os.makedirs(d, exist_ok=True)
    if not (os.path.exists(f) and (os.path.exists(f + '.ok') or sha(f) == K_SHA)):
        for label, get in (('npm', _k_npm), ('Hugging Face', lambda: fetch(K_HF))):
            try:
                say('Downloading the English voice (about 150 MB) from', label); b = get()
                if hashlib.sha256(b).hexdigest() != K_SHA: raise RuntimeError('the file does not match the official one')
                open(f, 'wb').write(b); open(f + '.ok', 'w').write(K_SHA); break
            except Exception as e: say('  not from there:', str(e)[:160])
        else: problems.append('The natural English voice could not be downloaded.'); return False
    if len(glob.glob(os.path.join(d, '*.bin'))) < 20:
        try:
            t = npm('kokoro-js', '1.2.1')
            for m in t.getmembers():
                if m.name.startswith('package/voices/') and m.name.endswith('.bin') and m.size == 522240:
                    open(os.path.join(d, os.path.basename(m.name)), 'wb').write(t.extractfile(m).read())
        except Exception as e: problems.append(f'The voice styles could not be downloaded: {e}'); return False
    return True
def _k_npm():
    t = npm('kokoro-fp16-shards', '1.0.4'); return b''.join(t.extractfile(f'package/kokoro-fp16.part{i}.bin').read() for i in range(10))

def supertonic():
    d = os.path.join(VOICE, 'supertonic'); os.makedirs(d, exist_ok=True)
    if importlib.util.find_spec('sherpa_onnx') is None: pip_install(['sherpa-onnx'])
    if all(os.path.exists(os.path.join(d, n)) for n in S_SHA): return True
    try:
        say('Downloading the multilingual voice (about 140 MB)'); base = '@3sln/donki-lle-voice-multi'
        T = {n: npm(n, '0.1.1') for n in (base, base + '-2', base + '-3')}
        js = T[base].extractfile('package/voice.js').read().decode(); man = json.loads(js[js.index('{'):js.rindex('}') + 1])
        for name, info in man['files'].items():
            if name not in S_SHA: raise RuntimeError('unexpected file ' + name)
            b = b''
            for p in info['parts']:
                pk, path = re.fullmatch(r'(@3sln/[\w-]+)@0\.1\.1/(c/\d+\.js)', p).groups(); s = T[pk].extractfile('package/' + path).read()
                b += base64.b64decode(s[s.index(b'"') + 1:s.rindex(b'"')])
            if hashlib.sha256(b).hexdigest() != S_SHA[name]: raise RuntimeError(name + ' does not match the known file')
            open(os.path.join(d, name), 'wb').write(b)
        return True
    except Exception as e: problems.append(f'The multilingual voice could not be downloaded: {e}'); return False

def main():
    os.makedirs(HOME, exist_ok=True); arabic = '--arabic' in sys.argv or '--multilingual' in sys.argv
    if '--check' in sys.argv:
        for m, _ in PIP: say(f'{m:16}', 'ok' if try_import(m)[0] else 'MISSING')
    else:
        draw = libraries(); k = kokoro(); s = supertonic() if arabic else None
        ff = bool(shutil.which('ffmpeg'))
        if not ff:
            try:
                import importlib.util as iu
                if iu.find_spec('imageio_ffmpeg') is None: pip_install(['imageio-ffmpeg'])
                import imageio_ffmpeg; os.makedirs(LIB, exist_ok=True); p = os.path.join(LIB, 'ffmpeg'); os.path.exists(p) or os.symlink(imageio_ffmpeg.get_ffmpeg_exe(), p); ff = True
            except Exception as e: problems.append(f'ffmpeg is missing: {e}')
        say('\nDrawing engine :', 'ready' if draw else 'NOT READY'); say('English voice  :', 'ready' if k else 'NOT READY')
        if arabic: say('Arabic voice   :', 'ready' if s else 'NOT READY')
        say('Video maker    :', 'ready' if ff else 'NOT READY'); say('Processor cores:', os.cpu_count(), '| free disk:', shutil.disk_usage(HOME).free // 10**9, 'GB')
    if problems:
        say('\nProblems:'); [say(' -', p) for p in problems]
        say('\nIf the network is blocked, see references/setup-and-limits.md for what to tell the user and which fallback to use.'); sys.exit(1)
if __name__ == '__main__': main()
