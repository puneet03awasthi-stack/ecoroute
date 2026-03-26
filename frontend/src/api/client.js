import axios from 'axios'

const API_BASE = '/api/v1'

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
})

// Orders
export const createOrder = (data) => api.post('/orders/', data)
export const getOrders = (params) => api.get('/orders/', { params })
export const getOrder = (id) => api.get(`/orders/${id}`)
export const updateOrderStatus = (id, status) => api.patch(`/orders/${id}/status`, { status })
export const deleteOrder = (id) => api.delete(`/orders/${id}`)

// Drivers
export const createDriver = (data) => api.post('/drivers/', data)
export const getDrivers = (params) => api.get('/drivers/', { params })
export const getDriver = (id) => api.get(`/drivers/${id}`)
export const updateDriverLocation = (id, lat, lng) => api.patch(`/drivers/${id}/location`, { lat, lng })

// Routes & Optimization
export const optimizeRoutes = () => api.post('/routes/optimize')
export const getDriverAssignment = (driverId) => api.get(`/routes/assignments/${driverId}`)
export const getAssignments = (params) => api.get('/routes/assignments', { params })

export default api
