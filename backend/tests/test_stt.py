import io
import wave

from fastapi.testclient import TestClient

from app.main import app
from app.services.stt_service import MAX_AUDIO_BYTES, validate_audio_upload

client = TestClient(app)


def _make_silent_wav_bytes(duration_ms: int = 500, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    num_frames = int(sample_rate * duration_ms / 1000)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * num_frames)
    return buf.getvalue()


def test_audio_upload_validation():
    try:
        validate_audio_upload("test.wav", "audio/wav", b"")
        assert False, "Expected empty audio ValueError"
    except ValueError as exc:
        assert "empty" in str(exc).lower()

    try:
        validate_audio_upload("test.txt", "text/plain", b"abc")
        assert False, "Expected unsupported format ValueError"
    except ValueError as exc:
        assert "unsupported" in str(exc).lower()

    try:
        validate_audio_upload("big.wav", "audio/wav", b"x" * (MAX_AUDIO_BYTES + 1))
        assert False, "Expected size limit ValueError"
    except ValueError as exc:
        assert "size limit" in str(exc).lower()


def test_speech_transcribe_endpoint_validation_and_live_groq():
    bad_ext = client.post(
        "/speech/transcribe",
        files={"audio": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    wav_bytes = _make_silent_wav_bytes()
    res = client.post(
        "/speech/transcribe",
        files={"audio": ("silence.wav", wav_bytes, "audio/wav")},
        data={"language": "en"},
    )
    assert res.status_code == 200
    body = res.json()
    assert "text" in body
    assert body["language"] == "en"
    assert "whisper-large-v3-turbo" in body["provider"]
