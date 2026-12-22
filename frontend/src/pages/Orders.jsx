import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api, formatPrice } from '../api'
import { primaryButton } from '../ui'

const statusStyle = {
  pending: 'bg-yellow-100 text-yellow-800',
  paid: 'bg-blue-100 text-blue-800',
  shipped: 'bg-indigo-100 text-indigo-800',
  delivered: 'bg-green-100 text-green-800',
  cancelled: 'bg-red-100 text-red-800',
}

export default function Orders() {
  const location = useLocation()
  const placedId = location.state?.placedId
  const payError = location.state?.payError
  const [payingId, setPayingId] = useState(null)
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/orders')
      .then(setOrders)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  async function payNow(orderId) {
    setPayingId(orderId)
    setError('')
    try {
      const { checkout_url: checkoutUrl } = await api(`/orders/${orderId}/pay`, { method: 'POST' })
      window.location.href = checkoutUrl
    } catch (e) {
      setError(e.message)
      setPayingId(null)
    }
  }

  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">My orders</h1>

      {placedId && (
        <p className="mb-4 rounded-md border border-yellow-200 bg-yellow-50 p-3 text-yellow-800">
          Order #{placedId} has been placed and is waiting for payment.
          {payError ? ` We could not open the payment page (${payError}). Please try "Pay now" below.` : ''}
        </p>
      )}

      {loading && <p className="text-gray-500">Loading...</p>}
      {error && <p className="text-red-600">{error}</p>}
      {!loading && !error && orders.length === 0 && (
        <p className="text-gray-600">
          You have not placed any orders yet.{' '}
          <Link to="/" className="text-amber-700 underline">
            Start shopping
          </Link>
        </p>
      )}

      <div className="space-y-4">
        {orders.map((order) => (
          <article key={order.id} className="rounded-lg border bg-white p-4">
            <header className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-semibold">Order #{order.id}</h2>
                <p className="text-sm text-gray-500">
                  {new Date(order.created_at).toLocaleDateString('en-GB', {
                    day: 'numeric',
                    month: 'long',
                    year: 'numeric',
                  })}
                </p>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${statusStyle[order.status] || ''}`}
              >
                {order.status}
              </span>
            </header>

            <ul className="mt-3 space-y-1 text-sm">
              {order.items.map((item, index) => (
                <li key={index} className="flex justify-between gap-2">
                  <span>
                    {item.product_name} x {item.quantity}
                  </span>
                  <span>{formatPrice(item.unit_price_pence * item.quantity)}</span>
                </li>
              ))}
            </ul>

            {order.status === 'pending' && (
              <div className="mt-3">
                <button className={primaryButton} disabled={payingId === order.id} onClick={() => payNow(order.id)}>
                  {payingId === order.id ? 'Opening payment...' : 'Pay now'}
                </button>
                <span className="ml-3 text-xs text-gray-500">
                  Unpaid orders are cancelled automatically after about 30 minutes.
                </span>
              </div>
            )}

            <footer className="mt-3 flex flex-wrap justify-between gap-2 border-t pt-3 text-sm">
              <span className="text-gray-500">
                Deliver to {order.full_name}, {order.address_line1}, {order.city} {order.postcode}
              </span>
              <span className="font-bold">{formatPrice(order.total_pence)}</span>
            </footer>
          </article>
        ))}
      </div>
    </div>
  )
}
