# The summary, and proving nothing was missed

Two files work together: **points.json** is the list of everything the sources say, and **summary.html** becomes the PDF. `coverage.py` compares them with the script and the drawings.

## 1. Take the source apart (before writing the script)

Read every page, its picture as well as its text. Tables, arrows, graphs, footnotes and photo captions count. For a recording, go through the whole transcript. Write each separate fact as one point: if half of it could be true and the other half false, it is two points.

```json
{"sources": [
   {"id": "S1", "name": "Lecture 6 slides", "kind": "user file", "pages": 42, "empty_pages": {"1": "title", "42": "thank you"}},
   {"id": "S2", "name": "NASA, Bernoulli and Newton", "kind": "web", "year": "2022"}],
 "points": [
   {"id": "P1", "source": "S1", "where": "p. 7", "point": "First pregnancy makes IgM, which cannot cross the placenta",
    "must": ["IgM", "cross"], "weight": "core", "video": "first", "summary": true},
   {"id": "P2", "source": "S1", "where": "p. 3-4", "point": "The antigen was named in 1937", "must": ["1937"], "weight": "aside", "video": "", "summary": true}],
 "conflicts": [
   {"about": "How long a dose lasts", "yours": "S1 p. 36: half-life 12 weeks", "other": "label: half-life about 31 days", "source": "S3", "must": ["31 days", "12 weeks"]}],
 "mnemonics": [
   {"word": "HELLP", "scene": "hellp", "again": "quiz2", "from": "S1 p. 20", "letters": [["H", "Hemolysis"], ["EL", "Elevated Liver enzymes"], ["LP", "Low Platelets"]]}],
 "own_numbers": [12]}
```

- **must**: the 1 to 3 words or numbers without which the point isn't really there. `"a|b"` accepts either. Matching is from the start of a word, so `antibod` also finds "antibodies". Choose words that prove the content, not filler.
- **weight**: `core` = the lesson fails without it (video and summary). `detail` = summary, and the video if there is room. `aside` = history and trivia.
- **video**: the scene name, or a list of names. **left_out**: a reason, only for things that are truly not content.
- **mnemonics**: see "Mnemonics" in teaching-rules.md. `letters` in the order of the word. For a sentence, `word` is the whole sentence and the letters are the first letters of its words. `scene` teaches it, `again` asks for it later after a pause. `from` is where it comes from: a page, a source, `"well known, checked in S3"` or `"made for this lesson"`. If a topic truly has no list worth one, write `"no_mnemonics": "the reason"`. coverage.py checks that every letter fits its item, and that the item is in the video and the summary.
- **own_numbers**: numbers from examples you made up.
- With no user source, the points come from your research: at least two good sources for every core point, and the outline of a textbook chapter or syllabus on the topic to see what a complete lesson contains.

Then ask of the list: what would an examiner ask that isn't here? What did the teacher repeat? Which steps of a process have no "why"?

## 2. Write summary.html

new_project.py puts the template in the folder. Keep its order, and delete what the lesson doesn't need:

1. Title, one sentence, 3 or 4 key numbers.
2. **In one minute**: the whole story in 3 to 5 sentences, as causes and effects.
3. One block per chapter, same names as in the video. Choose the form by the content: steps or conditions = table, 2 to 4 parallel things = cards, a calculation = the row of boxes, one line to remember = the dark bar.
4. Remember it: every mnemonic of the video, letter by letter, with its meaning. Say which ones you made yourself.
5. Easy to mix up: a table with the difference in each row.
6. The teacher's own points, marked with the star label, when there is a teacher.
7. Where the sources differ: yours, others, who and when. Say what to answer in an exam.
8. Test yourself: 6 to 12 questions that need an explanation, answers at the very end.
9. Sources.

Two or three pages. Short phrases, exact numbers, bold only for what to say in an exam. Every point with `"summary": true` must be there. If it won't fit, tighten words and use tables, don't drop points.

## 3. Check three ways

1. `python3 scripts/coverage.py` until it says every point is accounted for. It checks words, not meaning.
2. Go back to the source, not to your list. For each page ask one question from it, and answer using only the summary. What you can't answer is missing from points.json: add it.
3. Turn it around: take each number and claim in the summary and the script, and find it in a source. Coverage lists numbers it can't place.

Then `python3 scripts/summary.py` and look at each page picture: nothing cut, no heading alone at the bottom of a page, no nearly empty last page.
