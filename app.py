"""
SpeakClean: AI Voice Polish & Pronunciation Coach

A chill, low-pressure Gradio app for practicing English or Mandarin out loud.
Supports local mic recording, audio file upload backup, browser TTS playback,
tone toggle, one-click demo sample, temporary public sharing (`share=True`),
and free hosting on Hugging Face Spaces.
"""

from __future__ import annotations

import argparse
import os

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
"""

# Client-side Web Speech API playback (zero deps, zero temp files on disk).
# Handles async voice loading in Chrome/Edge, missing zh-CN voices, and rapid clicks.
SPEAK_SMOOTH_JS = """
(smoothText, language) => {
    const text = (smoothText || "").trim();
    if (!text || text === "—") {
        return [
            "**Audio tip:** Run a clip (or click *Try sample*) first so there's a smooth version to play!",
            language,
        ];
    }
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
        return [
            "**Audio tip:** This browser doesn't support built-in speech playback — try Chrome or Edge.",
            language,
        ];
    }
    try {
        const synth = window.speechSynthesis;
        // Cancel any in-progress speech so rapid clicks never overlap or queue up.
        synth.cancel();

        const isMandarin = (language || "").toLowerCase().includes("mandarin");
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
                    language,
                ];
            }
            return [
                `**Playing smooth version** (${targetLang}) — click again anytime to replay.`,
                language,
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
            language,
        ];
    } catch (_err) {
        return [
            "**Audio tip:** Couldn't start browser speech playback on this device.",
            language,
        ];
    }
}
"""

STOP_TTS_JS = """
(_smoothText, language) => {
    try {
        if (typeof window !== "undefined" && "speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }
    } catch (_err) {}
    return ["**Playback stopped.**", language];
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


def _echo_tts_status(status_msg: str, _language: str) -> str:
    """Receive client-side TTS status text from JS and display it in the status banner."""
    return status_msg


def run_demo_sample(language: str, tone: str) -> tuple[str, str, str, str]:
    """
    Populate the 3-part UI with a matching Demo Mode sample.
    Makes ZERO API calls so it works cleanly with no mic and no API key.
    """
    result = get_demo_result(language=language, tone=tone)
    status_md = f"**Sample Preview:** {result.status_note}"
    return (
        status_md,
        result.transcript,
        result.smoother_phrasing,
        _format_tips(result.pronunciation_tips),
    )


def coach_clip(
    audio_path: str | None,
    language: str,
    tone: str = TONE_CHILL,
):
    """
    Read temp audio bytes, call the Gemini coach, delete the temp file in `finally:`,
    and clear the audio widget via `gr.update(value=None)` so double-clicking won't
    try to re-read a deleted temp file.
    """
    if not audio_path:
        return (
            "No audio yet — hit the mic button and say a quick sentence (or click *Try sample*).",
            gr.update(),
            gr.update(),
            gr.update(),
            gr.update(),
        )

    try:
        if not os.path.isfile(audio_path):
            return (
                "That previous clip was already cleared for privacy — hit record for a fresh clip!",
                gr.update(),
                gr.update(),
                gr.update(),
                gr.update(value=None),
            )

        file_size = os.path.getsize(audio_path)
        if file_size < MIN_AUDIO_BYTES:
            return (
                "That clip looked empty — make sure your mic is allowed and speak for a couple seconds.",
                gr.update(),
                gr.update(),
                gr.update(),
                gr.update(value=None),
            )

        if file_size > MAX_AUDIO_BYTES:
            return (
                "Whoa, that clip is pretty big (>15 MB). Keep it short and sweet — 10 to 60 seconds works best!",
                gr.update(),
                gr.update(),
                gr.update(),
                gr.update(value=None),
            )

        with open(audio_path, "rb") as audio_file:
            audio_bytes = audio_file.read()

        mime_type = guess_mime_type(audio_path)
        result = analyze_audio(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            language=language,
            tone=tone,
        )

        badge = "Demo Mode" if result.is_demo else "Done"
        status_md = f"**{badge}:** {result.status_note}"
        return (
            status_md,
            result.transcript,
            result.smoother_phrasing,
            _format_tips(result.pronunciation_tips),
            gr.update(value=None),
        )
    finally:
        # Always remove temporary recording before returning to Gradio so zero audio stays on disk.
        _safe_cleanup(audio_path)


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

            audio_input = gr.Audio(
                sources=["microphone", "upload"],
                type="filepath",
                label="Record a short clip (or upload an audio file as backup)",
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

            submit_btn.click(
                fn=coach_clip,
                inputs=[audio_input, language_picker, tone_picker],
                outputs=[status_banner, transcript_out, smooth_out, tips_out, audio_input],
            )

            sample_btn.click(
                fn=run_demo_sample,
                inputs=[language_picker, tone_picker],
                outputs=[status_banner, transcript_out, smooth_out, tips_out],
            )

            speak_btn.click(
                fn=_echo_tts_status,
                inputs=[smooth_out, language_picker],
                outputs=[status_banner],
                js=SPEAK_SMOOTH_JS,
            )

            stop_btn.click(
                fn=_echo_tts_status,
                inputs=[smooth_out, language_picker],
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
