# SpeakClean — Presentation & Demo Video Script

**Total Speaking Time:** ~3.5 minutes (including your 60-second embedded demo video on Slide 5)  
**Vibe:** Chill, conversational, confident — talk like you're showing a cool side project to friends in class, not reading a corporate pitch.

---

## Part 1: Slide-by-Slide Presentation Script (3–4 Minutes)

### Slide 1 — Title Slide (`~20 sec`)
> "Hey everyone! For my AI final project, I built **SpeakClean** — an AI voice polish and pronunciation coach.  
> The whole idea behind it is summed up right on screen: *'Say it out loud, no pressure.'* You record a quick 10-second voice clip in English or Mandarin, click one button, and get back what you said, a smoother way to phrase it, and just two quick pronunciation tips."

### Slide 2 — The Problem (`~35 sec`)
> "So why build this? If you've ever practiced speaking a second language — or rehearsed a class presentation out loud — you probably noticed two things.  
> First, most language apps feel super stiff and corporate. They're fine for flashcards, but they feel like taking a quiz instead of actually talking.  
> Second, even when your grammar is mostly right, you still wonder: *'Does this actually sound natural, or does it sound translated?'* And when you're practicing alone in your room, nobody is there to tell you which one or two tones or sounds slipped.  
> I wanted something lower-pressure — fast, chill, and encouraging."

### Slide 3 — The Solution (`~40 sec`)
> "That's what **SpeakClean** does in four simple steps.  
> First, you pick **English** or **Mandarin**, choose **Chill chat** or **Presentation polish**, and even hit **Need something to say?** if you want an instant 1-sentence starter prompt.  
> Second, you record from your mic — or drop an `.mp3` into the backup file box — and it sends the raw audio bytes straight to **Gemini 3.5 Flash Lite**, no separate speech-to-text server needed.  
> Third, you get a **Smooth version** that sounds like a real person, plus a **Hear smooth version** button powered by browser text-to-speech so you can listen and shadow it right away.  
> And fourth, you get **2 quick fixes** — just two specific words, tones, or sounds to tweak next try."

### Slide 4 — Tech Stack & Architecture (`~40 sec`)
> "I kept the code intentionally modular — literally **four core app files** — so every file has one clear job.  
> On the frontend, `app.py` uses **Python and Gradio** with both `gr.Audio` for live mic recording and a direct `gr.File` fallback uploader, plus built-in browser **Web Speech API** playback so we don't generate temp `.mp3` files.  
> On the backend, `coach.py` detects the audio MIME type from file magic bytes and calls **Gemini 3.5 Flash Lite** with a **Pydantic JSON schema** so the 3-part output always renders cleanly.  
> For privacy and security, keys live in a git-ignored `.env` file or Hugging Face Secrets, and every audio recording is deleted immediately inside a `finally:` block right after processing."

### Slide 5 — Demo Video Walkthrough (`~65 sec`)
> "Instead of gambling on classroom Wi-Fi and room mic permissions, I recorded a quick 60-second end-to-end walkthrough so you can see and hear SpeakClean working smoothly. Let's hit play!"

*(Click **Play** on the embedded `.mp4` video on Slide 5 — let the 60-second video play, or narrate lightly over it using the timing guide in Part 2 below.)*

> *(Right after the video finishes)*: "And it's also ready to host online for free on **Hugging Face Spaces** — plus there's a built-in **Try sample** button so anyone can test it even without a mic."

### Slide 6 — Challenges & Lessons Learned (`~40 sec`)
> "Testing this for real actually surfaced three super practical bugs we had to fix.  
> First, Gradio's audio box can reject `.mp3` uploads on machines without `ffmpeg`, and browsers block mics without HTTPS — so we added a direct `gr.File` backup uploader, magic-byte MIME detection, and HTTPS hosting.  
> Second, when we tested live, `gemini-2.5-flash` actually threw a `404` for new API keys — and at first our error handler hid that behind a blank dash! So we upgraded to `gemini-3.5-flash-lite` with an env override and made our `try/except` print exact sanitized errors directly in the UI.  
> And third, we synced our browser TTS language using Gradio state so switching the language radio never accidentally reads English text in a Mandarin voice."

### Slide 7 — Future Ideas & Wrap-Up (`~25 sec`)
> "If I keep building SpeakClean after this class, I'd love to add **before-and-after audio replay** so you can hear your clip side-by-side with the smooth version before it clears, **more languages** like Japanese or Spanish, and an optional local-only **word watchlist** of the words you trip over most.  
> That's **SpeakClean** — thanks for listening! Happy to answer any questions."

---

## Part 2: 60-Second Demo Video Recording Guide (Record Your `.mp4` Later)

When you're ready to record your demo video (using **Windows Snipping Tool** screen recorder, **OBS**, or **Loom** in **16:9 / 1080p `.mp4`**), follow this quick checklist — then drop the `.mp4` into the project folder and I'll embed it straight into Slide 5!

| Time | What to Click / Do on Screen | What to Say (Voiceover / Into Mic) | What to Point Out |
| :--- | :--- | :--- | :--- |
| **0:00 – 0:10** | Start with SpeakClean open (`http://127.0.0.1:7860` or your Hugging Face Space). Click **"Need something to say?"** once. | *"Here's SpeakClean running in the browser. You pick your language and vibe — and if you don't know what to say, there's an instant prompt button."* | Show the clean UI, **English + Chill chat** selected, and the **Ready!** badge. |
| **0:10 – 0:25** | Record a ~6–8 second clip on your mic **OR** drop a pre-recorded `.mp3`/`.wav` into the **Backup file upload** box. | *(Example clip with one small slip so the rewrite is super clear)*:<br>**"Yesterday I go to the library for study my AI project, and it was very interesting to make."** | Let the viewer see the clip loaded cleanly before clicking submit. |
| **0:25 – 0:42** | Click **"Check my clip"**. Wait ~2–3 seconds for Gemini 3.5 Flash Lite to fill all 3 sections. | *"One click sends the audio straight to Gemini 3.5 Flash Lite, deletes the temp recording right away, and gives back three clean parts."* | Move your mouse down:<br>1. **Here's what it heard** (raw transcript)<br>2. **Smooth version** (*"went to the library to work on..."*)<br>3. **2 quick fixes** (specific pronunciation tips). |
| **0:42 – 0:52** | Click **"Hear smooth version"** (make sure system audio is captured in your screen recording!). | *"Hit 'Hear smooth version' and browser TTS reads the polished sentence aloud so you can shadow the rhythm."* | Pause 3–4 seconds so the class hears the smooth TTS playback clearly! |
| **0:52 – 0:60** | Switch Language to **Mandarin (中文)** + Tone to **Presentation polish**, click **"Try sample (no mic)"** for a 3-second glimpse of Mandarin tones + pinyin tips. | *"It also supports Mandarin with pinyin and tone tips, plus Presentation polish mode. Chill, fast, and zero audio saved!"* | Hover briefly over the Mandarin tone tips & privacy footer, then end recording. |

---

### Quick Recording Tips (So the `.mp4` Looks Crisp on a Projector)
- Zoom your browser to **110%–125%** before recording so the text is easy to read from the back row.
- Record in **16:9** (standard laptop fullscreen) and save as **`.mp4`** — PowerPoint plays `.mp4` (H.264 + AAC) smoothly on both Windows and Mac.
- Check **"Record system audio"** in OBS/Snipping Tool so the **"Hear smooth version"** TTS audio comes through clearly in the video!
