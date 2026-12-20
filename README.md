---
title: SpeakClean
emoji: 🎙️
colorFrom: teal
colorTo: amber
sdk: gradio
sdk_version: 5.25.0
app_file: app.py
pinned: false
---

# SpeakClean — AI Voice Polish & Pronunciation Coach

> *"Say it out loud, no pressure."*

**SpeakClean** is a chill, low-pressure speaking practice app built for my AI final project. Pick **English** or **Mandarin (中文)**, record a short voice clip (or upload an audio file), and get back a clean 3-part result in one click:

1. **Here's what it heard** — an honest raw transcript of what you actually said
2. **Smooth version** — a more natural rewrite (*Chill chat* or *Presentation polish*) with one-click copy and browser **Hear smooth version** playback
3. **2 quick fixes** — just two specific words, tones, or sounds to tweak next time

No stiff textbook quizzes, no walls of red corrections, and no permanent recordings cluttering your computer.

---

## Quickstart (3 Commands)

```bash
pip install -r requirements.txt
cp .env.example .env      # add your GEMINI_API_KEY (or skip to run in Demo Mode!)
python app.py
```

*(On Windows PowerShell, use `copy .env.example .env`. Want a temporary public link for another computer? Run `python app.py --share`.)*

- **No API key yet?** No problem — SpeakClean automatically launches in **Demo Mode** (and includes a one-click **Try sample (no mic)** button) so you can preview the full UI right away.

---

## Project Layout (Kept Simple on Purpose)

```text
voice/
├── app.py                        # Gradio UI, static prompts, browser TTS, temp-file cleanup
├── coach.py                      # Gemini 3.5 Flash Lite multimodal audio call + Demo Mode fallback
├── requirements.txt              # Minimal dependencies (gradio, google-genai, python-dotenv, pydantic)
├── .env.example                  # Safe env template (real .env is git-ignored)
├── DEPLOY.md                     # Free Hugging Face Spaces + Gradio --share guide
├── PRESENTATION_SCRIPT.md        # 3–4 min presentation script + 60-sec backup demo guide
└── SpeakClean_Presentation.pptx  # 7-slide project deck
```

---

## Privacy & Key Safety

- **Zero saved recordings:** Uploaded or recorded clips are read into memory, sent to Gemini as inline bytes, deleted immediately inside a `finally:` block, and cleared from the browser recorder widget right after.
- **Zero hardcoded keys:** `.env` and audio extensions are blocked in `.gitignore`. When deploying online to Hugging Face Spaces, `GEMINI_API_KEY` is stored strictly in **Space Secrets**.

---

## Deployment & Presentation Docs

- **Put it online for free:** See [DEPLOY.md](DEPLOY.md) for Hugging Face Spaces setup (including how to add `GEMINI_API_KEY` as a Secret) and temporary Gradio `--share` links.
- **Presenting the project:** See [PRESENTATION_SCRIPT.md](PRESENTATION_SCRIPT.md) and [SpeakClean_Presentation.pptx](SpeakClean_Presentation.pptx) for the slide-by-slide walkthrough and 60-second backup demo script.
