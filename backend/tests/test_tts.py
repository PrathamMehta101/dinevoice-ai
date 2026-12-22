import base64

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_tts_validation():
    empty = client.post("/speech/synthesize", json={"text": ""})
    assert empty.status_code == 422

    bad_voice = client.post(
        "/speech/synthesize",
        json={"text": "Namaste", "voice": "invalid-voice"},
    )
    assert bad_voice.status_code == 400


def test_tts_live_synthesis_indian_english():
    res = client.post(
        "/speech/synthesize",
        json={"text": "Welcome to The Kitchen in Mumbai. How may I help you?"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["text"] == "Welcome to The Kitchen in Mumbai. How may I help you?"
    assert body["voice"] == "en-IN-NeerjaNeural"
    if not body["fallback_text_only"]:
        assert body["content_type"] == "audio/mpeg"
        assert len(base64.b64decode(body["audio_base64"])) > 1000


def test_tts_text_only_fallback_on_provider_error(monkeypatch):
    async def failing_synthesize(*args, **kwargs):
        raise RuntimeError("Simulated TTS outage")

    monkeypatch.setattr("app.api.speech.synthesize_speech", failing_synthesize)

    res = client.post(
        "/speech/synthesize",
        json={"text": "Paneer Tikka is 320 INR."},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["fallback_text_only"] is True
    assert body["audio_base64"] is None
    assert body["text"] == "Paneer Tikka is 320 INR."
