import React, { useState } from 'react'

const FILTERS = [
  { label: 'Active', filter: (o) => !['delivered', 'cancelled'].includes(o.status) },
  { label: 'Delivered', filter: (o) => o.status === 'delivered' },
  { label: 'All', filter: () => true },
]

function OrderList({ orders = [], onStatusChange }) {
  const [activeFilter, setActiveFilter] = useState(0)

  const filtered = orders.filter(FILTERS[activeFilter].filter)

  return (
    <div>
      {/* Filter tabs */}
      <div style={{ display: 'flex', gap: 4, marginBottom: 12 }}>
        {FILTERS.map((f, i) => {
          const count = orders.filter(f.filter).length
          return (
            <button
              key={i}
              onClick={() => setActiveFilter(i)}
              className="btn btn-sm"
              style={{
                background: activeFilter === i ? '#3182ce' : '#edf2f7',
                color: activeFilter === i ? '#fff' : '#4a5568',
              }}
            >
              {f.label} ({count})
            </button>
          )
        })}
      </div>

      {filtered.length === 0 ? (
        <p style={{ fontSize: '0.85rem', color: '#718096' }}>
          {activeFilter === 0 ? 'No active orders.' : 'No orders found.'}
        </p>
      ) : (
        filtered.map((order) => (
          <div key={order.id} className="card" style={{
            opacity: order.status === 'delivered' ? 0.6 : 1,
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
              <div className="card-title">{order.customer_name}</div>
              <span className={`badge badge-${order.status}`}>{order.status}</span>
            </div>
            <div className="card-meta">
              <div>From: {order.pickup_address}</div>
              <div>To: {order.dropoff_address}</div>
              <div style={{ marginTop: 4 }}>
                {order.package_weight_kg} kg
                {order.priority > 0 && (
                  <span style={{ marginLeft: 8, color: order.priority === 2 ? '#e53e3e' : '#d69e2e' }}>
                    {order.priority === 2 ? 'URGENT' : 'HIGH'}
                  </span>
                )}
              </div>
            </div>
          </div>
        ))
      )}
    </div>
  )
}

export default OrderList
