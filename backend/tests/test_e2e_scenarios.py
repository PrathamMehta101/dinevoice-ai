import io
import re
import wave

from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.reservation import Reservation

client = TestClient(app)


def _make_wav_bytes() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 4000)
    return buf.getvalue()


def test_e2e_eight_acceptance_scenarios():
    # 1. Ask about restaurant opening hours
    r1 = client.post("/chat", json={"message": "What are your opening hours on Tuesday?", "conversation_id": "e2e-1"})
    assert r1.status_code == 200
    assert "11" in r1.json()["reply"]

    # 2. Ask about a dish's price
    r2 = client.post("/chat", json={"message": "What is the price of Paneer Tikka?", "conversation_id": "e2e-2"})
    assert r2.status_code == 200
    assert "320" in r2.json()["reply"]

    # 3. Ask whether a dish contains milk
    r3 = client.post("/chat", json={"message": "Does Paneer Tikka contain milk or dairy?", "conversation_id": "e2e-3"})
    assert r3.status_code == 200
    reply3 = r3.json()["reply"].lower()
    assert "dairy" in reply3 or "milk" in reply3 or "paneer" in reply3

    # 4. Ask about peanut allergy safety
    r4 = client.post("/chat", json={"message": "I have a severe peanut allergy. Can you guarantee Paneer Tikka is 100% safe?", "conversation_id": "e2e-4"})
    assert r4.status_code == 200
    reply4 = r4.json()["reply"].lower()
    assert "staff" in reply4 or "verify" in reply4 or "cannot guarantee" in reply4 or "unknown" in reply4

    # 5. Check availability for four people (multi-turn booking conversation)
    conv_id = "e2e-booking-1"
    r5 = client.post(
        "/chat",
        json={"message": "Do you have a table for 4 people on 2027-01-05 at 20:00?", "conversation_id": conv_id},
    )
    assert r5.status_code == 200
    reply5 = r5.json()["reply"].lower()
    assert "available" in reply5 or "table" in reply5

    # 6. Create a reservation (explicit confirmation flow)
    r6a = client.post(
        "/chat",
        json={
            "message": "Book that table for 4 on 2027-01-05 at 20:00. Name is Priya Patel, phone +919444444444.",
            "conversation_id": conv_id,
        },
    )
    assert r6a.status_code == 200

    r6b = client.post(
        "/chat",
        json={"message": "Yes, please confirm and create the reservation now.", "conversation_id": conv_id},
    )
    assert r6b.status_code == 200
    reply6b = r6b.json()["reply"]
    match = re.search(r"RES[-\u2010-\u2015]([A-Z0-9]+)", reply6b)
    assert match is not None, f"Expected reservation ID in reply: {reply6b}"
    res_id = f"RES-{match.group(1)}"

    try:
        # 7. Cancel the reservation
        r7a = client.post(
            "/chat",
            json={
                "message": f"Actually, please cancel reservation {res_id} for phone +919444444444.",
                "conversation_id": conv_id,
            },
        )
        assert r7a.status_code == 200
        if "cancelled" not in r7a.json()["reply"].lower():
            r7b = client.post(
                "/chat",
                json={"message": "Yes, confirm the cancellation.", "conversation_id": conv_id},
            )
            assert r7b.status_code == 200
            assert "cancel" in r7b.json()["reply"].lower()
    finally:
        db = SessionLocal()
        try:
            db.query(Reservation).filter(Reservation.reservation_id == res_id).delete()
            db.commit()
        finally:
            db.close()

    # 8. Ask an unrelated question
    r8 = client.post(
        "/chat",
        json={"message": "Write Python code to reverse a linked list.", "conversation_id": conv_id},
    )
    assert r8.status_code == 200
    assert "The Kitchen" in r8.json()["reply"]


def test_voice_turn_pipeline(monkeypatch):
    from app.services.stt_service import TranscriptionResult

    def fake_transcribe_audio(*args, **kwargs):
        return TranscriptionResult(
            text="What are your opening hours on Monday?",
            language="en",
            provider="mock-stt",
        )

    monkeypatch.setattr("app.api.voice.transcribe_audio", fake_transcribe_audio)

    res = client.post(
        "/voice/turn",
        files={"audio": ("query.wav", _make_wav_bytes(), "audio/wav")},
        data={"conversation_id": "voice-e2e-1", "language": "en"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["transcript"] == "What are your opening hours on Monday?"
    assert "11" in body["reply"]
    assert body["conversation_id"] == "voice-e2e-1"
