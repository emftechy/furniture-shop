import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api, formatPrice } from '../api'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { imageUrl } from '../images'
import { inputClass, primaryButton } from '../ui'

export default function ProductDetail() {
  const { slug } = useParams()
  const { user } = useAuth()
  const { addItem } = useCart()
  const navigate = useNavigate()
  const location = useLocation()

  const [product, setProduct] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [quantity, setQuantity] = useState(1)
  const [adding, setAdding] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    setLoading(true)
    api(`/products/${slug}`, { auth: false })
      .then(setProduct)
      .catch((e) => setError(e.status === 404 ? 'We could not find that product.' : e.message))
      .finally(() => setLoading(false))
  }, [slug])

  async function handleAdd() {
    if (!user) {
      navigate('/login', { state: { from: location.pathname } })
      return
    }
    setAdding(true)
    setMessage('')
    setError('')
    try {
      await addItem(product.id, quantity)
      setMessage('Added to your cart.')
    } catch (e) {
      setError(e.message)
    } finally {
      setAdding(false)
    }
  }

  if (loading) return <p className="text-gray-500">Loading...</p>
  if (!product)
    return (
      <div>
        <p className="mb-3 text-red-600">{error || 'Product not found.'}</p>
        <Link to="/" className="text-amber-700 underline">
          Back to the shop
        </Link>
      </div>
    )

  const soldOut = product.stock <= 0
  const sizes = [product.width_cm, product.depth_cm, product.height_cm]
  const hasSize = sizes.some(Boolean)

  return (
    <div>
      <Link to="/" className="text-sm text-amber-700 underline">
        &larr; Back to all products
      </Link>

      <div className="mt-4 grid gap-8 md:grid-cols-2">
        <div className="flex h-72 items-center justify-center rounded-lg bg-amber-100 text-7xl font-bold text-amber-700/60">
          {product.image_url ? (
            <img src={imageUrl(product.image_url, 1000)} alt={product.name} className="h-full w-full rounded-lg object-cover" />
          ) : (
            product.category.name.charAt(0)
          )}
        </div>

        <div>
          <p className="text-xs uppercase tracking-wide text-gray-500">{product.category.name}</p>
          <h1 className="mt-1 text-3xl font-bold">{product.name}</h1>
          <p className="mt-3 text-2xl">{formatPrice(product.price_pence)}</p>
          <p className="mt-4 text-gray-700">{product.description}</p>

          <dl className="mt-4 grid grid-cols-2 gap-2 text-sm">
            {product.material && (
              <>
                <dt className="text-gray-500">Material</dt>
                <dd>{product.material}</dd>
              </>
            )}
            {product.colour && (
              <>
                <dt className="text-gray-500">Colour</dt>
                <dd>{product.colour}</dd>
              </>
            )}
            {hasSize && (
              <>
                <dt className="text-gray-500">Size (W x D x H)</dt>
                <dd>{sizes.map((s) => (s ? `${s}` : '-')).join(' x ')} cm</dd>
              </>
            )}
          </dl>

          <p className={`mt-4 text-sm ${soldOut ? 'text-red-600' : 'text-green-700'}`}>
            {soldOut ? 'Out of stock' : `${product.stock} in stock`}
          </p>

          {!soldOut && (
            <div className="mt-4 flex items-center gap-3">
              <select
                className={`${inputClass} w-24`}
                value={quantity}
                onChange={(e) => setQuantity(Number(e.target.value))}
              >
                {Array.from({ length: Math.min(product.stock, 10) }, (_, i) => i + 1).map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
              <button type="button" className={primaryButton} onClick={handleAdd} disabled={adding}>
                {adding ? 'Adding...' : 'Add to cart'}
              </button>
            </div>
          )}

          {message && (
            <p className="mt-3 text-sm text-green-700">
              {message}{' '}
              <Link to="/cart" className="underline">
                View cart
              </Link>
            </p>
          )}
          {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        </div>
      </div>
    </div>
  )
}
