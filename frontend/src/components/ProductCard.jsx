import { Link } from 'react-router-dom'
import { formatPrice } from '../api'
import { imageUrl } from '../images'

export default function ProductCard({ product }) {
  const soldOut = product.stock <= 0

  return (
    <Link
      to={`/products/${product.slug}`}
      className="flex flex-col overflow-hidden rounded-lg border bg-white shadow-sm transition hover:shadow-md"
    >
      <div className="flex h-40 items-center justify-center bg-amber-100 text-5xl font-bold text-amber-700/60">
        {product.image_url ? (
          <img src={imageUrl(product.image_url, 600)} alt={product.name} className="h-full w-full object-cover" />
        ) : (
          product.category.name.charAt(0)
        )}
      </div>
      <div className="flex flex-1 flex-col p-4">
        <p className="text-xs uppercase tracking-wide text-gray-500">{product.category.name}</p>
        <h2 className="mt-1 font-semibold">{product.name}</h2>
        <p className="mt-auto pt-3 text-lg font-medium">{formatPrice(product.price_pence)}</p>
        <p className={`text-sm ${soldOut ? 'text-red-600' : 'text-green-700'}`}>
          {soldOut ? 'Out of stock' : product.stock <= 5 ? `Only ${product.stock} left` : 'In stock'}
        </p>
      </div>
    </Link>
  )
}
