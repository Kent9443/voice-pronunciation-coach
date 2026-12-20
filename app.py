"""
SpeakClean: AI Voice Polish & Pronunciation Coach

A chill, low-pressure Gradio app for practicing English or Mandarin out loud.
Supports local mic recording, audio file upload backup, temporary public sharing
(`share=True`), and free hosting on Hugging Face Spaces.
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

from coach import analyze_audio, guess_mime_type, has_live_api_key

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


def _format_tips(tips: list[str]) -> str:
    """Format the 2 quick pronunciation fixes as a clean markdown list."""
    bullets = "\n\n".join(f"**{idx}.** {tip}" for idx, tip in enumerate(tips, start=1))
    return f"### 2 quick fixes\n\n{bullets}"


def _initial_status_markdown() -> str:
    if has_live_api_key():
        return "**Ready!** Gemini API key detected — hit record whenever you're set."
    return (
        "**Demo Mode active** (no `GEMINI_API_KEY` found yet). "
        "You can still test the full flow with sample coaching, or drop your key into `.env` to go live."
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


def coach_clip(audio_path: str | None, language: str) -> tuple[str, str, str, str]:
    """Read temp audio bytes, call the Gemini coach, and clean up the temp file."""
    if not audio_path:
        return (
            "No audio yet — hit the mic button and say a quick sentence (or upload a short clip).",
            "",
            "",
            "",
        )

    try:
        if not os.path.isfile(audio_path):
            return (
                "Couldn't find that recording — try hitting record one more time!",
                "",
                "",
                "",
            )

        file_size = os.path.getsize(audio_path)
        if file_size < MIN_AUDIO_BYTES:
            return (
                "That clip looked empty — make sure your mic is allowed and speak for a couple seconds.",
                "",
                "",
                "",
            )

        if file_size > MAX_AUDIO_BYTES:
            return (
                "Whoa, that clip is pretty big (>15 MB). Keep it short and sweet — 10 to 60 seconds works best!",
                "",
                "",
                "",
            )

        with open(audio_path, "rb") as audio_file:
            audio_bytes = audio_file.read()

        mime_type = guess_mime_type(audio_path)
        result = analyze_audio(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            language=language,
        )

        badge = "Demo Mode" if result.is_demo else "Done"
        status_md = f"**{badge}:** {result.status_note}"
        return (
            status_md,
            result.transcript,
            result.smoother_phrasing,
            _format_tips(result.pronunciation_tips),
        )
    finally:
        # Always remove temporary recording so no audio piles up on disk.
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

            language_picker = gr.Radio(
                choices=["English", "Mandarin (中文)"],
                value="English",
                label="What are you practicing today?",
            )

            audio_input = gr.Audio(
                sources=["microphone", "upload"],
                type="filepath",
                label="Record a short clip (or upload an audio file as backup)",
            )

            submit_btn = gr.Button("Check my clip", variant="primary", size="lg")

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
                )
                tips_out = gr.Markdown(
                    value="### 2 quick fixes\n\n*Your 2 quick pronunciation tips will pop up here after you run a clip.*"
                )

            gr.Markdown(
                "<sub>Privacy note: clips are processed in memory and deleted right after — nothing is saved in this folder.</sub>"
            )

            submit_btn.click(
                fn=coach_clip,
                inputs=[audio_input, language_picker],
                outputs=[status_banner, transcript_out, smooth_out, tips_out],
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
