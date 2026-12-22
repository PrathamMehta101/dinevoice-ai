import { useCallback, useEffect, useState } from 'react';
import { createReservation, getTableFloorPlan } from '../services/api.js';

function getTomorrowIsoDate() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

export function TableMapPanel({ selectedTable, onSelectTable, refreshTrigger }) {
  const [reservationDate, setReservationDate] = useState(getTomorrowIsoDate);
  const [reservationTime, setReservationTime] = useState('20:00');
  const [partySize, setPartySize] = useState(4);
  const [floorPlan, setFloorPlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [customerName, setCustomerName] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [bookingBusy, setBookingBusy] = useState(false);
  const [bookingMessage, setBookingMessage] = useState('');
  const [bookingError, setBookingError] = useState('');

  const loadFloorPlan = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await getTableFloorPlan(reservationDate, reservationTime, partySize);
      setFloorPlan(data);
      if (selectedTable) {
        const updated = data.tables.find((t) => t.table_id === selectedTable.table_id);
        if (!updated || updated.status !== 'available') {
          onSelectTable(null);
        }
      }
    } catch (err) {
      setError(err?.message || 'Could not load table availability.');
    } finally {
      setLoading(false);
    }
  }, [reservationDate, reservationTime, partySize, selectedTable, onSelectTable]);

  useEffect(() => {
    loadFloorPlan();
  }, [reservationDate, reservationTime, partySize, refreshTrigger]);

  const handleTableClick = (table) => {
    if (table.status !== 'available') return;
    setBookingError('');
    setBookingMessage('');
    if (selectedTable?.table_id === table.table_id) {
      onSelectTable(null);
    } else {
      onSelectTable(table);
    }
  };

  const handleConfirmBooking = async (e) => {
    e.preventDefault();
    if (!selectedTable) return;
    setBookingBusy(true);
    setBookingError('');
    setBookingMessage('');
    try {
      const created = await createReservation({
        customer_name: customerName.trim(),
        customer_phone: customerPhone.trim(),
        reservation_date: reservationDate,
        reservation_time: reservationTime,
        party_size: Number(partySize),
        table_id: selectedTable.table_id,
      });
      setBookingMessage(
        `Confirmed! Reservation ${created.reservation_id} for Table #${selectedTable.table_number} on ${created.reservation_date} at ${created.reservation_time.slice(0, 5)}.`,
      );
      onSelectTable(null);
      setCustomerName('');
      setCustomerPhone('');
      await loadFloorPlan();
    } catch (err) {
      setBookingError(err?.message || 'Could not complete reservation.');
      await loadFloorPlan();
    } finally {
      setBookingBusy(false);
    }
  };

  const tables = floorPlan?.tables || [];
  const availableCount = tables.filter((t) => t.status === 'available').length;

  return (
    <section className="card table-map-card">
      <div className="card-header">
        <h3>Interactive Floor Plan (20 Tables)</h3>
        <button type="button" className="btn-secondary btn-sm" onClick={loadFloorPlan} disabled={loading}>
          Refresh
        </button>
      </div>

      <div className="slot-controls">
        <label>
          <span>Date</span>
          <input
            type="date"
            value={reservationDate}
            onChange={(e) => setReservationDate(e.target.value)}
          />
        </label>
        <label>
          <span>Time (IST)</span>
          <input
            type="time"
            value={reservationTime}
            onChange={(e) => setReservationTime(e.target.value)}
          />
        </label>
        <label>
          <span>Guests</span>
          <select value={partySize} onChange={(e) => setPartySize(Number(e.target.value))}>
            {[1, 2, 3, 4, 5, 6].map((n) => (
              <option key={n} value={n}>
                {n} {n === 1 ? 'Guest' : 'Guests'}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="table-legend" aria-label="Table status legend">
        <span><i className="dot available" /> Available</span>
        <span><i className="dot booked" /> Booked</span>
        <span><i className="dot selected" /> Selected</span>
        <span><i className="dot unavailable" /> Unavailable</span>
      </div>

      {loading && <p className="muted">Checking live table availability...</p>}
      {error && <div className="error-banner">{error}</div>}

      {!loading && !error && floorPlan && (
        <>
          <p className="slot-summary">{floorPlan.message}</p>
          {availableCount === 0 && (
            <p className="empty-state">
              No tables match this date, time, or party size. Try another time slot or party size.
            </p>
          )}
          <div className="floor-grid">
            {tables.map((table) => {
              const isSelected = selectedTable?.table_id === table.table_id;
              const visualStatus = isSelected ? 'selected' : table.status;
              const clickable = table.status === 'available';

              return (
                <button
                  key={table.table_id}
                  type="button"
                  disabled={!clickable}
                  onClick={() => handleTableClick(table)}
                  className={`table-node ${visualStatus}`}
                  title={`Table ${table.table_number} (${table.seating_capacity} seats) — ${visualStatus}`}
                >
                  <span className="table-num">T{table.table_number}</span>
                  <span className="table-cap">{table.seating_capacity} seats</span>
                </button>
              );
            })}
          </div>
        </>
      )}

      {selectedTable && (
        <form className="selected-booking-box" onSubmit={handleConfirmBooking}>
          <div className="selected-summary">
            <strong>
              Selected: Table #{selectedTable.table_number} ({selectedTable.seating_capacity} seats)
            </strong>
            <span>
              {reservationDate} at {reservationTime} · {partySize} guest(s)
            </span>
          </div>
          <div className="booking-inputs">
            <input
              type="text"
              placeholder="Your name"
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              required
              minLength={2}
            />
            <input
              type="tel"
              placeholder="Phone (+91...)"
              value={customerPhone}
              onChange={(e) => setCustomerPhone(e.target.value)}
              required
              minLength={10}
            />
            <button type="submit" className="btn-primary" disabled={bookingBusy}>
              {bookingBusy ? 'Booking...' : 'Confirm Table'}
            </button>
          </div>
          <p className="muted tiny">
            Or simply tell the Voice Receptionist on the left to confirm this table for you.
          </p>
        </form>
      )}

      {bookingMessage && <div className="success-banner">{bookingMessage}</div>}
      {bookingError && <div className="error-banner">{bookingError}</div>}
    </section>
  );
}
