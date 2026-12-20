"""
SpeakClean — Gemini multimodal audio coaching + Demo Mode fallback.

Sends short voice clips directly as in-memory audio bytes to Gemini
and returns a structured 3-part result:
  1. What you said (raw transcript)
  2. Smooth version (natural, non-robotic phrasing)
  3. 2 quick pronunciation fixes
"""

from __future__ import annotations

import mimetypes
import os
from dataclasses import dataclass

from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback if python-dotenv isn't installed yet
    def load_dotenv(*_args, **_kwargs) -> bool:
        return False

load_dotenv()

MODEL_NAME = "gemini-2.5-flash"

PLACEHOLDER_KEYS = {
    "",
    "your_gemini_api_key_here",
    "your_api_key_here",
    "paste_your_key_here",
}

MIME_OVERRIDES = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".webm": "audio/webm",
    ".flac": "audio/flac",
    ".aac": "audio/aac",
}


class CoachingSchema(BaseModel):
    """Structured JSON response expected from Gemini."""

    transcript: str = Field(
        description="Accurate raw transcript of what the speaker actually said."
    )
    smoother_phrasing: str = Field(
        description=(
            "A natural, relaxed rewrite that fixes awkward grammar or word choice "
            "without sounding stiff or robotic."
        )
    )
    pronunciation_tips: list[str] = Field(
        min_length=2,
        max_length=2,
        description="Exactly 2 short, encouraging, specific pronunciation tips.",
    )


@dataclass
class CoachingResult:
    transcript: str
    smoother_phrasing: str
    pronunciation_tips: list[str]
    is_demo: bool = False
    status_note: str = ""


def get_api_key() -> str:
    """Read GEMINI_API_KEY from the environment (loaded from .env if present)."""
    load_dotenv(override=False)
    return os.getenv("GEMINI_API_KEY", "").strip()


def has_live_api_key() -> bool:
    """Return True if a non-placeholder GEMINI_API_KEY is configured."""
    return get_api_key().lower() not in PLACEHOLDER_KEYS


def guess_mime_type(filepath: str) -> str:
    """Pick an audio MIME type based on file extension."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext in MIME_OVERRIDES:
        return MIME_OVERRIDES[ext]
    guessed, _ = mimetypes.guess_type(filepath)
    return guessed if guessed and guessed.startswith("audio/") else "audio/wav"


def _demo_response(language: str, reason: str) -> CoachingResult:
    """Return friendly sample coaching so the app works even without an API key."""
    if "mandarin" in language.lower():
        return CoachingResult(
            transcript="我今天去图书馆学习，但是我觉得很累，所以我想早点回家。",
            smoother_phrasing="我今天去图书馆看书了，不过有点累，想早点回去休息。",
            pronunciation_tips=[
                "\"图书馆\" (túshūguǎn): keep the 2nd tone rising on tú and dip clearly on the 3rd tone guǎn so it doesn't flatten out.",
                "\"所以\" (suǒyǐ): when two 3rd tones sit together, pronounce suǒ like a 2nd tone (suóyǐ) for smoother flow.",
            ],
            is_demo=True,
            status_note=reason,
        )

    return CoachingResult(
        transcript="Uh, yesterday I go to the library for study my AI project, and it was very interesting to make.",
        smoother_phrasing="Yesterday I went to the library to work on my AI project, and it was really fun to build.",
        pronunciation_tips=[
            "\"library\" (LIE-brer-ee): don't skip the first 'r' sound — a light tap makes it sound way cleaner.",
            "\"interesting\" (IN-truh-sting): stress the first syllable and keep the middle quick so it flows naturally.",
        ],
        is_demo=True,
        status_note=reason,
    )


def _build_prompt(language: str) -> str:
    """Build a casual, encouraging coaching prompt for the selected language."""
    if "mandarin" in language.lower():
        lang_guidance = (
            "The user is practicing spoken Mandarin Chinese.\n"
            "- Write `transcript` in Simplified Chinese matching what they actually said.\n"
            "- Write `smoother_phrasing` in natural, everyday spoken Mandarin (chill college-student vibe, not stiff textbook Chinese).\n"
            "- Give exactly 2 quick pronunciation tips focused on specific words they said—mention tones, pinyin, or sounds (like zh/ch/sh vs z/c/s or tone sandhi) in friendly English with pinyin."
        )
    else:
        lang_guidance = (
            "The user is practicing spoken English.\n"
            "- Write `transcript` faithfully matching what they actually said (including small slips if audible).\n"
            "- Write `smoother_phrasing` as a natural, casual-confident rewrite (how a friendly college student would say it—never robotic or corporate).\n"
            "- Give exactly 2 quick pronunciation tips focused on specific words, syllable stress, vowel/consonant sounds, or pacing from their clip."
        )

    return (
        "You are SpeakClean, a chill, encouraging speaking and pronunciation coach "
        "built for low-pressure practice.\n"
        f"{lang_guidance}\n"
        "Keep every tip short (1–2 sentences max), specific, and kind. "
        "If the audio is mostly silence or unintelligible, say so gently in the transcript "
        "and give 2 helpful mic/speaking tips."
    )


def analyze_audio(
    audio_bytes: bytes,
    mime_type: str,
    language: str = "English",
) -> CoachingResult:
    """
    Analyze an audio clip with Gemini and return a 3-part CoachingResult.
    Automatically falls back to Demo Mode if no GEMINI_API_KEY is set.
    """
    if not has_live_api_key():
        return _demo_response(
            language=language,
            reason=(
                "Demo Mode: no `GEMINI_API_KEY` found in `.env` (or Space Secrets). "
                "Showing sample feedback so you can preview the layout!"
            ),
        )

    api_key = get_api_key()

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[
                _build_prompt(language),
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=CoachingSchema,
                temperature=0.4,
            ),
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response.")

        parsed = CoachingSchema.model_validate_json(response.text)
        tips = [tip.strip() for tip in parsed.pronunciation_tips if tip.strip()]
        while len(tips) < 2:
            tips.append("Try slowing down slightly on tricky words—clarity beats speed.")

        return CoachingResult(
            transcript=parsed.transcript.strip(),
            smoother_phrasing=parsed.smoother_phrasing.strip(),
            pronunciation_tips=tips[:2],
            is_demo=False,
            status_note=f"Live AI feedback ready ({MODEL_NAME}).",
        )

    except Exception as exc:
        err_text = str(exc).lower()
        if "api_key" in err_text or "api key" in err_text or "401" in err_text or "403" in err_text:
            friendly_err = (
                "Couldn't verify your `GEMINI_API_KEY` — double-check `.env` (or Space Secrets) "
                "and make sure the key is active."
            )
        elif "429" in err_text or "quota" in err_text or "rate" in err_text:
            friendly_err = (
                "Hit the free-tier rate limit for a moment — wait a few seconds and try again!"
            )
        else:
            friendly_err = (
                f"Something hiccuped talking to Gemini ({type(exc).__name__}). "
                "Check your internet connection or try a shorter clip."
            )

        return CoachingResult(
            transcript="—",
            smoother_phrasing="—",
            pronunciation_tips=[
                "Double-check that your clip has clear speech and is under ~1 minute.",
                "If you're running a live demo and Wi-Fi drops, remove the key temporarily to show Demo Mode.",
            ],
            is_demo=False,
            status_note=friendly_err,
        )
