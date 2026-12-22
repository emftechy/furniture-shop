import { useState } from 'react'
import { Link } from 'react-router-dom'
import { formatPrice } from '../api'
import { useCart } from '../context/CartContext'
import { primaryButton, secondaryButton } from '../ui'

export default function Cart() {
  const { cart, setQuantity, removeItem } = useCart()
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  // Runs one cart change, shows any error (for example "Only 3 in stock"), and locks that row meanwhile.
  async function change(productId, action) {
    setError('')
    setBusyId(productId)
    try {
      await action()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  if (cart.items.length === 0) {
    return (
      <div>
        <h1 className="mb-4 text-2xl font-bold">Your cart</h1>
        <p className="text-gray-600">Your cart is empty.</p>
        <Link to="/" className="mt-3 inline-block text-amber-700 underline">
          Continue shopping
        </Link>
      </div>
    )
  }

  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Your cart</h1>
      {error && <p className="mb-3 text-red-600">{error}</p>}

      <ul className="divide-y rounded-lg border bg-white">
        {cart.items.map(({ product, quantity, line_total_pence: lineTotal }) => (
          <li key={product.id} className="flex flex-wrap items-center gap-4 p-4">
            <div className="min-w-[10rem] flex-1">
              <Link to={`/products/${product.slug}`} className="font-medium hover:underline">
                {product.name}
              </Link>
              <p className="text-sm text-gray-500">{formatPrice(product.price_pence)} each</p>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                className={secondaryButton}
                disabled={busyId === product.id || quantity <= 1}
                onClick={() => change(product.id, () => setQuantity(product.id, quantity - 1))}
                aria-label="Decrease quantity"
              >
                -
              </button>
              <span className="w-8 text-center">{quantity}</span>
              <button
                type="button"
                className={secondaryButton}
                disabled={busyId === product.id || quantity >= product.stock}
                onClick={() => change(product.id, () => setQuantity(product.id, quantity + 1))}
                aria-label="Increase quantity"
              >
                +
              </button>
            </div>

            <p className="w-24 text-right font-medium">{formatPrice(lineTotal)}</p>

            <button
              type="button"
              className="text-sm text-red-600 underline disabled:opacity-60"
              disabled={busyId === product.id}
              onClick={() => change(product.id, () => removeItem(product.id))}
            >
              Remove
            </button>
          </li>
        ))}
      </ul>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
        <Link to="/" className="text-amber-700 underline">
          Continue shopping
        </Link>
        <div className="text-right">
          <p className="text-lg">
            Total: <span className="font-bold">{formatPrice(cart.total_pence)}</span>
          </p>
          <Link to="/checkout" className={`${primaryButton} mt-2`}>
            Proceed to checkout
          </Link>
        </div>
      </div>
    </div>
  )
}
