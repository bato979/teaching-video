# Teaching Video

**Turn any topic, lecture or PDF into an animated HD teaching video, inside Claude or ChatGPT.** Free, with a natural voice. No video editing.

[English](#english) · [العربية](#العربية)

[![Watch the how-to video](https://raw.githubusercontent.com/bato979/teaching-video/media/poster.jpg)](https://github.com/bato979/teaching-video/blob/media/how-to.mp4)

**[Watch how to install and use it](https://github.com/bato979/teaching-video/blob/media/how-to.mp4)** (under 3 minutes, English with captions), or [download the video](https://github.com/bato979/teaching-video/releases/latest/download/how-to-video.mp4). The screens in it are simplified, so yours may look a little different.

## English

### What you get

- **One HD video** (1080p) with drawings that move as the voice explains, captions and chapters
- **A summary PDF** of 2 to 3 pages, checked point by point against your source
- **Teaching that sticks:** a story, thinking pauses, exam questions, and mnemonics that are asked again later
- English, Arabic and other languages

### Download

**[Download teaching-video.zip](https://github.com/bato979/teaching-video/releases/latest/download/teaching-video.zip)**. Keep it zipped. The same file works for both apps.

### Install in Claude

Works on Free, Pro, Max, Ultra and Team plans, and on Enterprise if your organization allows it.

1. Open **Settings > Capabilities**. Turn on **Code execution and file creation** (also called **Create and edit files**) and **Allow network egress** (also called **Use the internet while making files**).
2. Open [claude.ai/plugins](https://claude.ai/plugins), choose **Add**, then **Upload plugin**, and pick the ZIP.
3. Start a new chat and ask for a video.

If your sidebar shows **Customize**: open it, choose **Plugins**, then add the file there.

<details>
<summary>Install from GitHub instead, to get updates</summary>

- **Claude app:** on the plugins page choose **Add > Add marketplace** and enter `bato979/teaching-video`.
- **Claude Code:**

  ```
  /plugin marketplace add bato979/teaching-video
  /plugin install teaching-video@bato979-teaching-video
  ```
</details>

### Install in ChatGPT

The upload option depends on your plan and workspace, so you may not see it.

1. Open [chatgpt.com/plugins](https://chatgpt.com/plugins) in a browser.
2. Choose **Add ZIP file** and pick the ZIP. On a work or school account, an admin may have to allow uploads.
3. Start a new chat, type `@`, choose **Teaching Video**, and ask for a video.

The skill was built and tested with Claude. It follows OpenAI's published plugin format, but it has **not been tested inside ChatGPT yet**. If you try it, please [tell us how it went](https://github.com/bato979/teaching-video/issues).

### Use it

Attach a file or name a topic, and say how long:

- "Make me a 5 minute video that explains how vaccines work."
- "Turn this lecture into a video under 15 minutes, for my exam." (attach the PDF or slides)
- "Explain inflation to a 12 year old, in a video."
- "سوّ لي فيديو يشرح دورة الماء في ٤ دقائق"

It takes a while, especially for a long lecture, and a long video can reach the usage limit of a free plan. Afterwards you can say "make the ending shorter" or "that word sounds wrong", and only that part is made again.

### Good to know

- **Check important facts.** It is a study aid. In health, law and money, your teacher and local guidelines come first.
- **YouTube links** often can't be opened. Paste the transcript instead.
- **Privacy:** the video is made in the app's own workspace. The first run downloads the voice and drawing tools (about 350 MB). The skill's scripts don't upload your files anywhere.
- **On your own computer** the scripts need Linux. On Windows use WSL.

## العربية

<div dir="rtl">

**حوّل أي موضوع أو محاضرة أو ملف PDF إلى فيديو تعليمي متحرك بجودة HD، داخل Claude أو ChatGPT.** مجاني، وبصوت طبيعي، وبدون مونتاج.

### وش يعطيك

- فيديو واحد واضح (1080p) برسوم تتحرك مع الشرح، وترجمة مكتوبة، وفصول
- ملخص PDF من صفحتين إلى ثلاث، يُراجع نقطة نقطة مع مصدرك
- وقفات تفكير، وأسئلة اختبار، وطرق حفظ (mnemonics) يرجع يسألك عنها

### فيديو الشرح

**[شاهد طريقة التركيب والاستخدام](https://github.com/bato979/teaching-video/blob/media/how-to.mp4)** (أقل من ٣ دقائق، بالإنجليزي مع ترجمة مكتوبة بالإنجليزي).

### التحميل

**[حمّل teaching-video.zip](https://github.com/bato979/teaching-video/releases/latest/download/teaching-video.zip)** ولا تفك الضغط. نفس الملف للتطبيقين.

### التركيب في Claude

1. افتح **Settings** ثم **Capabilities**، وفعّل **Code execution and file creation** و **Allow network egress**.
2. افتح [claude.ai/plugins](https://claude.ai/plugins)، اضغط **Add** ثم **Upload plugin**، واختر الملف.
3. ابدأ محادثة جديدة واطلب الفيديو.

### التركيب في ChatGPT

خيار الرفع يعتمد على خطتك، فممكن ما يظهر لك.

1. افتح [chatgpt.com/plugins](https://chatgpt.com/plugins) من المتصفح.
2. اضغط **Add ZIP file** واختر الملف.
3. ابدأ محادثة جديدة، اكتب `@` واختر **Teaching Video**، واطلب الفيديو.

المهارة مبنية ومجرّبة على Claude، و**ما جُرّبت داخل ChatGPT إلى الآن**. إذا جربتها [قل لنا كيف كانت](https://github.com/bato979/teaching-video/issues).

### الاستخدام

أرفق ملفك أو اكتب الموضوع، وحدد المدة:

- "سوّ لي فيديو يشرح دورة الماء في ٤ دقائق"
- "حوّل هذي المحاضرة إلى فيديو أقل من ١٥ دقيقة، عندي اختبار"

الفيديو يساعدك على المذاكرة، لكن راجع المعلومات المهمة مع مصدرك أو أستاذك.

</div>

## License

[CC BY-NC 4.0](LICENSE): use it, change it and share it with credit, not for commercial use. Fonts, icons and voices keep their own open licenses, listed in [LICENSE](LICENSE).
