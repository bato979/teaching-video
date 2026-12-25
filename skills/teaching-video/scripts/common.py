"""Shared paths and start-up. Import this before skia so the stand-in screen libraries are found."""
import ctypes, glob, json, os, shutil, sys
HOME = os.environ.get('TEACHING_VIDEO_HOME') or os.path.expanduser('~/.teaching-video')
VOICE = os.path.join(HOME, 'voice'); LIB = os.path.join(HOME, 'lib')
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FONTS = os.path.join(SKILL, 'assets', 'fonts')
for _f in sorted(glob.glob(os.path.join(LIB, 'lib*.so*'))):
    try: ctypes.CDLL(_f, mode=ctypes.RTLD_GLOBAL)
    except OSError: pass
FFMPEG = shutil.which('ffmpeg') or os.path.join(LIB, 'ffmpeg')
SR = 24000

DEFAULTS = {'title': 'Untitled', 'subtitle': '', 'lang': 'en', 'voice': 'af_heart', 'speed': 0.95, 'theme': 'plum', 'width': 1920, 'height': 1080,
            'fps': 30, 'target_minutes': 15, 'max_minutes': 20, 'say': {}, 'captions': True, 'file_name': '', 'crf': 16}   # crf: picture quality, lower is sharper; 16 is clear HD, above 20 moving things smear
class Project:
    """A working folder: project.json, script.md, scenes.py, points.json, summary.html; results go to build/."""
    def __init__(s, path='.'):
        s.dir = os.path.abspath(path); f = s.p('project.json')
        if not os.path.exists(f): sys.exit(f'No project.json in {s.dir}. Start with: python3 {os.path.join(SKILL, "scripts", "new_project.py")} FOLDER --title "..."')
        s.cfg = {**DEFAULTS, **json.load(open(f, encoding='utf-8'))}; s.build = s.p('build'); os.makedirs(s.build, exist_ok=True)
    def p(s, *a): return os.path.join(s.dir, *a)
    def b(s, *a): return os.path.join(s.build, *a)
    def __getattr__(s, k):
        if k in s.__dict__.get('cfg', {}): return s.cfg[k]
        raise AttributeError(k)
    def timing(s):
        f = s.b('timing.json')
        if not os.path.exists(f): sys.exit('No voice yet. Run narrate.py first.')
        return json.load(open(f, encoding='utf-8'))
def project_arg(): return Project(next((a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('-') and os.path.isdir(a)), '.'))
