# Drawing the scenes

`scenes.py` starts with `from kit import *`. Each scene in script.md has one function with the same name:

```python
@scene
def heart(c, t, q):                       # c canvas, t seconds, q cues
    title(c, 'The heart is two pumps', q.start())
    a = q('left')                         # 0 to 1 once the voice reaches [left]
    with rise(c, a):                      # fades in while moving up
        panel(c, 110, 260, 800, 500)
        text(c, 'Left side', 150, 340, 56, KEY, 'F800')
```

Canvas 1920 x 1080. Keep content in x 110 to 1810, y 130 to 930. Captions sit at 962 to 1040. Text smaller than 32 is hard to read on a phone.

**Contents:** design rules · cues · colours and type · shapes · pictures · ready-made parts · movement · Arabic · traps

## Design rules

- Decide the picture before the words: what would you draw on a napkin to explain this? That goes in the middle and takes at least half of the screen. Words are labels.
- Vary the layout from scene to scene: big drawing, then comparison, then one huge number, then a chart. Three card lists in a row feel like slides.
- One accent colour per meaning for the whole video, for example BAD for the disease and GOOD for the treatment. Two or three accents on screen at most.
- Build up. Start with the simplest form of the drawing at t = 0 and add a part at each cue. When a new part arrives, dim what is finished (lower alpha) if the screen gets full.
- Keep things alive while the voice talks: breathing, flowing dots, a slow turn, a needle. Use `t` in a `math.sin`.
- Make movement tell the truth: if something is twice as fast, draw it twice as fast. Compute real curves with numpy when the shape matters.
- Reuse the same character, object and place in the opening and closing scenes.

## Cues

| | |
|---|---|
| `q('x')` | 0 to 1 in .5 s, eased |
| `q('x', .8, .3)` | in .8 s, starting .3 s after the cue |
| `q.pop('x')` | with a small bounce (scale) |
| `q.start(.4)`, `q.start(.4, 1.2)` | from the start of the scene, with an optional delay |
| `q.on('x')`, `q.since('x')`, `q.left('x')` | reached or not, seconds since, seconds until. `q.on('x', -.5)` is half a second earlier |
| `q.span('a', 'b')` | visible only between two cues |
| `None` instead of a cue name | already there from the start |

## Colours and type

Use names, so any theme works: `BG1 BG2 BG3 CARD CARD2 DEEP TEXT SOFT MUTE KEY GOOD BAD COOL EXTRA INK NOTE`. `INK` is for words on an accent colour. `mix(a, b, .3)` blends. Themes: `plum` (warm, health), `ocean` (science, technology), `forest` (nature, biology), `night` (space, computers, physics), `clay` (history, society, food), `paper` (light: maths, language, law). A lesson may set its own in project.json: `"colors": {"KEY": "#FFD166"}`.

Fonts: `F400` to `F800` text (F600 is the default), `TITLE` for titles and huge numbers, `M600` for code. Arabic, Greek and symbols are found automatically.

`text(c, 'words', x, y, size, colour, font, al, a, w=max_width)`: y is the baseline, al is `'l'`, `'c'` or `'r'`. `para(c, long, x, y, size, width)` wraps. `formula(c, r'\frac{a}{b}', x, y, size)` draws maths. `free=True` when a word is meant to lie on top of something.

## Shapes

`panel(c,x,y,w,h,col,a,edge)` · `rr(c,x,y,w,h,r,paint)` · `circ(c,x,y,r,paint)` · `line(c,x1,y1,x2,y2,paint)` · `P(col,a)` fill, `P(col,a,'s',8)` line of width 8 · `blob(points)` smooth organic shape · `poly(points)` straight · `fill(c,path,col,a,edge)` · `partial(path,u)` a line that draws itself · `arrow(c,x1,y1,x2,y2,col,w,u,bend=40)` · `flow(c,x1,y1,x2,y2,t,col)` moving dots · `glow(c,x,y,r,col,a)` · `ticked`, `crossed`, `number`, `ring` · `with at(c,x,y,scale,turn,alpha):` draw around 0,0 · `with clip(c, rpath(x,y,w,h,r)):` · `shade(x,y,r,[light,dark])` round shading as a paint

An organ, an animal or a machine is 3 to 8 blobs: silhouette, shading with `shade`, a darker edge line, two or three inner details.

## Pictures

- `icon(c, 'fluent-emoji-flat:airplane', x, y, size, a, r=turn)`: thousands of free pictures. Find them with `art.py find word`, look at build/art.jpg, save with `art.py get name`. Good for objects, bad as the main explanation: draw the thing being explained yourself.
- `person(c, x, y, k, t, skin=0..3, hair='#...', style='short|long|scarf|headdress|bald', top=COOL, mood='calm|happy|worried|thinking', look=-1..1)`: the character of the story. `bubble(c, words, x, y, w, a)` speech.
- `from kit_medical import *` adds baby, womb, pregnant woman, brain, lungs, placenta, blood cells, antibodies, immune cell, vial, syringe, chromosome, bacteria, muscle cell, contraction strip, ambulance.

## Ready-made parts

Items carry the cue that brings them in. Every one takes `(c, q, ...)` unless it says otherwise.

| Part | Use it for | Call |
|---|---|---|
| `title(c, s, a)` | scene title, 2 to 6 words | `title(c, 'Your hand is a wing', q.start())` |
| `chip(c,x,y,w,big,small,a)` | one fact | `chip(c, 1290, 210, 520, '73 tonnes', 'leaves the ground', q('lift'))` |
| `bullets` | 2 to 5 short points | `bullets(c, q, 150, 330, 700, [('a','Heart failure'), ('b','Hydrops')])` |
| `steps` | order matters | `steps(c, q, 110, 250, 900, [('s1','Check','the airway'), ('s2','Call', None)])` |
| `columns` | compare 2 to 4 things | `columns(c, q, [dict(cue='a', head='Artery', items=[('a1','thick wall')], pic=draw_artery), ...])` |
| `chain` | cause leads to effect | `chain(c, q, [('c1','Stress',pic1,'cortisol'), ('c2','Womb',pic2)])` |
| `timeline` | dates, weeks, stages | `timeline(c, q, 520, 0, 42, marks=[('m',20,'20 weeks','below')], spans=[('s',24,37,'Preterm',BAD)])` |
| `bignum(c,s,x,y,a,label,sub)` | one number that matters | `bignum(c, '6%', 960, 520, q('n'), 'of the air pressure')` |
| `bars`, `donut`, `plot` | shares, sizes, curves | `bars(c, q, 110, 320, 800, [('a','Placebo',55,'55%'), ('b','Drug',36,'36%')])` |
| `table` | several things, several features | `table(c, q, 110, 240, [420,600,600], ['','IgM','IgG'], [('r1',['Size','big','small'])])` |
| `sums` | worked example | `sums(c, q, 110, 260, 1700, [('s1','cells to mL','1000 ÷ 20','50 mL')])` |
| `code` | program text | `code(c, q, 110, 250, 1100, lines, focus=[('f1',2,3)])` |
| `note(c,x,y,w,head,body,a)` | sources differ, trap | `note(c, 1100, 300, 700, 'Your lecture says', '...', q('flag'))` |
| `tag(c, s, a)` | teacher's point, source | `tag(c, 'Your teacher’s point', q('t'))` |
| `quiz` | thinking pause | script `[go] question [[5]] [r1] ... [r2] ...`, then `quiz(c, q, 'Name the four keys', [('r1','Mother negative',None), ...])` |
| `mnemonic` | a word whose letters hold a list, 2 to 8 letters | `mnemonic(c, q, 'HELLP', [('m1','H','Hemolysis','red cells burst'), ('m2','EL','Elevated liver enzymes',None), ...], ask='word', pic=draw)`. `pic(c, x, y)` is optional, about 480 wide. To ask for it again: `pause=True` shows the letters and a countdown |
| `mcq` | exam question | script `[q] ... [[5]] [a] ...`, then `mcq(c, q, 1, 3, 'Question?', ['A','B','C','D'], 2, 'why C is right')` |
| `recap` | the ending | `recap(c, q, 'In one breath', [('r1','Air down','a tilted wing turns it',pic), ...])` |

`pic` is always a function `pic(c, x, y)` that draws centred on x, y, about 200 wide.

## Arabic

With `"lang": "ar"` titles, chips, bullets, steps, tables, quizzes and the chapter bar turn to the right by themselves. In your own drawings put the first thing on the right, and let arrows of time and cause point left. Give `al` explicitly if you place words yourself.

## Traps

- The checker finds overlaps between words, not between words and drawings. Look at the contact sheets for a line running through a label.
- Give text that sits inside a card a maximum width: `w=`.
- Don't draw the caption's sentence as a label.
- A lambda in a loop needs its variable bound: `lambda c, x, y, i=i: ...`
- Anything slow (numpy fields, long paths) goes into a function with `@functools.lru_cache`.
- No shapes from other people's characters, logos or slides.
