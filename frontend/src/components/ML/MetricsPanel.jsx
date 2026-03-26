import React from 'react'

function MetricsPanel({ metadata, assignments = [] }) {
  if (!metadata) return null

  const clustering = metadata.clustering || {}
  const eta = metadata.eta_model || {}

  // Calculate totals from assignments
  const totalDistance = assignments.reduce((sum, a) => sum + (a.route?.total_distance_m || 0), 0)
  const totalOrders = assignments.reduce((sum, a) => sum + (a.order_ids?.length || 0), 0)

  return (
    <div className="metrics-panel">
      <div style={{ fontSize: '0.8rem', fontWeight: 600, marginBottom: 10, color: '#4a5568' }}>
        ML OPTIMIZATION METRICS
      </div>
      <div className="metrics-grid">
        <div className="metric-item">
          <div className="metric-value">{clustering.k || '-'}</div>
          <div className="metric-label">Clusters</div>
        </div>
        <div className="metric-item">
          <div className="metric-value">{clustering.silhouette_score?.toFixed(2) || '-'}</div>
          <div className="metric-label">Silhouette Score</div>
        </div>
        <div className="metric-item">
          <div className="metric-value">{eta.mae || '-'}</div>
          <div className="metric-label">ETA MAE (min)</div>
        </div>
        <div className="metric-item">
          <div className="metric-value">{eta.r2?.toFixed(2) || '-'}</div>
          <div className="metric-label">ETA R-squared</div>
        </div>
        <div className="metric-item">
          <div className="metric-value">{totalOrders}</div>
          <div className="metric-label">Orders Assigned</div>
        </div>
        <div className="metric-item">
          <div className="metric-value">{(totalDistance / 1000).toFixed(1)} km</div>
          <div className="metric-label">Total Distance</div>
        </div>
      </div>
    </div>
  )
}

export default MetricsPanel
