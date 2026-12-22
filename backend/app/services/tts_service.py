from dataclasses import dataclass
from typing import Protocol

import edge_tts

from app.core.config import get_settings

DEFAULT_VOICE = "en-IN-NeerjaNeural"
SUPPORTED_VOICES = {
    "en-IN-NeerjaNeural",
    "en-IN-PrabhatNeural",
    "en-US-JennyNeural",
    "en-GB-SoniaNeural",
}
MAX_TTS_TEXT_LENGTH = 1500


@dataclass(frozen=True)
class SynthesisResult:
    audio_bytes: bytes
    content_type: str
    voice: str
    provider: str


class TextToSpeechProvider(Protocol):
    async def synthesize(self, text: str, voice: str) -> SynthesisResult: ...


class EdgeTTSService:
    async def synthesize(self, text: str, voice: str) -> SynthesisResult:
        communicate = edge_tts.Communicate(text=text, voice=voice)
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                chunks.append(chunk["data"])
        audio_bytes = b"".join(chunks)
        if not audio_bytes:
            raise RuntimeError("TTS provider returned empty audio.")
        return SynthesisResult(
            audio_bytes=audio_bytes,
            content_type="audio/mpeg",
            voice=voice,
            provider="edge-tts",
        )


def validate_tts_request(text: str, voice: str | None) -> tuple[str, str]:
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Text for speech synthesis cannot be empty.")
    if len(cleaned) > MAX_TTS_TEXT_LENGTH:
        cleaned = cleaned[:MAX_TTS_TEXT_LENGTH]

    selected_voice = (voice or get_settings().tts_voice or DEFAULT_VOICE).strip()
    if selected_voice not in SUPPORTED_VOICES:
        raise ValueError(
            f"Unsupported voice '{selected_voice}'. Supported voices: {', '.join(sorted(SUPPORTED_VOICES))}."
        )
    return cleaned, selected_voice


async def synthesize_speech(
    text: str,
    voice: str | None = None,
    provider: TextToSpeechProvider | None = None,
) -> SynthesisResult:
    cleaned_text, selected_voice = validate_tts_request(text, voice)
    tts_provider = provider or EdgeTTSService()
    return await tts_provider.synthesize(cleaned_text, selected_voice)
