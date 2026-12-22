import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { api, formatPrice } from '../api'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { inputClass, labelClass, primaryButton } from '../ui'

export default function Checkout() {
  const { user } = useAuth()
  const { cart, refresh } = useCart()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    address_line1: '',
    address_line2: '',
    city: '',
    postcode: '',
    country: 'GB',
    phone: '',
  })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (cart.items.length === 0) return <Navigate to="/cart" replace />

  const field = (name) => ({
    value: form[name],
    onChange: (e) => setForm({ ...form, [name]: e.target.value }),
  })

  async function handleSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      // Empty optional boxes are sent as null, which is what the API expects.
      const body = {
        ...form,
        address_line2: form.address_line2.trim() || null,
        phone: form.phone.trim() || null,
        country: form.country.trim().toUpperCase(),
      }
      const order = await api('/orders', { method: 'POST', body })
      await refresh() // the server emptied the cart, so reload it
      try {
        const { checkout_url: checkoutUrl } = await api(`/orders/${order.id}/pay`, { method: 'POST' })
        window.location.href = checkoutUrl // hand over to Stripe's secure payment page
      } catch (payError) {
        // The order exists, so the customer can retry from the orders page.
        navigate('/orders', { state: { placedId: order.id, payError: payError.message } })
      }
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="grid gap-8 md:grid-cols-3">
      <form onSubmit={handleSubmit} className="space-y-4 md:col-span-2">
        <h1 className="text-2xl font-bold">Delivery details</h1>

        <div>
          <label className={labelClass} htmlFor="full_name">
            Full name
          </label>
          <input id="full_name" required minLength={2} className={inputClass} {...field('full_name')} />
        </div>
        <div>
          <label className={labelClass} htmlFor="address_line1">
            Address line 1
          </label>
          <input id="address_line1" required minLength={3} className={inputClass} {...field('address_line1')} />
        </div>
        <div>
          <label className={labelClass} htmlFor="address_line2">
            Address line 2 (optional)
          </label>
          <input id="address_line2" className={inputClass} {...field('address_line2')} />
        </div>
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className={labelClass} htmlFor="city">
              Town or city
            </label>
            <input id="city" required minLength={2} className={inputClass} {...field('city')} />
          </div>
          <div>
            <label className={labelClass} htmlFor="postcode">
              Postcode
            </label>
            <input id="postcode" required minLength={3} maxLength={20} className={inputClass} {...field('postcode')} />
          </div>
          <div>
            <label className={labelClass} htmlFor="country">
              Country code
            </label>
            <input id="country" required minLength={2} maxLength={2} className={inputClass} {...field('country')} />
          </div>
        </div>
        <div>
          <label className={labelClass} htmlFor="phone">
            Phone (optional)
          </label>
          <input id="phone" type="tel" maxLength={30} className={inputClass} {...field('phone')} />
        </div>

        {error && <p className="text-sm text-red-600">{error}</p>}
        <button type="submit" className={primaryButton} disabled={busy}>
          {busy ? 'Redirecting to payment...' : `Pay securely (${formatPrice(cart.total_pence)})`}
        </button>
      </form>

      <aside className="h-fit rounded-lg border bg-white p-4">
        <h2 className="mb-3 font-semibold">Order summary</h2>
        <ul className="space-y-2 text-sm">
          {cart.items.map(({ product, quantity, line_total_pence: lineTotal }) => (
            <li key={product.id} className="flex justify-between gap-2">
              <span>
                {product.name} x {quantity}
              </span>
              <span>{formatPrice(lineTotal)}</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 flex justify-between border-t pt-3 font-bold">
          <span>Total</span>
          <span>{formatPrice(cart.total_pence)}</span>
        </p>
        <Link to="/cart" className="mt-3 inline-block text-sm text-amber-700 underline">
          Edit cart
        </Link>
      </aside>
    </div>
  )
}
