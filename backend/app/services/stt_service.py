from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from groq import Groq

from app.core.config import get_settings

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_AUDIO_EXTENSIONS = {".webm", ".wav", ".mp3", ".m4a", ".ogg", ".mp4", ".flac"}
ALLOWED_CONTENT_TYPES = {
    "audio/webm",
    "video/webm",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/m4a",
    "audio/x-m4a",
    "audio/ogg",
    "audio/flac",
    "application/octet-stream",
}


class SpeechToTextProvider(Protocol):
    def transcribe(
        self, audio_bytes: bytes, filename: str, language: str = "en"
    ) -> "TranscriptionResult": ...


@dataclass(frozen=True)
class TranscriptionResult:
    text: str
    language: str
    provider: str


def validate_audio_upload(
    filename: str | None, content_type: str | None, audio_bytes: bytes
) -> str:
    if not audio_bytes:
        raise ValueError("Uploaded audio file is empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise ValueError("Audio file exceeds the 10 MB size limit.")

    ext = Path(filename or "recording.webm").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValueError(
            f"Unsupported audio format '{ext}'. Supported formats: {', '.join(sorted(ALLOWED_AUDIO_EXTENSIONS))}."
        )

    if content_type:
        base_type = content_type.split(";")[0].strip().lower()
        if base_type not in ALLOWED_CONTENT_TYPES:
            raise ValueError(f"Unsupported audio content type '{base_type}'.")

    return filename or f"recording{ext}"


class GroqWhisperSTTService:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is not configured.")
        self._client = Groq(api_key=settings.groq_api_key)
        self._model = settings.groq_stt_model

    def transcribe(
        self, audio_bytes: bytes, filename: str, language: str = "en"
    ) -> TranscriptionResult:
        response = self._client.audio.transcriptions.create(
            file=(filename, audio_bytes),
            model=self._model,
            language=language,
            response_format="json",
            prompt="The Kitchen restaurant in Mumbai, Indian vegetarian food like Paneer Tikka, Dal Makhani, Masala Dosa, allergens, table reservation.",
        )
        text = (getattr(response, "text", "") or "").strip()
        return TranscriptionResult(
            text=text,
            language=language,
            provider=f"groq:{self._model}",
        )


def transcribe_audio(
    audio_bytes: bytes,
    filename: str | None,
    content_type: str | None = None,
    language: str = "en",
    provider: SpeechToTextProvider | None = None,
) -> TranscriptionResult:
    safe_filename = validate_audio_upload(filename, content_type, audio_bytes)
    stt_provider = provider or GroqWhisperSTTService()
    return stt_provider.transcribe(audio_bytes, safe_filename, language=language)
