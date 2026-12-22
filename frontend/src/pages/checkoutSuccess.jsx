import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, formatPrice } from '../api'

// Stripe tells our server about the payment through a webhook, which can take a few seconds.
// So this page asks the server for the order status until it changes from "pending".
export default function CheckoutSuccess() {
  const [params] = useSearchParams()
  const orderId = params.get('order_id')
  const [order, setOrder] = useState(null)
  const [error, setError] = useState('')
  const [gaveUp, setGaveUp] = useState(false)

  useEffect(() => {
    if (!orderId) return undefined
    let cancelled = false
    let attempts = 0

    async function check() {
      try {
        const latest = await api(`/orders/${orderId}`)
        if (cancelled) return
        setOrder(latest)
        if (latest.status !== 'pending') return
      } catch (e) {
        if (!cancelled) setError(e.message)
        return
      }
      attempts += 1
      if (attempts >= 15) {
        if (!cancelled) setGaveUp(true)
        return
      }
      setTimeout(check, 2000)
    }

    check()
    return () => {
      cancelled = true
    }
  }, [orderId])

  if (!orderId) return <p>No order was specified.</p>
  if (error) return <p className="text-red-600">{error}</p>
  if (!order) return <p className="text-gray-500">Checking your payment...</p>

  const paid = order.status !== 'pending' && order.status !== 'cancelled'

  return (
    <div className="mx-auto max-w-lg rounded-lg border bg-white p-6 text-center">
      {paid && (
        <>
          <h1 className="mb-2 text-2xl font-bold text-green-700">Thank you, payment received</h1>
          <p className="text-gray-700">
            Order #{order.id} ({formatPrice(order.total_pence)}) is confirmed and we will prepare it for delivery.
          </p>
        </>
      )}
      {!paid && order.status === 'pending' && (
        <>
          <h1 className="mb-2 text-2xl font-bold">Confirming your payment...</h1>
          <p className="text-gray-700">
            {gaveUp
              ? 'This is taking longer than usual. Your payment is safe: check My orders in a minute.'
              : 'This only takes a few seconds.'}
          </p>
        </>
      )}
      {order.status === 'cancelled' && (
        <p className="text-red-700">Order #{order.id} was cancelled. If you were charged, please contact us.</p>
      )}
      <Link to="/orders" className="mt-4 inline-block text-amber-700 underline">
        View my orders
      </Link>
    </div>
  )
}
