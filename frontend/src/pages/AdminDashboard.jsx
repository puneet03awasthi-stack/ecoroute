import React, { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import MapView from '../components/Map/MapView'
import OrderList from '../components/Orders/OrderList'
import OrderForm from '../components/Orders/OrderForm'
import DriverList from '../components/Drivers/DriverList'
import MetricsPanel from '../components/ML/MetricsPanel'
import { getOrders, getDrivers, optimizeRoutes, createOrder } from '../api/client'

function AdminDashboard() {
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('orders')
  const [orders, setOrders] = useState([])
  const [drivers, setDrivers] = useState([])
  const [assignments, setAssignments] = useState([])
  const [mlMetadata, setMlMetadata] = useState(null)
  const [loading, setLoading] = useState(false)
  const [optimizing, setOptimizing] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [error, setError] = useState(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const [ordersRes, driversRes] = await Promise.all([
        getOrders(),
        getDrivers(),
      ])
      setOrders(ordersRes.data)
      setDrivers(driversRes.data)
    } catch (err) {
      setError('Failed to fetch data. Is the backend running?')
    }
    setLoading(false)
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const handleOptimize = async () => {
    setOptimizing(true)
    setError(null)
    try {
      const res = await optimizeRoutes()
      setAssignments(res.data.assignments)
      setMlMetadata(res.data.ml_metadata)
      await fetchData() // Refresh orders (status changed to assigned)
    } catch (err) {
      setError(err.response?.data?.detail || 'Optimization failed')
    }
    setOptimizing(false)
  }

  const handleCreateOrder = async (orderData) => {
    try {
      await createOrder(orderData)
      setShowForm(false)
      await fetchData()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create order')
    }
  }

  return (
    <div className="app">
      {/* Sidebar */}
      <div className="sidebar">
        <div className="sidebar-header">
          <h1>EcoRoute Admin</h1>
          <p>Intelligent Delivery Optimizer</p>
        </div>

        <div className="sidebar-nav">
          <button
            className={activeTab === 'orders' ? 'active' : ''}
            onClick={() => setActiveTab('orders')}
          >
            Orders
          </button>
          <button
            className={activeTab === 'drivers' ? 'active' : ''}
            onClick={() => setActiveTab('drivers')}
          >
            Drivers
          </button>
        </div>

        <div className="sidebar-content">
          {loading ? (
            <div className="loading">Loading...</div>
          ) : activeTab === 'orders' ? (
            <>
              <div style={{ marginBottom: 12, display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>
                  {orders.length} Orders
                </span>
                <button className="btn btn-primary btn-sm" onClick={() => setShowForm(!showForm)}>
                  {showForm ? 'Cancel' : '+ New Order'}
                </button>
              </div>
              {showForm && <OrderForm onSubmit={handleCreateOrder} />}
              <OrderList orders={orders} />
            </>
          ) : (
            <DriverList drivers={drivers} />
          )}
        </div>
      </div>

      {/* Main Area */}
      <div className="main-area">
        <div className="toolbar">
          <div>
            {error && <span style={{ color: '#e53e3e', fontSize: '0.85rem' }}>{error}</span>}
          </div>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <button className="btn" onClick={() => navigate('/')} style={{ background: '#edf2f7' }}>
              Switch Role
            </button>
            <button
              className="btn btn-primary"
              onClick={handleOptimize}
              disabled={optimizing}
            >
              {optimizing ? 'Optimizing...' : 'Optimize Routes'}
            </button>
          </div>
        </div>

        <div className="map-container">
          <MapView
            orders={orders}
            drivers={drivers}
            assignments={assignments}
          />
        </div>

        {mlMetadata && <MetricsPanel metadata={mlMetadata} assignments={assignments} />}
      </div>
    </div>
  )
}

export default AdminDashboard
