import React from 'react'
import { useNavigate } from 'react-router-dom'

function RoleSelector() {
  const navigate = useNavigate()

  return (
    <div className="role-selector">
      <h1>EcoRoute</h1>
      <p>Intelligent Delivery Optimizer</p>

      <div className="role-cards">
        <div className="role-card" onClick={() => navigate('/admin')}>
          <div style={{ fontSize: '2.5rem' }}>&#9881;</div>
          <h3>Admin</h3>
          <p>Manage orders, view optimized routes, monitor ML metrics</p>
        </div>

        <div className="role-card" onClick={() => navigate('/driver')}>
          <div style={{ fontSize: '2.5rem' }}>&#128666;</div>
          <h3>Driver</h3>
          <p>View assigned deliveries, follow optimized route</p>
        </div>
      </div>
    </div>
  )
}

export default RoleSelector
