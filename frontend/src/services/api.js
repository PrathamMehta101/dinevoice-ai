const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

async function fetchJson(path, options = {}, timeoutMs = 20000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const body = await res.json();
        if (body?.detail) detail = body.detail;
      } catch {
        // ignore JSON parse failure
      }
      throw new Error(detail);
    }
    return await res.json();
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error('Request timed out. Please try again.');
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export function getRestaurantInfo() {
  return fetchJson('/restaurant');
}

export function getRestaurantHours() {
  return fetchJson('/restaurant/hours');
}

export function getMenuItems(category = '') {
  const query = category ? `?category=${encodeURIComponent(category)}` : '';
  return fetchJson(`/menu${query}`);
}

export function sendChatMessage(message, conversationId, selectedTableId = null) {
  return fetchJson(
    '/chat',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        selected_table_id: selectedTableId,
      }),
    },
    30000,
  );
}

export function getTableFloorPlan(reservationDate, reservationTime, partySize) {
  const params = new URLSearchParams({
    reservation_date: reservationDate,
    reservation_time: reservationTime,
    party_size: String(partySize),
  });
  return fetchJson(`/reservations/tables?${params.toString()}`);
}

export function createReservation(payload) {
  return fetchJson('/reservations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function transcribeAudio(audioBlob, language = 'en') {
  const formData = new FormData();
  const ext = audioBlob.type.includes('wav') ? 'wav' : 'webm';
  formData.append('audio', audioBlob, `recording.${ext}`);
  formData.append('language', language);

  return fetchJson(
    '/speech/transcribe',
    {
      method: 'POST',
      body: formData,
    },
    30000,
  );
}

export function synthesizeSpeech(text) {
  return fetchJson(
    '/speech/synthesize',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    },
    25000,
  );
}
