# SpeakClean — Presentation & Demo Script

**Total Speaking Time:** ~3.5 minutes (plus 60-second live/recorded demo)  
**Vibe:** Chill, conversational, confident — talk like you're showing a cool side project to friends in class, not reading a corporate pitch.

---

## Part 1: Slide-by-Slide Presentation Script (3–4 Minutes)

### Slide 1 — Title Slide (`~20 sec`)
> "Hey everyone! For my AI final project, I built **SpeakClean** — an AI voice polish and pronunciation coach.  
> The whole idea behind it is summed up in the tagline on screen: *'Say it out loud, no pressure.'* You record a quick 10-second voice clip in English or Mandarin, click one button, and get back what you said, a smoother way to phrase it, and just two quick pronunciation tips."

### Slide 2 — The Problem (`~35 sec`)
> "So why build this? If you've ever practiced speaking a second language — or even rehearsed a presentation out loud — you probably noticed two things.  
> First, most language apps feel super stiff and corporate. They're fine for flashcards, but they feel like taking a quiz instead of actually talking.  
> Second, even when your grammar is mostly right, you still wonder: *'Does this actually sound natural, or does it sound like I translated it word-for-word?'* And when you're practicing alone in your room, nobody is there to tell you which one or two tones or sounds slipped.  
> I wanted something way lower-pressure — something fast and encouraging that helps you tweak your speech in seconds."

### Slide 3 — The Solution (`~40 sec`)
> "That's what **SpeakClean** does, in four super simple steps.  
> First, you pick **English** or **Mandarin**, choose **Chill chat** or **Presentation polish**, and record a short clip right from your browser mic — or upload a file or click **Try sample** if you don't have a mic handy.  
> Second, instead of chaining a separate speech-to-text model to a chatbot, it sends your audio straight to a multimodal AI model, **Gemini 2.5 Flash**, which listens to the actual sound of your voice.  
> Third, it gives you a **Smooth version** — fixing clunky wording so it sounds natural, plus a **Hear smooth version** button using browser speech synthesis so you can listen and shadow it right away.  
> And fourth, it gives you **2 quick fixes** — just two specific words, tones, or stressed syllables to tweak next time, so you don't get overwhelmed by a wall of red marks."

### Slide 4 — Tech Stack & Architecture (`~45 sec`)
> "I kept the architecture intentionally small and modular — literally **four core files** — so it's easy to understand and maintain.  
> On the frontend, `app.py` uses **Python and Gradio**, which gives us browser microphone recording and audio upload right out of the box.  
> On the backend, `coach.py` sends the raw audio bytes directly to **Gemini 2.5 Flash** using a strict **Pydantic JSON schema** so the 3-part output always comes back cleanly formatted.  
> For security and privacy, we never hardcode API keys — keys live in a local `.env` file that's git-ignored, or in Hugging Face Secrets online. And every audio recording is read into memory and immediately deleted in a `finally` block, so zero voice clips pile up on disk."

### Slide 5 — Live Demo & Online Access (`~60 sec`)
> "I also wanted SpeakClean to work on *any* computer, not just my laptop. So we set it up to deploy for free on **Hugging Face Spaces**, and added a `--share` flag in Gradio for quick temporary public links.  
> Let me jump into a quick live demo right now — *[switch to Hugging Face Spaces tab, OR play your 60-second backup video if classroom Wi-Fi/mic acts up]*."

*(Run the 60-second demo below, then click to Slide 6.)*

### Slide 6 — Challenges & Lessons Learned (`~35 sec`)
> "A few real-world things surprised me while building this.  
> First, browsers actually block microphone access unless your site runs over HTTPS, and people often click submit with an empty clip — so we added file-size checks, friendly messages, HTTPS hosting, and an upload backup button.  
> Second, keeping API keys safe in a GitHub repo is huge, so we added a **Demo Mode fallback**: even if someone clones the repo without an API key, the app still runs cleanly with sample coaching instead of crashing.  
> And third, using structured JSON output from Gemini completely solved the problem of the AI rambling or breaking our UI layout."

### Slide 7 — Future Ideas & Wrap-Up (`~25 sec`)
> "If I keep building SpeakClean after this class, there are three things I'd love to add: **guided daily prompts** so you always have a quick 10-second topic to practice, **more languages** like Japanese or Spanish using the same modular prompt design, and a lightweight local watchlist of your own tricky words.  
> That's **SpeakClean** — thanks for listening! If anyone wants to test a quick sentence up here or ask a question, I'd love to hear it."

---

## Part 2: 60-Second Live Demo Video Script (Backup Recording Guide)

Record this once on your laptop (using OBS, Windows Snipping Tool screen recorder, or Loom) so you have a stress-free backup if the classroom mic or Wi-Fi drops!

| Time | What to Click / Do on Screen | What to Say (Voiceover / Into Mic) | What to Point Out |
| :--- | :--- | :--- | :--- |
| **0:00 – 0:10** | Show the open SpeakClean app (Hugging Face Spaces URL or `localhost:7860`). | *"Here's SpeakClean running in the browser. Super clean layout — just pick a language and record."* | Point to the header (*"Say it out loud, no pressure"*) and the **Ready!** status badge. |
| **0:10 – 0:25** | Keep **English** selected. Click the **Record** microphone button and speak clearly for ~6–8 seconds, then click **Stop**. | *(Speak into mic with one tiny intentional slip so the AI has something fun to polish)*:<br>**"Yesterday I go to the library for study my AI project, and it was very interesting to build."** | Show the waveform appearing in the audio box — also briefly hover over the **Upload** icon to mention the no-mic backup. |
| **0:25 – 0:45** | Click **"Check my clip"**. Wait ~2–4 seconds for Gemini's response to populate the 3 boxes. | *"I hit Check my clip — it sends the audio straight to Gemini and immediately deletes the temp file."* | Slowly move your cursor down the 3 results:<br>1. **Here's what it heard** (exact raw transcript)<br>2. **Smooth version** (natural fix: *"went to the library to work on..."*)<br>3. **2 quick fixes** (specific word pronunciation tips). |
| **0:45 – 0:60** | *(Optional quick highlight)* Click **Mandarin (中文)** radio button (or show a quick 5-sec Mandarin clip like *"我今天去图书馆学习，但是我觉得很累。"* or mention Mandarin tone support). | *"It also supports Mandarin — giving pinyin and tone tips alongside smoother everyday phrasing. Fast, chill, and no recordings saved!"* | Point to the privacy footer note at the bottom, then wrap up smoothly. |

---

### Quick Day-Of Checklist (Before You Walk Up)
- [ ] Open your Hugging Face Spaces link in Chrome/Edge ahead of time so it's warm (not sleeping).
- [ ] Click **Allow** on the browser microphone permission pop-up before presenting.
- [ ] Keep one 5-second `.wav` or `.mp3` clip on your desktop/USB just in case the room PC has no mic.
- [ ] Keep your 60-second backup video open in another tab or VLC player — zero panic if Wi-Fi drops!
