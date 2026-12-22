import { useEffect, useState } from 'react';
import { MenuPanel } from './components/MenuPanel.jsx';
import { VoiceAssistant } from './components/VoiceAssistant.jsx';
import { getMenuItems, getRestaurantHours, getRestaurantInfo } from './services/api.js';

function App() {
  const [restaurant, setRestaurant] = useState(null);
  const [hours, setHours] = useState([]);
  const [menuItems, setMenuItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    Promise.all([getRestaurantInfo(), getRestaurantHours(), getMenuItems()])
      .then(([restData, hoursData, menuData]) => {
        if (!active) return;
        setRestaurant(restData);
        setHours(hoursData);
        setMenuItems(menuData);
      })
      .catch((err) => {
        if (!active) return;
        setError(err?.message || 'Failed to load restaurant information.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div>
          <h1>DineVoice AI</h1>
          <p className="subtitle">The Kitchen · Mumbai Pure-Vegetarian Indian Restaurant</p>
        </div>
      </header>

      <main className="main-grid">
        <VoiceAssistant />
        <MenuPanel
          restaurant={restaurant}
          hours={hours}
          menuItems={menuItems}
          loading={loading}
          error={error}
        />
      </main>
    </div>
  );
}

export default App;
