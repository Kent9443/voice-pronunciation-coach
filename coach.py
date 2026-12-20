"""
SpeakClean — Gemini multimodal audio coaching + Demo Mode fallback.

Sends short voice clips directly as in-memory audio bytes to Gemini
and returns a structured 3-part result:
  1. What you said (raw transcript)
  2. Smooth version (natural, non-robotic phrasing matching chosen tone)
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

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

TONE_CHILL = "Chill chat"
TONE_PRESENTATION = "Presentation polish"
TONE_CHOICES = [TONE_CHILL, TONE_PRESENTATION]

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
            "A natural rewrite matching the requested tone that fixes awkward "
            "grammar or word choice without sounding stiff or robotic."
        )
    )
    pronunciation_tips: list[str] = Field(
        description="Exactly 2 short, encouraging, specific pronunciation tips.",
    )


@dataclass
class CoachingResult:
    transcript: str
    smoother_phrasing: str
    pronunciation_tips: list[str]
    is_demo: bool = False
    is_error: bool = False
    status_note: str = ""
    error_detail: str = ""


def get_api_key() -> str:
    """Read GEMINI_API_KEY from the environment (loaded from .env if present)."""
    load_dotenv(override=False)
    return os.getenv("GEMINI_API_KEY", "").strip()


def has_live_api_key() -> bool:
    """Return True if a non-placeholder GEMINI_API_KEY is configured."""
    return get_api_key().lower() not in PLACEHOLDER_KEYS


def _sniff_mime_from_bytes(audio_bytes: bytes | None) -> str | None:
    """Detect common audio formats from header magic bytes if extension is missing/ambiguous."""
    if not audio_bytes or len(audio_bytes) < 12:
        return None
    header = audio_bytes[:12]
    if header.startswith(b"ID3") or (header[0] == 0xFF and (header[1] & 0xE0) == 0xE0):
        return "audio/mpeg"
    if header.startswith(b"RIFF") and header[8:12] == b"WAVE":
        return "audio/wav"
    if header.startswith(b"OggS"):
        return "audio/ogg"
    if header.startswith(b"fLaC"):
        return "audio/flac"
    if header[4:8] == b"ftyp":
        return "audio/mp4"
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return "audio/webm"
    return None


def guess_mime_type(filepath: str, audio_bytes: bytes | None = None) -> str:
    """Pick an audio MIME type from magic bytes first, then file extension."""
    sniffed = _sniff_mime_from_bytes(audio_bytes)
    if sniffed:
        return sniffed
    ext = os.path.splitext(filepath)[1].lower()
    if ext in MIME_OVERRIDES:
        return MIME_OVERRIDES[ext]
    guessed, _ = mimetypes.guess_type(filepath)
    return guessed if guessed and guessed.startswith("audio/") else "audio/wav"


def _sanitize_error(exc: Exception, api_key: str = "") -> str:
    """Return exact exception type + message while redacting any API key if present."""
    raw = f"{type(exc).__name__}: {exc}"
    if api_key and api_key in raw:
        raw = raw.replace(api_key, "[REDACTED_API_KEY]")
    return raw


def _is_presentation_tone(tone: str) -> bool:
    return "presentation" in (tone or "").lower()


def get_demo_result(
    language: str = "English",
    tone: str = TONE_CHILL,
    reason: str | None = None,
) -> CoachingResult:
    """
    Return friendly sample coaching with ZERO API calls.
    Used both by the one-click 'Try sample (no mic)' button and automatic Demo Mode.
    """
    is_mandarin = "mandarin" in (language or "").lower()
    is_presentation = _is_presentation_tone(tone)

    default_note = (
        f"Sample preview ({language} · {tone}) — no mic or API key needed. "
        "Try clicking 'Hear smooth version' below!"
    )
    status_note = reason or default_note

    if is_mandarin:
        if is_presentation:
            return CoachingResult(
                transcript="大家好，今天我想介绍我的AI项目，它可以帮大家练习说中文和英文。",
                smoother_phrasing="大家好，今天我来分享我的AI期末项目——它能帮我们更轻松、自然地练习中英文口语。",
                pronunciation_tips=[
                    "\"项目\" (xiàngmù): keep the 4th tone crisp on both syllables so it lands cleanly for an audience.",
                    "\"介绍\" (jièshào): curl your tongue gently on shào (not sào) so the retroflex sound stays clear.",
                ],
                is_demo=True,
                status_note=status_note,
            )
        return CoachingResult(
            transcript="我今天去图书馆学习，但是我觉得很累，所以我想早点回家。",
            smoother_phrasing="我今天去图书馆看书了，不过有点累，想早点回去休息。",
            pronunciation_tips=[
                "\"图书馆\" (túshūguǎn): keep the 2nd tone rising on tú and dip clearly on the 3rd tone guǎn so it doesn't flatten out.",
                "\"所以\" (suǒyǐ): when two 3rd tones sit together, pronounce suǒ like a 2nd tone (suóyǐ) for smoother flow.",
            ],
            is_demo=True,
            status_note=status_note,
        )

    if is_presentation:
        return CoachingResult(
            transcript="Uh, today I want to show my AI project, it help student practice speaking better without stress.",
            smoother_phrasing="Today I'd like to walk you through my AI project — it helps students practice speaking clearly without the pressure.",
            pronunciation_tips=[
                "\"project\" (PRAH-jekt): hit the first syllable firmly and release the final 't' cleanly so it carries across the room.",
                "\"practice\" (PRAK-tis): keep a short pause before 'without the pressure' to give your sentence natural pacing.",
            ],
            is_demo=True,
            status_note=status_note,
        )

    return CoachingResult(
        transcript="Uh, yesterday I go to the library for study my AI project, and it was very interesting to make.",
        smoother_phrasing="Yesterday I went to the library to work on my AI project, and it was really fun to build.",
        pronunciation_tips=[
            "\"library\" (LIE-brer-ee): don't skip the first 'r' sound — a light tap makes it sound way cleaner.",
            "\"interesting\" (IN-truh-sting): stress the first syllable and keep the middle quick so it flows naturally.",
        ],
        is_demo=True,
        status_note=status_note,
    )


def _build_prompt(language: str, tone: str = TONE_CHILL) -> str:
    """Build a casual, encouraging coaching prompt for the selected language and tone."""
    is_mandarin = "mandarin" in (language or "").lower()
    is_presentation = _is_presentation_tone(tone)

    if is_presentation:
        tone_rule = (
            "Tone target: PRESENTATION POLISH — clear, confident, easy to speak aloud "
            "in front of a class or demo audience, with clean transitions, while still "
            "sounding human (never stiff or corporate)."
        )
    else:
        tone_rule = (
            "Tone target: CHILL CHAT — relaxed, everyday phrasing like how a friendly "
            "college student actually talks to friends (never textbook or robotic)."
        )

    if is_mandarin:
        lang_guidance = (
            "The user is practicing spoken Mandarin Chinese.\n"
            "- Write `transcript` in Simplified Chinese matching what they actually said.\n"
            "- Write `smoother_phrasing` in natural spoken Mandarin matching the tone target below.\n"
            "- Give exactly 2 quick pronunciation tips focused on specific words they said — "
            "mention tones, pinyin, or sounds (like zh/ch/sh vs z/c/s or tone sandhi) in friendly English with pinyin."
        )
    else:
        lang_guidance = (
            "The user is practicing spoken English.\n"
            "- Write `transcript` faithfully matching what they actually said (including small slips if audible).\n"
            "- Write `smoother_phrasing` in natural spoken English matching the tone target below.\n"
            "- Give exactly 2 quick pronunciation tips focused on specific words, syllable stress, "
            "vowel/consonant sounds, or pacing from their clip."
        )

    return (
        "You are SpeakClean, a chill, encouraging speaking and pronunciation coach "
        "built for low-pressure practice.\n"
        f"{lang_guidance}\n"
        f"{tone_rule}\n"
        "Keep every tip short (1–2 sentences max), specific, and kind. "
        "If the audio is mostly silence or unintelligible, say so gently in the transcript "
        "and give 2 helpful mic/speaking tips."
    )


def analyze_audio(
    audio_bytes: bytes,
    mime_type: str,
    language: str = "English",
    tone: str = TONE_CHILL,
) -> CoachingResult:
    """
    Analyze an audio clip with Gemini and return a 3-part CoachingResult.
    Automatically falls back to Demo Mode if no GEMINI_API_KEY is set.
    """
    if not has_live_api_key():
        return get_demo_result(
            language=language,
            tone=tone,
            reason=(
                f"Demo Mode ({language} · {tone}): no `GEMINI_API_KEY` found in `.env` "
                "(or Space Secrets). Showing sample feedback so you can preview the layout!"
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
                _build_prompt(language, tone),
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
            tips.append("Try slowing down slightly on tricky words — clarity beats speed.")

        return CoachingResult(
            transcript=parsed.transcript.strip(),
            smoother_phrasing=parsed.smoother_phrasing.strip(),
            pronunciation_tips=tips[:2],
            is_demo=False,
            status_note=f"Live AI feedback ready ({MODEL_NAME} · {tone}).",
        )

    except Exception as exc:
        exact_err = _sanitize_error(exc, api_key=api_key)
        err_text = exact_err.lower()
        if "api_key" in err_text or "api key" in err_text or "401" in err_text or "403" in err_text:
            hint = "Double-check your `GEMINI_API_KEY` in `.env` (or Space Secrets) and make sure it's active."
        elif "429" in err_text or "quota" in err_text or "rate" in err_text:
            hint = "Hit the free-tier rate limit for a moment — wait a few seconds and try again."
        else:
            hint = "Check your internet connection, audio format, or model access."

        return CoachingResult(
            transcript=f"[Error] {exact_err}",
            smoother_phrasing=f"Could not generate smooth version ({hint})",
            pronunciation_tips=[
                f"Exact error: `{exact_err}`",
                "Try uploading via the backup file box below (or click 'Try sample (no mic)' to test the UI).",
            ],
            is_demo=False,
            is_error=True,
            status_note=f"{hint} (`{exact_err}`)",
            error_detail=exact_err,
        )
