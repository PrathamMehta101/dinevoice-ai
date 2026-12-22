import { useEffect, useState } from 'react';
import { MenuPanel } from './components/MenuPanel.jsx';
import { TableMapPanel } from './components/TableMapPanel.jsx';
import { VoiceAssistant } from './components/VoiceAssistant.jsx';
import { getMenuItems, getRestaurantHours, getRestaurantInfo } from './services/api.js';

function App() {
  const [restaurant, setRestaurant] = useState(null);
  const [hours, setHours] = useState([]);
  const [menuItems, setMenuItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [activeTab, setActiveTab] = useState('tables'); // 'tables' | 'menu'
  const [selectedTable, setSelectedTable] = useState(null);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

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
        <VoiceAssistant
          selectedTable={selectedTable}
          onReservationUpdated={() => setRefreshTrigger((n) => n + 1)}
        />

        <div className="right-column">
          <div className="panel-tabs" role="tablist">
            <button
              type="button"
              className={`tab-btn ${activeTab === 'tables' ? 'active' : ''}`}
              onClick={() => setActiveTab('tables')}
            >
              Table Floor Plan
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'menu' ? 'active' : ''}`}
              onClick={() => setActiveTab('menu')}
            >
              Menu &amp; Info
            </button>
          </div>

          {activeTab === 'tables' ? (
            <TableMapPanel
              selectedTable={selectedTable}
              onSelectTable={setSelectedTable}
              refreshTrigger={refreshTrigger}
            />
          ) : (
            <MenuPanel
              restaurant={restaurant}
              hours={hours}
              menuItems={menuItems}
              loading={loading}
              error={error}
            />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
