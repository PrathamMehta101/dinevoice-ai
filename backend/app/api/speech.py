import base64

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.core.config import get_settings
from app.schemas.speech import TTSRequest, TTSResponse, TranscriptionResponse
from app.services.stt_service import transcribe_audio
from app.services.tts_service import synthesize_speech

router = APIRouter(prefix="/speech", tags=["speech"])


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_speech(
    audio: UploadFile = File(...),
    language: str = Form(default="en"),
) -> TranscriptionResponse:
    audio_bytes = await audio.read()
    try:
        result = transcribe_audio(
            audio_bytes=audio_bytes,
            filename=audio.filename,
            content_type=audio.content_type,
            language=language.strip() or "en",
        )
        return TranscriptionResponse(
            text=result.text,
            language=result.language,
            provider=result.provider,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Speech-to-text transcription failed. Please try again or type your message.",
        ) from exc


@router.post("/synthesize", response_model=TTSResponse)
async def synthesize_speech_endpoint(payload: TTSRequest) -> TTSResponse:
    try:
        result = await synthesize_speech(text=payload.text, voice=payload.voice)
        encoded = base64.b64encode(result.audio_bytes).decode("ascii")
        return TTSResponse(
            text=payload.text,
            audio_base64=encoded,
            content_type=result.content_type,
            voice=result.voice,
            provider=result.provider,
            fallback_text_only=False,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception:
        # Graceful text-only fallback so TTS outages never crash the conversation
        return TTSResponse(
            text=payload.text,
            audio_base64=None,
            content_type=None,
            voice=payload.voice or get_settings().tts_voice,
            provider="text-fallback",
            fallback_text_only=True,
        )
