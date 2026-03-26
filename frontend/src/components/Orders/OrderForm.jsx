import React, { useState } from 'react'

const KANPUR_PRESETS = [
  { label: 'HBTU Campus', lat: 26.4499, lng: 80.3319 },
  { label: 'Kanpur Central', lat: 26.4535, lng: 80.3507 },
  { label: 'Z Square Mall', lat: 26.4605, lng: 80.3498 },
  { label: 'Phool Bagh', lat: 26.4609, lng: 80.3295 },
  { label: 'Nawabganj', lat: 26.4484, lng: 80.3423 },
  { label: 'Swaroop Nagar', lat: 26.4700, lng: 80.3400 },
  { label: 'Govind Nagar', lat: 26.4700, lng: 80.3100 },
  { label: 'Kakadeo', lat: 26.4800, lng: 80.3200 },
]

function OrderForm({ onSubmit }) {
  const [form, setForm] = useState({
    customer_name: '',
    customer_phone: '',
    pickup_address: '',
    pickup_lat: '',
    pickup_lng: '',
    dropoff_address: '',
    dropoff_lat: '',
    dropoff_lng: '',
    package_weight_kg: 1.0,
    priority: 0,
  })

  const handleChange = (e) => {
    const { name, value } = e.target
    setForm(prev => ({ ...prev, [name]: value }))
  }

  const applyPreset = (field, preset) => {
    if (field === 'pickup') {
      setForm(prev => ({
        ...prev,
        pickup_address: `${preset.label}, Kanpur`,
        pickup_lat: preset.lat,
        pickup_lng: preset.lng,
      }))
    } else {
      setForm(prev => ({
        ...prev,
        dropoff_address: `${preset.label}, Kanpur`,
        dropoff_lat: preset.lat,
        dropoff_lng: preset.lng,
      }))
    }
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    onSubmit({
      ...form,
      pickup_lat: parseFloat(form.pickup_lat),
      pickup_lng: parseFloat(form.pickup_lng),
      dropoff_lat: parseFloat(form.dropoff_lat),
      dropoff_lng: parseFloat(form.dropoff_lng),
      package_weight_kg: parseFloat(form.package_weight_kg),
      priority: parseInt(form.priority),
    })
  }

  return (
    <form onSubmit={handleSubmit} className="card" style={{ marginBottom: 16 }}>
      <div className="card-title">New Delivery Order</div>

      <div className="form-group">
        <label>Customer Name</label>
        <input name="customer_name" value={form.customer_name} onChange={handleChange} required />
      </div>

      <div className="form-group">
        <label>Phone</label>
        <input name="customer_phone" value={form.customer_phone} onChange={handleChange} />
      </div>

      <div className="form-group">
        <label>Pickup Location</label>
        <select onChange={(e) => applyPreset('pickup', KANPUR_PRESETS[e.target.value])}>
          <option value="">-- Quick select --</option>
          {KANPUR_PRESETS.map((p, i) => <option key={i} value={i}>{p.label}</option>)}
        </select>
        <input name="pickup_address" value={form.pickup_address} onChange={handleChange} placeholder="Address" required style={{ marginTop: 4 }} />
        <div style={{ display: 'flex', gap: 4, marginTop: 4 }}>
          <input name="pickup_lat" value={form.pickup_lat} onChange={handleChange} placeholder="Lat" required style={{ width: '50%' }} />
          <input name="pickup_lng" value={form.pickup_lng} onChange={handleChange} placeholder="Lng" required style={{ width: '50%' }} />
        </div>
      </div>

      <div className="form-group">
        <label>Dropoff Location</label>
        <select onChange={(e) => applyPreset('dropoff', KANPUR_PRESETS[e.target.value])}>
          <option value="">-- Quick select --</option>
          {KANPUR_PRESETS.map((p, i) => <option key={i} value={i}>{p.label}</option>)}
        </select>
        <input name="dropoff_address" value={form.dropoff_address} onChange={handleChange} placeholder="Address" required style={{ marginTop: 4 }} />
        <div style={{ display: 'flex', gap: 4, marginTop: 4 }}>
          <input name="dropoff_lat" value={form.dropoff_lat} onChange={handleChange} placeholder="Lat" required style={{ width: '50%' }} />
          <input name="dropoff_lng" value={form.dropoff_lng} onChange={handleChange} placeholder="Lng" required style={{ width: '50%' }} />
        </div>
      </div>

      <div style={{ display: 'flex', gap: 8 }}>
        <div className="form-group" style={{ flex: 1 }}>
          <label>Weight (kg)</label>
          <input name="package_weight_kg" type="number" step="0.1" min="0.1" value={form.package_weight_kg} onChange={handleChange} />
        </div>
        <div className="form-group" style={{ flex: 1 }}>
          <label>Priority</label>
          <select name="priority" value={form.priority} onChange={handleChange}>
            <option value={0}>Normal</option>
            <option value={1}>High</option>
            <option value={2}>Urgent</option>
          </select>
        </div>
      </div>

      <button type="submit" className="btn btn-primary" style={{ width: '100%' }}>
        Create Order
      </button>
    </form>
  )
}

export default OrderForm
