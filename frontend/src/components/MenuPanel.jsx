import { useMemo, useState } from 'react';

export function MenuPanel({ restaurant, hours, menuItems, loading, error }) {
  const [selectedCategory, setSelectedCategory] = useState('All');

  const categories = useMemo(() => {
    const unique = Array.from(new Set(menuItems.map((item) => item.category)));
    return ['All', ...unique];
  }, [menuItems]);

  const filteredItems = useMemo(() => {
    if (selectedCategory === 'All') return menuItems;
    return menuItems.filter((item) => item.category === selectedCategory);
  }, [menuItems, selectedCategory]);

  if (loading) {
    return (
      <aside className="info-panel">
        <p className="muted">Loading restaurant details and menu...</p>
      </aside>
    );
  }

  if (error) {
    return (
      <aside className="info-panel">
        <p className="error-banner">{error}</p>
      </aside>
    );
  }

  return (
    <aside className="info-panel">
      {restaurant && (
        <section className="card">
          <div className="card-header">
            <h2>{restaurant.restaurant_name}</h2>
            <span className="badge">Pure Veg</span>
          </div>
          <p className="location">{restaurant.location}</p>
          <p className="description">{restaurant.description}</p>
          <div className="meta-grid">
            <div>
              <span className="meta-label">Cuisine</span>
              <strong>{restaurant.cuisine}</strong>
            </div>
            <div>
              <span className="meta-label">Capacity</span>
              <strong>{restaurant.seating_capacity} seats</strong>
            </div>
            <div>
              <span className="meta-label">Rating</span>
              <strong>{restaurant.rating} ★ ({restaurant.review_count})</strong>
            </div>
            <div>
              <span className="meta-label">Phone</span>
              <strong>{restaurant.phone_number}</strong>
            </div>
          </div>
        </section>
      )}

      {hours.length > 0 && (
        <section className="card">
          <h3>Opening Hours (IST)</h3>
          <ul className="hours-list">
            {hours.map((h) => (
              <li key={h.day_of_week}>
                <span>{h.day_of_week}</span>
                <span>
                  {h.is_closed
                    ? 'Closed'
                    : `${h.opening_time.slice(0, 5)} – ${h.closing_time.slice(0, 5)}`}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="card menu-card">
        <div className="card-header">
          <h3>Menu ({filteredItems.length})</h3>
        </div>
        <div className="category-pills" role="tablist" aria-label="Menu categories">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              className={`pill ${selectedCategory === cat ? 'active' : ''}`}
              onClick={() => setSelectedCategory(cat)}
            >
              {cat}
            </button>
          ))}
        </div>
        <ul className="menu-list">
          {filteredItems.map((item) => (
            <li key={item.menu_item_id} className="menu-item">
              <div className="menu-item-top">
                <strong>{item.item_name}</strong>
                <span className="price">₹{Number(item.price_inr).toFixed(0)}</span>
              </div>
              <p className="menu-desc">{item.description}</p>
              <div className="menu-tags">
                <span className="tag">{item.category}</span>
                <span className="tag subtle">{item.dietary_classification.replaceAll('_', ' ')}</span>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </aside>
  );
}
