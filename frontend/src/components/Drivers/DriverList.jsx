import React from 'react'

function DriverList({ drivers = [] }) {
  if (drivers.length === 0) {
    return <p style={{ fontSize: '0.85rem', color: '#718096' }}>No drivers registered.</p>
  }

  return (
    <div>
      {drivers.map((driver) => (
        <div key={driver.id} className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <div className="card-title">{driver.name}</div>
              <div className="card-meta">
                {driver.vehicle_type} | {driver.capacity_kg} kg capacity
              </div>
              <div className="card-meta">{driver.email}</div>
              {driver.current_lat && (
                <div className="card-meta">
                  Location: {Number(driver.current_lat).toFixed(4)}, {Number(driver.current_lng).toFixed(4)}
                </div>
              )}
            </div>
            <div>
              <span
                style={{
                  width: 10,
                  height: 10,
                  borderRadius: '50%',
                  background: driver.is_active ? '#38a169' : '#a0aec0',
                  display: 'inline-block',
                }}
              />
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

export default DriverList
