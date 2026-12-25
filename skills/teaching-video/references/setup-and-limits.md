# Setup, limits and fallbacks

## What the skill needs

Code execution, and a network setting that allows package downloads (PyPI and npm). In the Claude app both are in **Settings > Capabilities**: "Code execution and file creation" on, and "Allow network egress" on. The usual setting for personal and Team plans is enough. Enterprise plans may have it off, and then an owner has to allow package managers.

The scripts are written for Linux, which is what Claude (chat and Cowork) and ChatGPT use when they run code. On a person's own Windows computer, run them inside WSL (Ubuntu). In ChatGPT, packages come through ChatGPT's own mirror, and setup.py finds it by itself.

`scripts/setup.py` fetches, once per computer, about 350 MB in all:

| What | From | Licence |
|---|---|---|
| Kokoro voice (English, and usable Spanish, French, Italian, Portuguese, Hindi) | npm copy of the official file, checked by SHA-256; Hugging Face as second source | Apache-2.0 |
| Supertonic 3 voice (Arabic and 30 languages), with `--arabic` | npm copy of the sherpa-onnx release, checked by SHA-256 | OpenRAIL-M: free, commercial use too, no harmful or deceptive use |
| skia-python, onnxruntime, onnx, uharfbuzz, kokoro-onnx, espeakng-loader, phonemizer, sherpa-onnx, weasyprint | PyPI | open source |
| Pictures, only when used (art.py) | npm, Iconify copies of Fluent Emoji, Noto, Health Icons, Tabler, Phosphor | MIT or Apache-2.0 |

Fonts are inside the skill (SIL Open Font License, see assets/fonts/LICENSES.txt). Nothing costs money and nothing is uploaded.

## If something is not available

Say in one or two plain sentences what is missing, then take the first option that works:

1. **Network off or blocked:** in Claude, ask the user to turn on "Allow network egress" (also called "Use the internet while making files") in Settings > Capabilities and start a new chat. That is the real fix. In ChatGPT there may be no such switch: say plainly that this chat can't download the voice, and offer the next options.
2. **Voice can't be downloaded, libraries can:** offer the eSpeak voice (`"engine": "espeak"` in project.json). It sounds robotic, so ask before using it. Or make a captioned video without sound (`"engine": "silent"`), which the user can read or record over.
3. **Drawing engine can't start:** make the summary PDF and the script, and explain that the video needs the network setting. Don't pretend with a slideshow of screenshots.
4. **No PDF maker:** summary.py saves a web page. Or build the PDF with whatever PDF skill is available.

## Time and long commands

A tool call may be cut off after a few minutes, and a paused computer can lose background work. So:
- `narrate.py` and `render.py video` take `--budget SECONDS`. They stop cleanly, keep what is done, and go on when you run the same command again. Start with 200. If calls are cut off earlier, use 90.
- Only changed sentences and scenes are redone, so fixes are quick.
- Rough speed on 4 cores: for a 15-minute video, voice about 3 minutes and pictures about 4 to 8 minutes. With 1 core, up to 4 times as long. If render.py predicts more than 25 minutes, set `"fps": 24` in project.json. Keep 1920 x 1080: people notice a soft picture at once.
- Tell the user it takes a while before you start the voice, and keep them posted in one line per stage.

## Files

- The main video is full quality and has no size limit: expect roughly 5 to 10 MB per minute. Each scene is compressed once, at `"crf": 16` (project.json; lower is sharper), and finish.py joins the scenes without compressing again.
- Some apps refuse files over about 30 MB. Keep one HD file all the same: put it where the user can open it and say so. Never split the video into parts, and never blur it to make it fit.
- Copy the results to the folder the app shows to the user (in the Claude app `/mnt/user-data/outputs`): `finish.py --out /mnt/user-data/outputs`. In ChatGPT it is `/mnt/data`, and each file needs a download link in the answer.
- The working folder disappears with the chat. If the user may want changes later, offer a zip of it without `build/`.

## Known limits

- You can't hear the voice. `--sounds` shows how English words will be said, but tone and Arabic pronunciation need the user's ears. Say so.
- The Arabic voice is clear Modern Standard Arabic. A speech recogniser understood about 95% of the words in short tests. Dialect, English words inside Arabic, and unmarked look-alike words are weaker.
- YouTube links often don't open from here. Use the transcript if a tool gives it, otherwise ask the user to paste it (on YouTube: Show transcript). Never describe a video you couldn't open.
- Drawings are diagrams. No photos of real patients or people, and nobody's lecture slides copied as pictures: redraw them.
