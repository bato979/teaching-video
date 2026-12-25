# Writing script.md

Write for the ear. Read each sentence aloud in your head: if you would run out of breath, split it.

## Format

```
# The question                      chapter title, 2 to 5 words, shown at the top
## seat                             scene name: small letters, one word, same name as its function in scenes.py
You're in seat {12A|twelve A}. [roar] The engines roar. [lift] And {73|seventy-three} tonnes leave the ground.

## ask
[q1] What is holding you up? [q2] And could it stop?
// a line that starts with two slashes is a note to yourself
```

| Mark | Meaning |
|---|---|
| `[name]` | a cue: the drawing changes at the next word. Put it right before the word that names the thing |
| `{shown\|spoken}` | caption shows the first, voice says the second: `{16%\|sixteen percent}`, `{MCQ\|M C Q}` |
| `{shown\|/sounds/}` | exact sounds (IPA) when a respelling isn't enough |
| `[[1.2]]` | silence in seconds. Three seconds or more followed by a cue becomes a thinking pause with ticks and a chime |

Words that come back often go once into `"say"` in project.json: `{"say": {"OSCE": "oskee", "Kleihauer": "/klˈaɪhaʊɚ/"}}`.
Write numbers, symbols and abbreviations the way they should be spoken. "Rh" alone comes out as one sound, `{Rh|R H}` is right.

## Scenes

- One scene = one picture that builds up. 10 to 45 seconds, 3 to 8 cues.
- The first cue should come within 2 seconds, so the screen is never empty.
- Give a cue at least 0.8 s before the next, or the eye can't follow.
- Words per scene: about 25 to 105. Words for the whole video: minutes x 150, minus the pauses.

| Length | Chapters | Scenes | Words |
|---|---|---|---|
| 3 min | 3 | 7 to 9 | 420 |
| 8 min | 5 to 6 | 16 to 20 | 1100 |
| 15 min | 8 to 9 | 32 to 40 | 2100 |

## Patterns that work

**Hook:** place, person, trouble, question. "You're in the clinic. This is Fatimah. She feels well. So why are you worried?"

**Wrong idea:** "[wrong] You may have heard that... [show] Here's the test. [no] So that can't be it. [right] What really happens is..."

**Thinking pause (use `quiz`):** `Pause here. [go] What are the three forces? [[5]] [r1] Lift. [r2] Drag. [r3] Weight.`

**Mnemonic (use `mnemonic`):** after the items are understood. `One word holds all three. [word] {HELLP|help}. [m1] {H|aitch}, hemolysis. Red cells burst. [m2] {EL|E L}, elevated liver enzymes. [m3] {LP|L P}, low platelets.` Write letters the way they are said.

**Mnemonic, asked again later:** `[word] Remember {HELLP|help}? Say it before I do. [[5]] [m1] Hemolysis. [m2] Elevated liver enzymes. [m3] Low platelets.` Same drawing, with `pause=True`.

**Exam question (use `mcq`):** `[q] Number one. The question, in one or two sentences. [[5]] [a] The answer, and why.` The options are only on screen, so the question must make sense without them.

**Teacher's point:** "Your teacher stresses this one." Show `tag(c, 'Your teacher’s point', q('cue'))`.

**Sources differ:** say what will be asked, then the other view in one sentence, with a `note`. Details go to the summary.

**Recap (use `recap`):** 3 to 6 fragments, each under 8 words, in the order of the lesson.

## Arabic and other languages

- Set `"lang": "ar"`. The page furniture, bullets and cards turn right to left by themselves.
- Write clear Modern Standard Arabic, or light white dialect if the user speaks that way to you. Keep technical terms in English where the user's field does: write `{Preeclampsia|بري إكلامبسيا}` so the voice says it in Arabic letters.
- Add vowel marks only on words that could be read two ways: `{قِسم|قِسم}`.
- Write numbers as words for the voice: `{28|ثمانية وعشرين}`.
- The voice gives no exact word times, so highlighted words can be up to about 0.3 s off. Keep cues at the start of a sentence or right after a comma.

## Check before making the voice

`narrate.py --plan` for length per chapter, `narrate.py --sounds` for hard words. Then read the script once as the learner: at every sentence, would you know why you're being told this?
