from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.schemas.speech import TranscriptionResponse
from app.services.stt_service import transcribe_audio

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
