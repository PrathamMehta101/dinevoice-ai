import { useEffect, useState } from 'react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    fetch(`${API_BASE_URL}/health`)
      .then((res) => {
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }
        return res.json();
      })
      .then((data) => {
        if (active) setHealth(data);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to reach backend');
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <main style={{ fontFamily: 'system-ui, sans-serif', maxWidth: 640, margin: '3rem auto', padding: '0 1rem' }}>
      <h1>DineVoice AI — The Kitchen (Mumbai)</h1>
      <p>Phase 1: Frontend &amp; Backend Health Check</p>
      {health && (
        <p style={{ color: 'green' }}>
          Backend status: <strong>{health.status}</strong> ({health.service})
        </p>
      )}
      {error && (
        <p style={{ color: 'crimson' }}>
          Backend unreachable: {error}
        </p>
      )}
      {!health && !error && <p>Checking backend health...</p>}
    </main>
  );
}

export default App;
