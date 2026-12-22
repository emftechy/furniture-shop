import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api'
import ProductCard from '../components/ProductCard'
import { inputClass, secondaryButton } from '../ui'

const PAGE_SIZE = 9

export default function Home() {
  // Filters live in the web address (?q=desk&category=desks), so links can be shared and Back works.
  const [params, setParams] = useSearchParams()
  const q = params.get('q') || ''
  const category = params.get('category') || ''
  const sort = params.get('sort') || 'newest'
  const inStock = params.get('in_stock') === '1'
  const page = Number(params.get('page') || 1)

  const [search, setSearch] = useState(q)
  const [categories, setCategories] = useState([])
  const [data, setData] = useState({ items: [], total: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/categories', { auth: false }).then(setCategories).catch(() => {})
  }, [])

  useEffect(() => {
    let cancelled = false
    const query = new URLSearchParams({ sort, page: String(page), page_size: String(PAGE_SIZE) })
    if (q) query.set('q', q)
    if (category) query.set('category', category)
    if (inStock) query.set('in_stock', 'true')

    setLoading(true)
    api(`/products?${query}`, { auth: false })
      .then((result) => {
        if (!cancelled) {
          setData(result)
          setError('')
        }
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false))

    return () => {
      cancelled = true
    }
  }, [q, category, sort, inStock, page])

  function update(changes) {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([key, value]) => (value ? next.set(key, value) : next.delete(key)))
    if (!('page' in changes)) next.delete('page') // a new filter starts again from page 1
    setParams(next)
  }

  const totalPages = Math.max(1, Math.ceil(data.total / PAGE_SIZE))

  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Furniture and office desks</h1>

      <div className="mb-6 grid gap-3 rounded-lg border bg-white p-4 sm:grid-cols-2 lg:grid-cols-4">
        <form
          className="flex gap-2 lg:col-span-2"
          onSubmit={(e) => {
            e.preventDefault()
            update({ q: search.trim() })
          }}
        >
          <input
            className={inputClass}
            placeholder="Search desks, chairs, sofas..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button type="submit" className={secondaryButton}>
            Search
          </button>
        </form>

        <select className={inputClass} value={category} onChange={(e) => update({ category: e.target.value })}>
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.slug}>
              {c.name}
            </option>
          ))}
        </select>

        <select className={inputClass} value={sort} onChange={(e) => update({ sort: e.target.value })}>
          <option value="newest">Newest</option>
          <option value="price_asc">Price: low to high</option>
          <option value="price_desc">Price: high to low</option>
          <option value="name">Name</option>
        </select>

        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={inStock}
            onChange={(e) => update({ in_stock: e.target.checked ? '1' : '' })}
          />
          In stock only
        </label>

        {(q || category || inStock || sort !== 'newest') && (
          <button
            type="button"
            className="text-left text-sm text-amber-700 underline"
            onClick={() => {
              setSearch('')
              setParams(new URLSearchParams())
            }}
          >
            Clear filters
          </button>
        )}
      </div>

      {error && <p className="mb-4 text-red-600">{error}</p>}
      {loading && <p className="text-gray-500">Loading...</p>}
      {!loading && !error && data.items.length === 0 && (
        <p className="text-gray-600">No products match your search.</p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data.items.map((product) => (
          <ProductCard key={product.id} product={product} />
        ))}
      </div>

      {totalPages > 1 && (
        <div className="mt-6 flex items-center justify-center gap-3 text-sm">
          <button
            type="button"
            className={secondaryButton}
            disabled={page <= 1}
            onClick={() => update({ page: String(page - 1) })}
          >
            Previous
          </button>
          <span>
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            className={secondaryButton}
            disabled={page >= totalPages}
            onClick={() => update({ page: String(page + 1) })}
          >
            Next
          </button>
        </div>
      )}
    </div>
  )
}
