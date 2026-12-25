import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, formatPrice } from '../../api'
import { hideProduct } from '../../adminApi'
import { primaryButton, secondaryButton } from '../../ui'

const PAGE_SIZE = 15

export default function AdminProducts() {
  const [data, setData] = useState({ items: [], total: 0 })
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [view, setView] = useState('active') // 'active' or 'hidden'

  useEffect(() => {
    setLoading(true)
    const path = view === 'hidden' ? '/admin/products/hidden' : '/products'
    const extra = view === 'hidden' ? '' : '&sort=newest'
    api(`${path}?page=${page}&page_size=${PAGE_SIZE}${extra}`)
      .then((result) => {
        setData(result)
        setError('')
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [page, reload, view])

  async function hide(product) {
    if (!window.confirm(`Hide "${product.name}" from the shop? Past orders keep it.`)) return
    try {
      await hideProduct(product.id)
      setReload((n) => n + 1)
    } catch (e) {
      setError(e.message)
    }
  }

  async function restore(product) {
    try {
      await api(`/admin/products/${product.id}/restore`, { method: 'POST' })
      setReload((n) => n + 1)
    } catch (e) {
      setError(e.message)
    }
  }

  function switchView(next) {
    setView(next)
    setPage(1)
    setError('')
  }

  const lastPage = Math.max(1, Math.ceil(data.total / PAGE_SIZE))

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          {['active', 'hidden'].map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => switchView(tab)}
              className={`rounded-md border px-3 py-1.5 text-sm capitalize ${
                view === tab ? 'border-amber-700 bg-amber-50 font-semibold text-amber-800' : 'bg-white text-gray-700'
              }`}
            >
              {tab}
            </button>
          ))}
          <span className="self-center text-sm text-gray-600">{data.total} products</span>
        </div>
        {view === 'active' && (
          <Link to="/admin/products/new" className={primaryButton}>
            Add product
          </Link>
        )}
      </div>

      {error && <p className="mb-3 text-red-600">{error}</p>}
      {loading && <p className="text-gray-500">Loading...</p>}

      <div className="overflow-x-auto rounded-lg border bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b bg-gray-50 text-gray-600">
            <tr>
              <th className="p-3">Name</th>
              <th className="p-3">Category</th>
              <th className="p-3">Price</th>
              <th className="p-3">Stock</th>
              <th className="p-3" />
            </tr>
          </thead>
          <tbody>
            {data.items.map((product) => (
              <tr key={product.id} className="border-b last:border-0">
                <td className="p-3 font-medium">{product.name}</td>
                <td className="p-3">{product.category.name}</td>
                <td className="p-3">{formatPrice(product.price_pence)}</td>
                <td className={`p-3 ${product.stock === 0 ? 'font-semibold text-red-600' : ''}`}>{product.stock}</td>
                <td className="flex justify-end gap-2 p-3">
                  {view === 'active' ? (
                    <>
                      <Link to={`/admin/products/${product.slug}/edit`} className={secondaryButton}>
                        Edit
                      </Link>
                      <button className={secondaryButton} onClick={() => hide(product)}>
                        Hide
                      </button>
                    </>
                  ) : (
                    <button className={secondaryButton} onClick={() => restore(product)}>
                      Restore
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex items-center gap-3">
        <button className={secondaryButton} disabled={page === 1} onClick={() => setPage(page - 1)}>
          Previous
        </button>
        <span className="text-sm text-gray-600">
          Page {page} of {lastPage}
        </span>
        <button className={secondaryButton} disabled={page >= lastPage} onClick={() => setPage(page + 1)}>
          Next
        </button>
      </div>
    </div>
  )
}
