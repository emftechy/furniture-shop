import { useEffect, useState } from 'react'
import { api, formatPrice } from '../../api'
import { secondaryButton } from '../../ui'

const PAGE_SIZE = 10
const STATUSES = ['pending', 'paid', 'shipped', 'delivered', 'cancelled']
const NEXT = {
  pending: ['cancelled'],
  paid: ['shipped', 'cancelled'],
  shipped: ['delivered'],
  delivered: [],
  cancelled: [],
}
const statusStyle = {
  pending: 'bg-yellow-100 text-yellow-800',
  paid: 'bg-blue-100 text-blue-800',
  shipped: 'bg-indigo-100 text-indigo-800',
  delivered: 'bg-green-100 text-green-800',
  cancelled: 'bg-red-100 text-red-800',
}

export default function AdminOrders() {
  const [orders, setOrders] = useState([])
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  useEffect(() => {
    setLoading(true)
    const query = new URLSearchParams({ page, page_size: PAGE_SIZE })
    if (status) query.set('status', status)
    api(`/admin/orders?${query}`)
      .then((data) => {
        setOrders(data)
        setError('')
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [status, page])

  async function changeStatus(order, next) {
    if (next === 'cancelled') {
      const refundNote =
        order.status === 'paid' ? '\n\nThis order is already paid. Refund it separately in the Stripe dashboard.' : ''
      if (!window.confirm(`Cancel order #${order.id}? The stock will be put back.${refundNote}`)) return
    }
    setBusyId(order.id)
    setError('')
    try {
      const updated = await api(`/admin/orders/${order.id}/status`, { method: 'PATCH', body: { status: next } })
      setOrders((list) => list.map((o) => (o.id === updated.id ? updated : o)))
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <label className="text-sm text-gray-700" htmlFor="statusFilter">
          Status
        </label>
        <select
          id="statusFilter"
          className="rounded-md border border-gray-300 bg-white px-2 py-1.5 text-sm"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value)
            setPage(1)
          }}
        >
          <option value="">All</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      {error && <p className="mb-3 text-red-600">{error}</p>}
      {loading && <p className="text-gray-500">Loading...</p>}
      {!loading && orders.length === 0 && <p className="text-gray-600">No orders found.</p>}

      <div className="space-y-4">
        {orders.map((order) => (
          <article key={order.id} className="rounded-lg border bg-white p-4">
            <header className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-semibold">Order #{order.id}</h2>
                <p className="text-sm text-gray-500">
                  {new Date(order.created_at).toLocaleString('en-GB')}
                  {order.paid_at && ` · paid ${new Date(order.paid_at).toLocaleString('en-GB')}`}
                </p>
              </div>
              <span className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${statusStyle[order.status] || ''}`}>
                {order.status}
              </span>
            </header>

            <p className="mt-2 text-sm text-gray-700">
              {order.full_name}, {order.address_line1}
              {order.address_line2 ? `, ${order.address_line2}` : ''}, {order.city} {order.postcode},{' '}
              {order.country}
              {order.phone ? ` · ${order.phone}` : ''}
            </p>

            <ul className="mt-2 space-y-1 text-sm">
              {order.items.map((item, i) => (
                <li key={i} className="flex justify-between gap-2">
                  <span>
                    {item.product_name} x {item.quantity}
                  </span>
                  <span>{formatPrice(item.unit_price_pence * item.quantity)}</span>
                </li>
              ))}
            </ul>

            <footer className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t pt-3">
              <div className="flex flex-wrap gap-2">
                {NEXT[order.status].map((next) => (
                  <button
                    key={next}
                    className={secondaryButton}
                    disabled={busyId === order.id}
                    onClick={() => changeStatus(order, next)}
                  >
                    Mark {next}
                  </button>
                ))}
              </div>
              <span className="font-bold">{formatPrice(order.total_pence)}</span>
            </footer>
          </article>
        ))}
      </div>

      <div className="mt-4 flex items-center gap-3">
        <button className={secondaryButton} disabled={page === 1 || loading} onClick={() => setPage(page - 1)}>
          Previous
        </button>
        <span className="text-sm text-gray-600">Page {page}</span>
        <button
          className={secondaryButton}
          disabled={orders.length < PAGE_SIZE || loading}
          onClick={() => setPage(page + 1)}
        >
          Next
        </button>
      </div>
    </div>
  )
}
