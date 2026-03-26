import React from 'react'
import { MapContainer, TileLayer, Marker, Popup, Polyline, CircleMarker } from 'react-leaflet'
import L from 'leaflet'

// Fix Leaflet default marker icon issue with bundlers
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

// Cluster colors for visual differentiation
const CLUSTER_COLORS = [
  '#e53e3e', '#3182ce', '#38a169', '#d69e2e', '#805ad5',
  '#dd6b20', '#319795', '#d53f8c', '#2b6cb0', '#c05621',
]

const driverIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
})

function MapView({ orders = [], drivers = [], assignments = [] }) {
  // Default center: Kanpur
  const center = [26.4499, 80.3319]

  // Build a map of order_id -> cluster_id from assignments
  const orderClusterMap = {}
  assignments.forEach((a) => {
    a.order_ids?.forEach((oid) => {
      orderClusterMap[oid] = a.cluster_id
    })
  })

  return (
    <MapContainer center={center} zoom={13} style={{ height: '100%', width: '100%' }}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      {/* Order markers (hide delivered/cancelled) */}
      {orders.filter(o => !['delivered', 'cancelled'].includes(o.status)).map((order) => {
        const clusterId = orderClusterMap[order.id]
        const color = clusterId !== undefined
          ? CLUSTER_COLORS[clusterId % CLUSTER_COLORS.length]
          : '#a0aec0' // Gray for unassigned

        return (
          <React.Fragment key={order.id}>
            {/* Pickup */}
            <CircleMarker
              center={[order.pickup_lat, order.pickup_lng]}
              radius={7}
              pathOptions={{ color, fillColor: color, fillOpacity: 0.8 }}
            >
              <Popup>
                <strong>Pickup</strong><br />
                {order.pickup_address}<br />
                Customer: {order.customer_name}<br />
                Status: <span className={`badge badge-${order.status}`}>{order.status}</span>
              </Popup>
            </CircleMarker>

            {/* Dropoff */}
            <CircleMarker
              center={[order.dropoff_lat, order.dropoff_lng]}
              radius={7}
              pathOptions={{ color, fillColor: color, fillOpacity: 0.4, dashArray: '4' }}
            >
              <Popup>
                <strong>Dropoff</strong><br />
                {order.dropoff_address}<br />
                Customer: {order.customer_name}<br />
                Weight: {order.package_weight_kg} kg
              </Popup>
            </CircleMarker>
          </React.Fragment>
        )
      })}

      {/* Driver markers */}
      {drivers.map((driver) => (
        driver.current_lat && (
          <Marker
            key={driver.id}
            position={[driver.current_lat, driver.current_lng]}
            icon={driverIcon}
          >
            <Popup>
              <strong>{driver.name}</strong><br />
              {driver.vehicle_type} | {driver.is_active ? 'Active' : 'Inactive'}
            </Popup>
          </Marker>
        )
      ))}

      {/* Route polylines from assignments */}
      {assignments.map((assignment, idx) => {
        const waypoints = assignment.route?.waypoints || []
        if (waypoints.length < 2) return null

        // Find driver location to start the route
        const driver = drivers.find(d => d.id === assignment.driver_id)
        const routePoints = []
        if (driver?.current_lat) {
          routePoints.push([driver.current_lat, driver.current_lng])
        }
        waypoints.forEach(w => routePoints.push([w.lat, w.lng]))

        const color = CLUSTER_COLORS[assignment.cluster_id % CLUSTER_COLORS.length]

        return (
          <Polyline
            key={idx}
            positions={routePoints}
            color={color}
            weight={3}
            opacity={0.7}
            dashArray="8"
          />
        )
      })}
    </MapContainer>
  )
}

export default MapView
