#!/usr/bin/env python3
"""Start a lesson: python3 new_project.py FOLDER --title "How X works" [--lang en] [--theme ocean] [--minutes 12] [--max 20] [--voice af_heart]"""
import json, os, shutil, sys
from common import SKILL, DEFAULTS
def opt(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith('-'): return print(__doc__)
    d = os.path.abspath(sys.argv[1]); os.makedirs(d, exist_ok=True); lang = opt('--lang', 'en'); f = os.path.join(d, 'project.json')
    if os.path.exists(f): sys.exit('There is already a lesson in ' + d)
    json.dump({'title': opt('--title', 'Untitled'), 'lang': lang, 'voice': opt('--voice', 'af_heart' if lang == 'en' else '1'), 'speed': .95 if lang == 'en' else 1.0, 'theme': opt('--theme', 'plum'), 'target_minutes': float(opt('--minutes', 15)), 'max_minutes': float(opt('--max', 20)), 'fps': int(opt('--fps', 30)), 'width': 1920, 'height': 1080, 'say': {}}, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'sources': [], 'points': [], 'conflicts': [], 'own_numbers': []}, open(os.path.join(d, 'points.json'), 'w'), indent=1); T = os.path.join(SKILL, 'assets', 'summary-template.html'); os.path.exists(T) and shutil.copy(T, os.path.join(d, 'summary.html'))
    open(os.path.join(d, 'scenes.py'), 'w').write('from kit import *\n\n'); open(os.path.join(d, 'script.md'), 'w').write('// # Chapter   ## scene_name   then the words, with [cue] marks\n'); print('Lesson folder ready:', d)
if __name__ == '__main__': main()
