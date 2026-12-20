# Deploying SpeakClean Online (Free & Shareable)

You have **two easy ways** to open SpeakClean on any computer (like a classroom projector PC) without exposing your `GEMINI_API_KEY`:

1. **Option A — Hugging Face Spaces (Recommended for Presentations):** Permanent free HTTPS link (`https://huggingface.co/spaces/<you>/speakclean`) that runs in the cloud even when your laptop is closed.
2. **Option B — Gradio Temporary Share Link (`share=True`):** 10-second public link (`https://xxxxx.gradio.live`) straight from your own laptop (stays active for 72 hours while your script is running).

---

## Option A: Deploy for Free on Hugging Face Spaces

### Step 1 — Create a New Space
1. Sign in (or create a free account) at [huggingface.co](https://huggingface.co).
2. Click **+ New** (top right) → **Space**.
3. Fill in the details:
   - **Space name:** `speakclean` (or any name you like)
   - **License:** `mit` (optional)
   - **Select the Space SDK:** Choose **Gradio**
   - **Space hardware:** **CPU basic (Free)**
   - **Visibility:** **Public** (so anyone with the link can test it)
4. Click **Create Space**.

### Step 2 — Add Your `GEMINI_API_KEY` as a Secret (Never in Code!)
1. Inside your new Space, click the **Settings** tab.
2. Scroll down to **Variables and secrets**.
3. Click **New secret**:
   - **Name:** `GEMINI_API_KEY`
   - **Value:** *(paste your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey))*
4. Click **Save**.

> **Why this matters:** Hugging Face injects `GEMINI_API_KEY` into your app's environment variables securely at runtime. Nobody viewing your repo or app can see your key. *(And if you skip this step, SpeakClean automatically runs in Demo Mode so the UI still works!)*

### Step 3 — Upload the Project Files
In your Space's **Files** tab, upload these 3 files from this repo (or connect/push via Git):
- `app.py`
- `coach.py`
- `requirements.txt`

> **Do NOT upload `.env`** — your key belongs only in Space Secrets!

### Step 4 — Wait ~1–2 Minutes & Test
1. Click the **App** tab — Hugging Face automatically installs `requirements.txt` and launches `app.py`.
2. Once the status badge turns **Running**, copy the Space URL (e.g., `https://huggingface.co/spaces/<your-username>/speakclean`).
3. Open it in Chrome/Edge on any computer, allow microphone access (HTTPS is already built-in on Spaces!), and test a short clip.

---

## Option B: Instant Temporary Public Link from Your Laptop (`share=True`)

Great for quick testing or sharing right before class without deploying:

1. Make sure your `.env` file has your key (copy `.env.example` → `.env` and fill in `GEMINI_API_KEY`).
2. Run SpeakClean with the `--share` flag:
   ```bash
   python app.py --share
   ```
   *(Or set `GRADIO_SHARE=true` inside your `.env` file and run `python app.py`.)*
3. Look in your terminal for the line:
   ```text
   Running on public URL: https://xxxxxxxxxxxx.gradio.live
   ```
4. Open that HTTPS link on the classroom computer — your browser will allow mic recording because the Gradio share link uses HTTPS.

> **Heads-up:** Keep your laptop awake and the terminal open while using the temporary `.gradio.live` link. For a stress-free presentation, **Option A (Hugging Face Spaces)** is the safest bet!

---

## Quick Presentation Backup Tip
Browser mics sometimes get blocked on locked-down classroom PCs. Because SpeakClean includes **Upload Audio** right next to the mic button, keep one short `.wav` or `.mp3` sample clip on a USB drive (or Google Drive) so you can still run a live AI demo even if the classroom computer has no microphone!
