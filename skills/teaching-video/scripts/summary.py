#!/usr/bin/env python3
"""summary.html -> "<title> summary.pdf", with a picture of each page to look at: python3 summary.py [folder] [--out DIR]"""
import os, re, shutil, subprocess, sys
from common import *
LIGHT = {'plum': ('#4E0F20','#7A1730','#B23A48','#33121B','#FFF9F5','#EBD3CB','#FFC05C'), 'ocean': ('#0B3046','#14506E','#1B6FA8','#10242E','#F6FBFD','#CFE0E8','#FFC95C'), 'forest': ('#13382B','#22543F','#2E7D5B','#12251D','#F8FBF5','#D3E2D3','#F9CC55'), 'night': ('#1F1E50','#34327A','#5450B8','#1A1938','#FAFAFF','#DAD9EE','#FFCB57'), 'clay': ('#452012','#6A3420','#B0522B','#2E1A10','#FFFAF4','#EBD9CB','#FFD166'), 'paper': ('#5A3410','#8A4B00','#A85A00','#2A1B14','#FFFDF8','#E8DAC6','#FFC95C')}
def has_weasy():
    code = 'import weasyprint'; ok = lambda: subprocess.run([sys.executable, '-c', code], capture_output=True).returncode == 0
    if ok(): return True
    from setup import pip_install
    pip_install(['weasyprint'])
    if ok(): return True
    if shutil.which('apt-get'):
        pre = [] if os.geteuid() == 0 else ['sudo', '-n']; subprocess.run(pre + ['apt-get', 'update', '-qq'], capture_output=True); subprocess.run(pre + ['apt-get', 'install', '-y', '-qq', 'libpango-1.0-0', 'libpangoft2-1.0-0', 'libharfbuzz-subset0'], capture_output=True)
    return ok()
def main():
    proj = project_arg(); arg = sys.argv; out = os.path.abspath(arg[arg.index('--out') + 1]) if '--out' in arg else proj.p('output'); os.makedirs(out, exist_ok=True); h = open(proj.p('summary.html'), encoding='utf-8').read()
    left = re.findall(r'\{\{(?!FONTS|C[0-6])[^}]*\}\}|TODO|REPLACE', h)
    if left: print('WARNING: the template still has gaps to fill:', ', '.join(sorted(set(left))[:8]))
    for i, col in enumerate(LIGHT.get(proj.cfg['theme'], LIGHT['plum'])): h = h.replace('{{C%d}}' % i, col)
    h = h.replace('{{FONTS}}', 'file://' + FONTS); f = proj.p('build', 'summary.built.html'); name = (re.sub(r'[\\/:*?"<>|]+', '', proj.cfg['file_name'] or proj.cfg['title']).strip() or 'lesson') + (' - الملخص' if proj.cfg['lang'] == 'ar' else ' summary'); pdf = os.path.join(out, name + '.pdf'); open(f, 'w', encoding='utf-8').write(h); how = None
    if has_weasy(): r = subprocess.run([sys.executable, '-c', 'import sys,weasyprint; weasyprint.HTML(sys.argv[1], base_url=sys.argv[2]).write_pdf(sys.argv[3])', f, proj.dir + '/', pdf], capture_output=True, text=True); how = 'weasyprint' if r.returncode == 0 else print(r.stderr[-400:])
    if not how:
        for b in ('chromium', 'chromium-browser', 'google-chrome', 'chrome'):
            if shutil.which(b) and subprocess.run([b, '--headless', '--no-sandbox', '--no-pdf-header-footer', '--allow-file-access-from-files', '--print-to-pdf=' + pdf, 'file://' + f], capture_output=True).returncode == 0: how = b; break
    if not how: shutil.copy(f, pdf[:-4] + '.html'); sys.exit('No PDF maker is available here. The summary was saved as a web page instead: ' + pdf[:-4] + '.html')
    try: import pypdfium2 as pf
    except ImportError: from setup import pip_install; pip_install(['pypdfium2']); import pypdfium2 as pf
    d = pf.PdfDocument(pdf); os.makedirs(proj.b('look'), exist_ok=True); print(f'{pdf}\n  {len(d)} pages, {os.path.getsize(pdf) // 1024} KB, made with {how}')
    for i in range(len(d)):
        im = d[i].render(scale=1.6).to_pil().convert('RGB'); p = proj.b('look', f'summary-{i + 1}.png'); im.save(p); g = im.convert('L').resize((60, 85)); bg = g.getpixel((1, 60)); rows = [y for y in range(80) if any(abs(g.getpixel((x, y)) - bg) > 14 for x in range(4, 56))]; full = (max(rows) + 1) / 80 if rows else 0; print(f'  page {i + 1}: {p}' + (f'  only {full:.0%} full' if full < .55 else ''))
if __name__ == '__main__': main()
