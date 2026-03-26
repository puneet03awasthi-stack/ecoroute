import React, { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { MapContainer, TileLayer, Marker, Popup, Polyline } from 'react-leaflet'
import L from 'leaflet'
import { getDrivers, getDriverAssignment, updateOrderStatus } from '../api/client'

// Fix Leaflet default marker icon
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const driverIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
})

const stopIcon = new L.Icon({
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
})

const KANPUR_CENTER = [26.4499, 80.3319]

function DriverSelector({ drivers, loading, onSelect, onBack }) {
  return (
    <div className="role-selector">
      <h1>EcoRoute Driver</h1>
      <p>Select your profile</p>
      {loading ? (
        <div className="loading">Loading drivers...</div>
      ) : (
        <div className="role-cards" style={{ flexWrap: 'wrap', justifyContent: 'center' }}>
          {drivers.map(d => (
            <div key={d.id} className="role-card" onClick={() => onSelect(d)}>
              <div style={{ fontSize: '2rem' }}>
                {d.vehicle_type === 'bike' ? String.fromCodePoint(0x1F6B2) :
                 d.vehicle_type === 'truck' ? String.fromCodePoint(0x1F69A) :
                 String.fromCodePoint(0x1F690)}
              </div>
              <h3>{d.name}</h3>
              <p>{d.vehicle_type}</p>
            </div>
          ))}
          {drivers.length === 0 && <p>No active drivers. Add drivers from Admin.</p>}
        </div>
      )}
      <button className="btn" onClick={onBack} style={{ marginTop: 20, background: '#edf2f7' }}>
        Back
      </button>
    </div>
  )
}

function DriverView() {
  const navigate = useNavigate()
  const [drivers, setDrivers] = useState([])
  const [selectedDriver, setSelectedDriver] = useState(null)
  const [assignment, setAssignment] = useState(null)
  const [completedStops, setCompletedStops] = useState(new Set())
  const [loading, setLoading] = useState(true)
  const [loadingAssignment, setLoadingAssignment] = useState(false)
  const [error, setError] = useState(null)
  const [actionLoading, setActionLoading] = useState(null)

  useEffect(() => {
    const fetchDrivers = async () => {
      try {
        const res = await getDrivers({ active_only: true })
        setDrivers(res.data)
      } catch (err) {
        setError('Failed to load drivers')
      }
      setLoading(false)
    }
    fetchDrivers()
  }, [])

  const selectDriver = async (driver) => {
    setSelectedDriver(driver)
    setCompletedStops(new Set())
    setError(null)
    setLoadingAssignment(true)
    try {
      const res = await getDriverAssignment(driver.id)
      setAssignment(res.data)
    } catch (err) {
      setAssignment(null)
      if (err.response?.status === 404) {
        setError('No active assignment for this driver. Run optimization from Admin first.')
      }
    }
    setLoadingAssignment(false)
  }

  const handleMarkStop = async (waypoint, index) => {
    setActionLoading(index)
    try {
      const newStatus = waypoint.type === 'pickup' ? 'in_transit' : 'delivered'
      await updateOrderStatus(waypoint.order_id, newStatus)
      setCompletedStops(prev => {
        const next = new Set(prev)
        next.add(index)
        return next
      })
    } catch (err) {
      setError('Failed to update status')
    }
    setActionLoading(null)
  }

  // If no driver selected, show the selector
  if (!selectedDriver) {
    return (
      <DriverSelector
        drivers={drivers}
        loading={loading}
        onSelect={selectDriver}
        onBack={() => navigate('/')}
      />
    )
  }

  const waypoints = assignment?.route?.waypoints || []
  const allCompleted = waypoints.length > 0 && completedStops.size === waypoints.length
  const nextStopIndex = waypoints.findIndex((_, i) => !completedStops.has(i))

  // Build route line from remaining stops only
  const routeCoords = []
  const driverLat = Number(selectedDriver.current_lat)
  const driverLng = Number(selectedDriver.current_lng)

  if (driverLat && driverLng) {
    routeCoords.push([driverLat, driverLng])
  }
  waypoints.forEach((w, i) => {
    if (!completedStops.has(i)) {
      routeCoords.push([w.lat, w.lng])
    }
  })

  const center = (driverLat && driverLng) ? [driverLat, driverLng] : KANPUR_CENTER

  return (
    <div className="driver-view">
      <div className="driver-header">
        <div>
          <h2>{selectedDriver.name}</h2>
          <span style={{ fontSize: '0.8rem', opacity: 0.8 }}>
            {selectedDriver.vehicle_type}
            {assignment && !allCompleted && ` | ${waypoints.length - completedStops.size} stops remaining`}
            {allCompleted && ' | All done!'}
            {!assignment && !loadingAssignment && ' | No assignment'}
          </span>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn" onClick={() => { setSelectedDriver(null); setAssignment(null); setError(null) }}
            style={{ background: 'rgba(255,255,255,0.2)', color: '#fff' }}>
            Switch Driver
          </button>
          <button className="btn" onClick={() => navigate('/')}
            style={{ background: 'rgba(255,255,255,0.2)', color: '#fff' }}>
            Home
          </button>
        </div>
      </div>

      {error && (
        <div style={{ padding: 12, background: '#fef3c7', color: '#92400e', fontSize: '0.85rem' }}>
          {error}
        </div>
      )}

      {allCompleted && (
        <div style={{ padding: 16, background: '#d1fae5', color: '#065f46', textAlign: 'center', fontWeight: 600 }}>
          All deliveries completed! Great job.
        </div>
      )}

      {loadingAssignment && (
        <div style={{ padding: 16, textAlign: 'center', color: '#718096' }}>
          Loading assignment...
        </div>
      )}

      {/* Map */}
      <div style={{ flex: 1 }}>
        <MapContainer center={center} zoom={13} style={{ height: '100%', width: '100%' }}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {/* Driver position */}
          {driverLat > 0 && driverLng > 0 && (
            <Marker position={[driverLat, driverLng]} icon={driverIcon}>
              <Popup>You are here</Popup>
            </Marker>
          )}

          {/* Waypoint markers */}
          {waypoints.map((w, i) => {
            const isDone = completedStops.has(i)
            return (
              <Marker
                key={`stop-${i}`}
                position={[w.lat, w.lng]}
                icon={stopIcon}
                opacity={isDone ? 0.3 : 1}
              >
                <Popup>
                  <strong>Stop {w.sequence}</strong>
                  {isDone && <span style={{ color: '#38a169' }}> (Done)</span>}
                  <br />
                  {w.type === 'pickup' ? 'Pick up' : 'Drop off'}<br />
                  {w.address}<br />
                  ETA: {w.eta_minutes} min
                </Popup>
              </Marker>
            )
          })}

          {/* Route line */}
          {routeCoords.length > 1 && (
            <Polyline positions={routeCoords} color="#3182ce" weight={4} opacity={0.8} />
          )}
        </MapContainer>
      </div>

      {/* Next stop action banner */}
      {nextStopIndex >= 0 && !allCompleted && (
        <div style={{
          padding: '12px 20px',
          background: '#ebf8ff',
          borderTop: '1px solid #bee3f8',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}>
          <div>
            <div style={{ fontSize: '0.75rem', color: '#2b6cb0', fontWeight: 600 }}>NEXT STOP</div>
            <div style={{ fontSize: '0.9rem', fontWeight: 500 }}>
              {waypoints[nextStopIndex].type === 'pickup' ? 'Pick up at ' : 'Drop off at '}
              {waypoints[nextStopIndex].address}
            </div>
            <div style={{ fontSize: '0.75rem', color: '#718096' }}>
              ETA: {waypoints[nextStopIndex].eta_minutes} min
            </div>
          </div>
          <button
            className={`btn ${waypoints[nextStopIndex].type === 'pickup' ? 'btn-primary' : 'btn-success'}`}
            onClick={() => handleMarkStop(waypoints[nextStopIndex], nextStopIndex)}
            disabled={actionLoading === nextStopIndex}
          >
            {actionLoading === nextStopIndex ? 'Updating...' :
              waypoints[nextStopIndex].type === 'pickup' ? 'Mark Picked Up' : 'Mark Delivered'}
          </button>
        </div>
      )}

      {/* Stop checklist */}
      {waypoints.length > 0 && (
        <div className="stop-list">
          <div style={{ fontWeight: 600, marginBottom: 8, fontSize: '0.85rem' }}>
            Route — {assignment?.route?.total_distance_m
              ? (assignment.route.total_distance_m / 1000).toFixed(1) : '?'} km
            {' '}| ~{assignment?.route?.total_eta_minutes || '?'} min
          </div>
          {waypoints.map((w, i) => {
            const isDone = completedStops.has(i)
            const isNext = i === nextStopIndex
            return (
              <div key={i} className={`stop-item ${isNext ? 'active' : ''}`}
                style={{ opacity: isDone ? 0.5 : 1 }}>
                <div className="stop-number" style={{
                  background: isDone ? '#38a169' : isNext ? '#3182ce' : '#e2e8f0',
                  color: isDone || isNext ? '#fff' : '#4a5568',
                }}>
                  {isDone ? '\u2713' : w.sequence}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{
                    fontSize: '0.8rem', fontWeight: 500,
                    textDecoration: isDone ? 'line-through' : 'none',
                  }}>
                    {w.type === 'pickup' ? 'Pick up' : 'Drop off'}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#718096' }}>{w.address}</div>
                </div>
                <div style={{ fontSize: '0.75rem', color: '#4a5568' }}>
                  {isDone ? 'Done' : `${w.eta_minutes} min`}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

export default DriverView
