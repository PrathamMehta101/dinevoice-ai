import base64
import time
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.agent.graph import run_agent_turn
from app.core.logging import get_logger
from app.schemas.voice import VoiceTurnResponse
from app.services.stt_service import transcribe_audio
from app.services.tts_service import synthesize_speech

logger = get_logger("dinevoice.voice")
router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/turn", response_model=VoiceTurnResponse)
async def voice_turn(
    audio: UploadFile = File(...),
    conversation_id: str | None = Form(default=None),
    language: str = Form(default="en"),
) -> VoiceTurnResponse:
    conv_id = (conversation_id or "").strip() or f"conv-{uuid.uuid4().hex[:12]}"
    t0 = time.perf_counter()
    audio_bytes = await audio.read()

    try:
        stt_result = transcribe_audio(
            audio_bytes=audio_bytes,
            filename=audio.filename,
            content_type=audio.content_type,
            language=language.strip() or "en",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.warning("voice_turn stt_failed conversation_id=%s", conv_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Speech-to-text transcription failed.",
        ) from exc

    transcript = stt_result.text.strip()
    if not transcript:
        return VoiceTurnResponse(
            conversation_id=conv_id,
            transcript="",
            reply="I didn't hear any speech. Please try speaking again or type your message.",
            fallback_text_only=True,
            error="empty_transcript",
        )

    agent_result = run_agent_turn(message=transcript, conversation_id=conv_id)
    reply = str(agent_result["reply"])

    audio_b64: str | None = None
    content_type: str | None = None
    fallback_text_only = False
    try:
        tts_result = await synthesize_speech(text=reply)
        audio_b64 = base64.b64encode(tts_result.audio_bytes).decode("ascii")
        content_type = tts_result.content_type
    except Exception:
        fallback_text_only = True

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    logger.info(
        "voice_turn completed conversation_id=%s latency_ms=%d tts_fallback=%s",
        conv_id,
        elapsed_ms,
        fallback_text_only,
    )

    return VoiceTurnResponse(
        conversation_id=conv_id,
        transcript=transcript,
        reply=reply,
        audio_base64=audio_b64,
        content_type=content_type,
        fallback_text_only=fallback_text_only,
        error=agent_result.get("error"),
    )
