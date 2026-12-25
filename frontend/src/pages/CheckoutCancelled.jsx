import { Link, useSearchParams } from 'react-router-dom'

export default function CheckoutCancelled() {
  const [params] = useSearchParams()
  const orderId = params.get('order_id')
  return (
    <div className="mx-auto max-w-lg rounded-lg border bg-white p-6 text-center">
      <h1 className="mb-2 text-2xl font-bold">Payment cancelled</h1>
      <p className="text-gray-700">
        You have not been charged.{orderId ? ` Order #${orderId} is still waiting for payment.` : ''} You can pay
        for it from your orders page.
      </p>
      <Link to="/orders" className="mt-4 inline-block text-amber-700 underline">
        Go to my orders
      </Link>
    </div>
  )
}
