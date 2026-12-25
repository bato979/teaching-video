#!/usr/bin/env python3
"""Open a source file so that no page is missed: python3 read_source.py FILE [folder]

PDF: the text of every page, plus a picture of every page in build/source/<name>/. Slides carry much of their meaning in
pictures, tables and arrows, so read the page pictures too, above all the pages marked LOOK.
Word, PowerPoint and similar files are turned into a PDF first when LibreOffice is here. Text files are printed as they are.
"""
import os, re, shutil, subprocess, sys
from common import *
def main():
    if len(sys.argv) < 2: return print(__doc__)
    f = os.path.abspath(sys.argv[1]); out = os.path.join(os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else '.'), 'build', 'source', re.sub(r'\W+', '_', os.path.splitext(os.path.basename(f))[0])); os.makedirs(out, exist_ok=True); ext = os.path.splitext(f)[1].lower()
    if ext in ('.txt', '.md', '.srt', '.vtt', '.csv'): print(open(f, encoding='utf-8', errors='replace').read()); return
    if ext != '.pdf':
        so = shutil.which('soffice') or shutil.which('libreoffice') or sys.exit('No converter here for ' + ext + '. Read it another way, or ask for a PDF.')
        subprocess.run([so, '--headless', '--convert-to', 'pdf', '--outdir', out, f], capture_output=True); f = os.path.join(out, os.path.splitext(os.path.basename(f))[0] + '.pdf')
    try: import pypdfium2 as pf
    except ImportError: from setup import pip_install; pip_install(['pypdfium2']); import pypdfium2 as pf
    d = pf.PdfDocument(f); n = len(d); print(f'{n} pages. Pictures: {out}/p01.jpg ... If the text below looks broken or out of order (common in Arabic and scanned files), read the pictures instead.')
    for i in range(n):
        pg = d[i]; t = re.sub(r'[ \t]+', ' ', pg.get_textpage().get_text_range()).strip(); im = pg.render(scale=min(2.2, 1400 / max(pg.get_size()))).to_pil().convert('RGB'); im.save(os.path.join(out, f'p{i + 1:02d}.jpg'), quality=82)
        pics = sum(1 for o in pg.get_objects(max_depth=3) if o.type == 3); print(f'\n===== page {i + 1} =====' + ('  LOOK at the picture' if len(t) < 120 or pics else '')); print(t)
if __name__ == '__main__': main()
