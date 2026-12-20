"""
SpeakClean: AI Voice Polish & Pronunciation Coach

A chill, low-pressure Gradio app for practicing English or Mandarin out loud.
Supports local mic recording, audio file upload backup, static practice prompts,
browser TTS playback synced to result language, tone toggle, one-click demo sample,
temporary public sharing (`share=True`), and free hosting on Hugging Face Spaces.
"""

from __future__ import annotations

import argparse
import os
import random

import gradio as gr

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(*_args, **_kwargs) -> bool:
        return False

from coach import (
    TONE_CHILL,
    TONE_CHOICES,
    analyze_audio,
    get_demo_result,
    guess_mime_type,
    has_live_api_key,
)

load_dotenv()

MAX_AUDIO_BYTES = 15 * 1024 * 1024  # 15 MB (~several minutes of voice audio)
MIN_AUDIO_BYTES = 100

# Pure static practice prompts — zero API calls, instant inspiration during live demos.
PRACTICE_PROMPTS: dict[str, list[str]] = {
    "English": [
        "Explain your favorite app or game in one quick sentence.",
        "Tell a friend what you did yesterday after class.",
        "Pitch your weekend plan in 10 seconds — no overthinking.",
        "Describe the best meal you ate this week and why it slapped.",
        "Introduce your final project like you're explaining it to a roommate.",
    ],
    "Mandarin (中文)": [
        "用一句话介绍你最喜欢吃的一道菜。(Describe your favorite dish in one sentence.)",
        "说说你昨天放学以后做了什么。(Say what you did after class yesterday.)",
        "用十秒钟推荐一部你最近看过的电影或剧。(Recommend a movie or show in 10 seconds.)",
        "聊聊你这个周末最想做什么放松一下。(Share how you want to unwind this weekend.)",
        "像跟朋友聊天一样，介绍一下你的AI项目。(Introduce your AI project like chatting with a friend.)",
    ],
}

CUSTOM_CSS = """
.speakclean-wrap { max-width: 780px; margin: 0 auto; }
.speakclean-hero {
    text-align: center;
    padding: 18px 16px 8px;
}
.speakclean-hero h1 {
    font-size: 2rem;
    margin-bottom: 6px;
}
.speakclean-hero p {
    font-size: 1.02rem;
    opacity: 0.85;
    margin: 0;
}
.status-box {
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 0.95rem;
}
.prompt-box {
    border-radius: 10px;
    padding: 8px 12px;
    font-size: 0.94rem;
}
"""

# Client-side Web Speech API playback (zero deps, zero temp files on disk).
# Reads `resultLanguage` (synced to the text on screen, not the radio widget),
# handles async voice loading in Chrome/Edge, missing zh-CN voices, and rapid clicks.
SPEAK_SMOOTH_JS = """
(smoothText, resultLanguage) => {
    const text = (smoothText || "").trim();
    const langLabel = resultLanguage || "English";
    if (!text || text === "—" || text.startsWith("[Error]") || text.startsWith("Could not ")) {
        return [
            "**Audio tip:** Run a clip (or click *Try sample*) first so there's a smooth version to play!",
            langLabel,
        ];
    }
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
        return [
            "**Audio tip:** This browser doesn't support built-in speech playback — try Chrome or Edge.",
            langLabel,
        ];
    }
    try {
        const synth = window.speechSynthesis;
        // Cancel any in-progress speech so rapid clicks never overlap or queue up.
        synth.cancel();

        const isMandarin = langLabel.toLowerCase().includes("mandarin");
        const targetLang = isMandarin ? "zh-CN" : "en-US";
        const langPrefix = isMandarin ? "zh" : "en";

        const pickVoice = (voiceList) => {
            if (!voiceList || !voiceList.length) return null;
            return (
                voiceList.find((v) => v.lang && v.lang.toLowerCase() === targetLang.toLowerCase()) ||
                voiceList.find((v) => v.lang && v.lang.toLowerCase().startsWith(langPrefix)) ||
                null
            );
        };

        const speakNow = (voiceList) => {
            const utter = new SpeechSynthesisUtterance(text);
            utter.lang = targetLang;
            utter.rate = 0.96;
            const match = pickVoice(voiceList);
            if (match) {
                utter.voice = match;
            }
            utter.onerror = () => {};
            synth.speak(utter);
            return match;
        };

        const voices = typeof synth.getVoices === "function" ? synth.getVoices() : [];
        if (voices.length > 0) {
            const match = speakNow(voices);
            if (!match && isMandarin) {
                return [
                    "**Playing smooth version:** Note — this browser doesn't have a Mandarin (`zh-CN`) voice installed, so playback may sound off or silent.",
                    langLabel,
                ];
            }
            return [
                `**Playing smooth version** (${targetLang}) — click again anytime to replay.`,
                langLabel,
            ];
        }

        // Voices may load asynchronously on the first call in Chrome/Edge.
        // Wait once for `voiceschanged` with a 350ms fallback so playback never hangs.
        let spoken = false;
        const fireOnce = () => {
            if (spoken) return;
            spoken = true;
            try {
                speakNow(typeof synth.getVoices === "function" ? synth.getVoices() : []);
            } catch (_e) {}
        };
        if (typeof synth.addEventListener === "function") {
            synth.addEventListener("voiceschanged", fireOnce, { once: true });
        }
        setTimeout(fireOnce, 350);
        return [
            `**Playing smooth version** (${targetLang}) — loading browser voice...`,
            langLabel,
        ];
    } catch (_err) {
        return [
            "**Audio tip:** Couldn't start browser speech playback on this device.",
            langLabel,
        ];
    }
}
"""

STOP_TTS_JS = """
(_smoothText, resultLanguage) => {
    try {
        if (typeof window !== "undefined" && "speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }
    } catch (_err) {}
    return ["**Playback stopped.**", resultLanguage || "English"];
}
"""


def _format_tips(tips: list[str]) -> str:
    """Format the 2 quick pronunciation fixes as a clean markdown list."""
    bullets = "\n\n".join(f"**{idx}.** {tip}" for idx, tip in enumerate(tips, start=1))
    return f"### 2 quick fixes\n\n{bullets}"


def _initial_status_markdown() -> str:
    if has_live_api_key():
        return "**Ready!** Gemini API key detected — hit record whenever you're set (or click *Try sample*)."
    return (
        "**Demo Mode active** (no `GEMINI_API_KEY` found yet). "
        "Click *Try sample (no mic)* or record a clip to preview sample coaching, or drop your key into `.env` to go live."
    )


def _safe_cleanup(filepath: str | None) -> None:
    """Remove temporary Gradio audio files so nothing stays saved on disk."""
    if not filepath:
        return
    try:
        if os.path.isfile(filepath):
            os.remove(filepath)
    except OSError:
        # Don't crash the UI if the OS is still releasing the temp handle.
        pass


def _echo_tts_status(status_msg: str, _result_language: str) -> str:
    """Receive client-side TTS status text from JS and display it in the status banner."""
    return status_msg


def pick_practice_prompt(language: str, last_prompt: str = "") -> tuple[str, str]:
    """
    Pick a random static speaking prompt for the selected language (zero API calls).
    Avoids repeating the exact same prompt back-to-back.
    """
    pool = PRACTICE_PROMPTS.get(language, PRACTICE_PROMPTS["English"])
    candidates = [p for p in pool if p != last_prompt] or pool
    chosen = random.choice(candidates)
    return f"**Try saying:** {chosen}", chosen


def run_demo_sample(language: str, tone: str) -> tuple[str, str, str, str, str, str]:
    """
    Populate the 3-part UI with a matching Demo Mode sample and sync result language state.
    Makes ZERO API calls so it works cleanly with no mic and no API key.
    """
    result = get_demo_result(language=language, tone=tone)
    status_md = f"**Sample Preview:** {result.status_note}"
    return (
        status_md,
        result.transcript,
        result.smoother_phrasing,
        _format_tips(result.pronunciation_tips),
        language,
        language,
    )


def _extract_filepath(raw_input) -> str | None:
    """Safely extract a file path from Gradio Audio/File inputs (str, PathLike, or dict)."""
    if not raw_input:
        return None
    if isinstance(raw_input, (str, os.PathLike)):
        path_str = os.fspath(raw_input).strip()
        return path_str or None
    if isinstance(raw_input, dict):
        for key in ("path", "name"):
            val = raw_input.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def coach_clip(
    audio_input_val,
    backup_file_val,
    language: str,
    tone: str = TONE_CHILL,
):
    """
    Read temp audio bytes from either gr.Audio or the fallback gr.File uploader,
    call the Gemini coach, delete temp files in `finally:`, clear both upload widgets
    via `gr.update(value=None)`, and surface exact errors directly in the UI instead
    of leaving blank / '—' boxes.
    """
    primary_path = _extract_filepath(audio_input_val)
    backup_path = _extract_filepath(backup_file_val)
    chosen_path = primary_path or backup_path

    if not chosen_path:
        return (
            "No audio yet — record a quick clip, drop an audio file above, or click *Try sample*.",
            gr.update(),
            gr.update(),
            gr.update(),
            gr.update(),
            gr.update(),
            gr.update(),
            gr.update(),
        )

    file_label = os.path.basename(chosen_path) or "clip"
    file_size = 0
    mime_type = "unknown"

    try:
        if not os.path.isfile(chosen_path):
            return (
                f"**Error:** Could not find `{file_label}` on disk (it may have already been cleared for privacy — try uploading or recording again).",
                f"[Error] File not found: {file_label}",
                "Could not read clip — please record or upload a fresh audio file.",
                "### Troubleshooting\n\n- Record a fresh clip or drop your `.mp3`/`.wav` file into the **Backup audio file upload** box.",
                gr.update(value=None),
                gr.update(value=None),
                gr.update(),
                gr.update(),
            )

        file_size = os.path.getsize(chosen_path)
        if file_size < MIN_AUDIO_BYTES:
            return (
                f"**Error:** `{file_label}` looks empty ({file_size} bytes) — make sure your mic is allowed or the file isn't empty.",
                f"[Error] Audio clip too small ({file_size} bytes).",
                "Could not analyze an empty clip — try speaking for 2–3 seconds or picking a non-empty file.",
                "### Troubleshooting\n\n- Check browser microphone permissions.\n- Or drop a `.mp3` / `.wav` clip into the **Backup audio file upload** box.",
                gr.update(value=None),
                gr.update(value=None),
                gr.update(),
                gr.update(),
            )

        if file_size > MAX_AUDIO_BYTES:
            size_mb = file_size / (1024 * 1024)
            return (
                f"**Error:** `{file_label}` is too large ({size_mb:.1f} MB > 15 MB limit). Keep clips under ~1–2 minutes!",
                f"[Error] Audio file too large ({size_mb:.1f} MB).",
                "Could not analyze oversized file — trim the clip under 15 MB and try again.",
                "### Troubleshooting\n\n- Short 10–60 second clips work fastest and best.",
                gr.update(value=None),
                gr.update(value=None),
                gr.update(),
                gr.update(),
            )

        with open(chosen_path, "rb") as audio_file:
            audio_bytes = audio_file.read()

        mime_type = guess_mime_type(chosen_path, audio_bytes=audio_bytes)
        result = analyze_audio(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            language=language,
            tone=tone,
        )

        size_kb = file_size / 1024
        if result.is_error:
            status_md = (
                f"**Error (`{file_label}`, {size_kb:.1f} KB, `{mime_type}`):** {result.status_note}"
            )
            return (
                status_md,
                result.transcript,
                result.smoother_phrasing,
                f"### Error details\n\n- **Exact error:** `{result.error_detail}`\n- **Detected file:** `{file_label}` ({size_kb:.1f} KB, `{mime_type}`)\n- If `gr.Audio` rejected your `.mp3`, try the **Backup audio file upload** box right below it.",
                gr.update(value=None),
                gr.update(value=None),
                gr.update(),
                gr.update(),
            )

        badge = "Demo Mode" if result.is_demo else "Done"
        status_md = f"**{badge} (`{file_label}`, `{mime_type}`):** {result.status_note}"
        return (
            status_md,
            result.transcript,
            result.smoother_phrasing,
            _format_tips(result.pronunciation_tips),
            gr.update(value=None),
            gr.update(value=None),
            language,
            language,
        )
    except Exception as exc:
        exact_err = f"{type(exc).__name__}: {exc}"
        return (
            f"**Error running clip (`{file_label}`, `{mime_type}`):** `{exact_err}`",
            f"[Error] {exact_err}",
            "Could not process this audio clip — see the exact error above.",
            f"### Error details\n\n- **Exact error:** `{exact_err}`\n- Try uploading your `.mp3`/`.wav` file in the **Backup audio file upload** box below, or click **Try sample (no mic)**.",
            gr.update(value=None),
            gr.update(value=None),
            gr.update(),
            gr.update(),
        )
    finally:
        # Always remove temporary recordings before returning so zero audio stays on disk.
        _safe_cleanup(primary_path)
        if backup_path and backup_path != primary_path:
            _safe_cleanup(backup_path)


def build_app() -> gr.Blocks:
    """Create and return the SpeakClean Gradio interface."""
    theme = gr.themes.Soft(
        primary_hue="teal",
        secondary_hue="amber",
        neutral_hue="slate",
    )

    with gr.Blocks(
        title="SpeakClean — AI Voice Polish & Pronunciation Coach",
        theme=theme,
        css=CUSTOM_CSS,
    ) as demo:
        # Authoritative session state for the language of the smooth text currently on screen
        # + hidden mirror so client-side Web Speech JS can read it synchronously on click.
        last_result_lang_state = gr.State("English")
        last_result_lang_client = gr.Textbox(value="English", visible=False)
        last_prompt_state = gr.State("")

        with gr.Column(elem_classes=["speakclean-wrap"]):
            gr.HTML(
                """
                <div class="speakclean-hero">
                    <h1>SpeakClean</h1>
                    <p>Say it out loud, no pressure. Get a cleaner version + 2 quick pronunciation fixes.</p>
                </div>
                """
            )

            status_banner = gr.Markdown(
                value=_initial_status_markdown(),
                elem_classes=["status-box"],
            )

            with gr.Row():
                language_picker = gr.Radio(
                    choices=["English", "Mandarin (中文)"],
                    value="English",
                    label="Language",
                )
                tone_picker = gr.Radio(
                    choices=TONE_CHOICES,
                    value=TONE_CHILL,
                    label="Vibe / Tone",
                )

            with gr.Row():
                prompt_btn = gr.Button("Need something to say?", variant="secondary", size="sm", scale=1)
                prompt_display = gr.Markdown(
                    value="*Click **Need something to say?** for a quick 1-sentence speaking starter.*",
                    elem_classes=["prompt-box"],
                )

            audio_input = gr.Audio(
                sources=["microphone", "upload"],
                type="filepath",
                label="Record a short clip (or drop an audio file here)",
            )

            backup_file = gr.File(
                label="Backup file upload (.mp3, .wav, .m4a, .ogg, .webm — use this if the audio box above rejects a file)",
                file_types=[".mp3", ".wav", ".m4a", ".ogg", ".webm", ".flac", ".aac"],
                type="filepath",
            )

            with gr.Row():
                submit_btn = gr.Button("Check my clip", variant="primary", size="lg", scale=3)
                sample_btn = gr.Button("Try sample (no mic)", variant="secondary", size="lg", scale=2)

            with gr.Group():
                transcript_out = gr.Textbox(
                    label="Here's what it heard",
                    placeholder="Your raw transcript will show up here...",
                    lines=3,
                    interactive=False,
                )
                smooth_out = gr.Textbox(
                    label="Smooth version",
                    placeholder="A more natural, relaxed way to say it...",
                    lines=3,
                    interactive=False,
                    show_copy_button=True,
                )
                with gr.Row():
                    speak_btn = gr.Button("Hear smooth version", variant="secondary", size="sm", scale=3)
                    stop_btn = gr.Button("Stop", variant="secondary", size="sm", scale=1)

                tips_out = gr.Markdown(
                    value="### 2 quick fixes\n\n*Your 2 quick pronunciation tips will pop up here after you run a clip.*"
                )

            gr.Markdown(
                "<sub>Privacy note: clips are processed in memory, deleted right after, and cleared from the recorder — nothing is saved in this folder.</sub>"
            )

            prompt_btn.click(
                fn=pick_practice_prompt,
                inputs=[language_picker, last_prompt_state],
                outputs=[prompt_display, last_prompt_state],
            )

            submit_btn.click(
                fn=coach_clip,
                inputs=[audio_input, backup_file, language_picker, tone_picker],
                outputs=[
                    status_banner,
                    transcript_out,
                    smooth_out,
                    tips_out,
                    audio_input,
                    backup_file,
                    last_result_lang_state,
                    last_result_lang_client,
                ],
            )

            sample_btn.click(
                fn=run_demo_sample,
                inputs=[language_picker, tone_picker],
                outputs=[
                    status_banner,
                    transcript_out,
                    smooth_out,
                    tips_out,
                    last_result_lang_state,
                    last_result_lang_client,
                ],
            )

            speak_btn.click(
                fn=_echo_tts_status,
                inputs=[smooth_out, last_result_lang_client],
                outputs=[status_banner],
                js=SPEAK_SMOOTH_JS,
            )

            stop_btn.click(
                fn=_echo_tts_status,
                inputs=[smooth_out, last_result_lang_client],
                outputs=[status_banner],
                js=STOP_TTS_JS,
            )

    return demo


def _should_share(cli_share: bool) -> bool:
    """
    Determine whether Gradio should spin up a temporary public *.gradio.live link.
    - Enabled via `--share` CLI flag or `GRADIO_SHARE=true` in `.env`.
    - Defaults to False on Hugging Face Spaces (Spaces already gives you a permanent public URL).
    """
    if cli_share:
        return True
    if os.getenv("SPACE_ID"):
        return False
    return os.getenv("GRADIO_SHARE", "false").strip().lower() in {"1", "true", "yes", "on"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run SpeakClean locally or with a public share link.")
    parser.add_argument(
        "--share",
        action="store_true",
        help="Generate a temporary public Gradio share link (great for live demos on another computer).",
    )
    return parser.parse_args()


# Exposed at module level so Hugging Face Spaces can discover `demo` cleanly if needed.
demo = build_app()

if __name__ == "__main__":
    args = parse_args()
    use_share = _should_share(args.share)
    demo.launch(share=use_share)
