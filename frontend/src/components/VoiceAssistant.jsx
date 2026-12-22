import { useEffect, useRef, useState } from 'react';
import { useVoiceRecorder } from '../hooks/useVoiceRecorder.js';
import { sendChatMessage, synthesizeSpeech, transcribeAudio } from '../services/api.js';

const INITIAL_MESSAGE = {
  id: 'welcome',
  role: 'assistant',
  text: "Namaste! I'm DineVoice, the AI receptionist for The Kitchen in Mumbai. Ask me about our pure-vegetarian menu, prices in INR, allergens, opening hours, or table reservations.",
};

export function VoiceAssistant({ selectedTable = null, onReservationUpdated = null }) {
  const [messages, setMessages] = useState([INITIAL_MESSAGE]);
  const [conversationId, setConversationId] = useState(() => `conv-${crypto.randomUUID().slice(0, 12)}`);
  const [inputText, setInputText] = useState('');
  const [stage, setStage] = useState('idle'); // idle | recording | transcribing | thinking | speaking
  const [errorMsg, setErrorMsg] = useState('');
  const [lastFailedText, setLastFailedText] = useState('');
  const [autoSpeak, setAutoSpeak] = useState(true);

  const audioRef = useRef(null);
  const transcriptEndRef = useRef(null);
  const { isRecording, recorderError, startRecording, stopRecording } = useVoiceRecorder();

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, stage]);

  useEffect(() => {
    if (recorderError) setErrorMsg(recorderError);
  }, [recorderError]);

  const stopPlayback = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if (stage === 'speaking') {
      setStage('idle');
    }
  };

  const playAudioBase64 = (base64, contentType) => {
    stopPlayback();
    const audio = new Audio(`data:${contentType};base64,${base64}`);
    audioRef.current = audio;
    setStage('speaking');
    audio.onended = () => {
      audioRef.current = null;
      setStage('idle');
    };
    audio.onerror = () => {
      audioRef.current = null;
      setStage('idle');
    };
    audio.play().catch(() => {
      audioRef.current = null;
      setStage('idle');
    });
  };

  const handleAssistantTurn = async (userText) => {
    const trimmed = userText.trim();
    if (!trimmed) return;

    setErrorMsg('');
    setLastFailedText('');
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: 'user', text: trimmed }]);
    setStage('thinking');

    try {
      const chatRes = await sendChatMessage(
        trimmed,
        conversationId,
        selectedTable?.table_id || null,
      );
      if (chatRes.conversation_id) {
        setConversationId(chatRes.conversation_id);
      }
      if (
        onReservationUpdated &&
        /RES-[A-Z0-9]+|confirmed|cancelled/i.test(chatRes.reply || '')
      ) {
        onReservationUpdated();
      }

      const assistantMsg = {
        id: `a-${Date.now()}`,
        role: 'assistant',
        text: chatRes.reply,
        audioBase64: null,
        contentType: null,
      };

      if (autoSpeak) {
        try {
          const ttsRes = await synthesizeSpeech(chatRes.reply);
          if (!ttsRes.fallback_text_only && ttsRes.audio_base64) {
            assistantMsg.audioBase64 = ttsRes.audio_base64;
            assistantMsg.contentType = ttsRes.content_type || 'audio/mpeg';
          }
        } catch {
          // Text-only fallback if TTS fails
        }
      }

      setMessages((prev) => [...prev, assistantMsg]);

      if (assistantMsg.audioBase64) {
        playAudioBase64(assistantMsg.audioBase64, assistantMsg.contentType);
      } else {
        setStage('idle');
      }
    } catch (err) {
      setErrorMsg(err?.message || 'Could not reach the assistant.');
      setLastFailedText(trimmed);
      setStage('idle');
    }
  };

  const handleMicToggle = async () => {
    if (stage === 'transcribing' || stage === 'thinking') return;

    if (isRecording) {
      setStage('transcribing');
      const blob = await stopRecording();
      if (!blob || blob.size === 0) {
        setErrorMsg('No audio was recorded. Please try again.');
        setStage('idle');
        return;
      }
      try {
        const sttRes = await transcribeAudio(blob, 'en');
        if (!sttRes.text?.trim()) {
          setErrorMsg('Could not hear any speech. Please speak clearly or type below.');
          setStage('idle');
          return;
        }
        await handleAssistantTurn(sttRes.text);
      } catch (err) {
        setErrorMsg(err?.message || 'Speech transcription failed.');
        setStage('idle');
      }
      return;
    }

    // Prevent overlapping playback and recording
    stopPlayback();
    setErrorMsg('');
    const started = await startRecording();
    if (started) {
      setStage('recording');
    }
  };

  const handleFormSubmit = async (e) => {
    e.preventDefault();
    if (!inputText.trim() || stage !== 'idle') return;
    const text = inputText;
    setInputText('');
    await handleAssistantTurn(text);
  };

  const statusLabel = {
    idle: 'Ready — press the microphone or type a message',
    recording: 'Recording... tap Stop when finished',
    transcribing: 'Transcribing your voice...',
    thinking: 'The Kitchen assistant is thinking...',
    speaking: 'Speaking response...',
  }[stage];

  return (
    <section className="voice-panel">
      <div className="voice-header">
        <div>
          <h2>Voice Receptionist</h2>
          <p className="status-text" data-stage={stage}>
            {statusLabel}
          </p>
          {selectedTable && (
            <p className="selected-table-chip">
              Map selection: Table #{selectedTable.table_number} ({selectedTable.seating_capacity} seats)
            </p>
          )}
        </div>
        <div className="voice-controls-top">
          <label className="toggle-label">
            <input
              type="checkbox"
              checked={autoSpeak}
              onChange={(e) => setAutoSpeak(e.target.checked)}
            />
            Spoken replies
          </label>
          {stage === 'speaking' && (
            <button type="button" className="btn-secondary" onClick={stopPlayback}>
              Stop Audio
            </button>
          )}
        </div>
      </div>

      <div className="transcript" aria-live="polite">
        {messages.map((msg) => (
          <div key={msg.id} className={`bubble ${msg.role}`}>
            <div className="bubble-role">{msg.role === 'user' ? 'You' : 'The Kitchen AI'}</div>
            <p>{msg.text}</p>
            {msg.audioBase64 && (
              <button
                type="button"
                className="replay-btn"
                onClick={() => playAudioBase64(msg.audioBase64, msg.contentType)}
              >
                ▶ Replay audio
              </button>
            )}
          </div>
        ))}
        <div ref={transcriptEndRef} />
      </div>

      {errorMsg && (
        <div className="error-banner" role="alert">
          <span>{errorMsg}</span>
          {lastFailedText && (
            <button
              type="button"
              className="btn-retry"
              onClick={() => handleAssistantTurn(lastFailedText)}
            >
              Retry
            </button>
          )}
        </div>
      )}

      <div className="interaction-bar">
        <button
          type="button"
          className={`mic-btn ${isRecording ? 'recording' : ''}`}
          onClick={handleMicToggle}
          disabled={stage === 'transcribing' || stage === 'thinking'}
        >
          {isRecording ? '⏹ Stop' : '🎤 Speak'}
        </button>

        <form className="text-form" onSubmit={handleFormSubmit}>
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="Ask about menu, allergens, hours, or book a table..."
            disabled={stage !== 'idle'}
          />
          <button type="submit" className="btn-primary" disabled={stage !== 'idle' || !inputText.trim()}>
            Send
          </button>
        </form>
      </div>
    </section>
  );
}
