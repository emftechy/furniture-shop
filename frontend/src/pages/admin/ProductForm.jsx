import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../api'
import { uploadImage } from '../../adminApi'
import { imageUrl } from '../../images'
import { inputClass, labelClass, primaryButton, secondaryButton } from '../../ui'

const empty = {
  name: '',
  description: '',
  price: '',
  stock: '0',
  category_id: '',
  image_url: '',
  material: '',
  colour: '',
  width_cm: '',
  depth_cm: '',
  height_cm: '',
}

const optionalText = ['image_url', 'material', 'colour']
const optionalNumber = ['width_cm', 'depth_cm', 'height_cm']

// Used for both "Add product" (no slug in the URL) and "Edit product" (slug in the URL).
export default function ProductForm() {
  const { slug } = useParams()
  const editing = Boolean(slug)
  const navigate = useNavigate()
  const [form, setForm] = useState(empty)
  const [productId, setProductId] = useState(null)
  const [categories, setCategories] = useState([])
  const [newCategory, setNewCategory] = useState('')
  const [loading, setLoading] = useState(editing)
  const [busy, setBusy] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/categories').then(setCategories).catch((e) => setError(e.message))
  }, [])

  useEffect(() => {
    if (!editing) return
    api(`/products/${slug}`)
      .then((p) => {
        setProductId(p.id)
        setForm({
          name: p.name,
          description: p.description || '',
          price: (p.price_pence / 100).toFixed(2),
          stock: String(p.stock),
          category_id: String(p.category.id),
          image_url: p.image_url || '',
          material: p.material || '',
          colour: p.colour || '',
          width_cm: p.width_cm ?? '',
          depth_cm: p.depth_cm ?? '',
          height_cm: p.height_cm ?? '',
        })
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [editing, slug])

  const field = (name) => ({
    value: form[name],
    onChange: (e) => setForm({ ...form, [name]: e.target.value }),
  })

  async function handleFile(e) {
    const file = e.target.files?.[0]
    if (!file) return
    if (file.size > 5 * 1024 * 1024) {
      setError('Image must be under 5 MB')
      return
    }
    setUploading(true)
    setError('')
    try {
      const url = await uploadImage(file)
      setForm((f) => ({ ...f, image_url: url }))
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
      e.target.value = '' // lets the same file be chosen again
    }
  }

  async function addCategory() {
    const name = newCategory.trim()
    if (name.length < 2) return
    try {
      const created = await api('/categories', { method: 'POST', body: { name } })
      setCategories((list) => [...list, created].sort((a, b) => a.name.localeCompare(b.name)))
      setForm((f) => ({ ...f, category_id: String(created.id) }))
      setNewCategory('')
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    // The form works in pounds; the API stores whole pence.
    const pence = Math.round(parseFloat(form.price) * 100)
    if (!Number.isFinite(pence) || pence <= 0) {
      setError('Enter a price greater than 0')
      return
    }
    if (!form.category_id) {
      setError('Choose a category')
      return
    }
    const body = {
      name: form.name.trim(),
      description: form.description,
      price_pence: pence,
      stock: parseInt(form.stock, 10) || 0,
      category_id: Number(form.category_id),
    }
    // Empty optional boxes are left out (the API ignores missing fields).
    optionalText.forEach((k) => form[k].trim() && (body[k] = form[k].trim()))
    optionalNumber.forEach((k) => form[k] !== '' && (body[k] = Number(form[k])))

    setBusy(true)
    try {
      if (editing) {
        await api(`/products/${productId}`, { method: 'PATCH', body })
      } else {
        await api('/products', { method: 'POST', body })
      }
      navigate('/admin/products')
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  if (loading) return <p className="text-gray-500">Loading...</p>

  return (
    <form onSubmit={handleSubmit} className="max-w-2xl space-y-4">
      <h2 className="text-xl font-bold">{editing ? 'Edit product' : 'Add product'}</h2>

      <div>
        <label className={labelClass} htmlFor="name">
          Name
        </label>
        <input id="name" required minLength={2} className={inputClass} {...field('name')} />
      </div>
      <div>
        <label className={labelClass} htmlFor="description">
          Description
        </label>
        <textarea id="description" rows={4} className={inputClass} {...field('description')} />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className={labelClass} htmlFor="price">
            Price (£)
          </label>
          <input id="price" required inputMode="decimal" placeholder="329.00" className={inputClass} {...field('price')} />
        </div>
        <div>
          <label className={labelClass} htmlFor="stock">
            Stock
          </label>
          <input id="stock" type="number" min="0" required className={inputClass} {...field('stock')} />
        </div>
      </div>

      <div>
        <label className={labelClass} htmlFor="category_id">
          Category
        </label>
        <select id="category_id" required className={inputClass} {...field('category_id')}>
          <option value="">Choose...</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <div className="mt-2 flex gap-2">
          <input
            className={inputClass}
            placeholder="Or add a new category"
            value={newCategory}
            onChange={(e) => setNewCategory(e.target.value)}
          />
          <button type="button" className={secondaryButton} onClick={addCategory}>
            Add
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className={labelClass} htmlFor="material">
            Material (optional)
          </label>
          <input id="material" className={inputClass} {...field('material')} />
        </div>
        <div>
          <label className={labelClass} htmlFor="colour">
            Colour (optional)
          </label>
          <input id="colour" className={inputClass} {...field('colour')} />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {[
          ['width_cm', 'Width (cm)'],
          ['depth_cm', 'Depth (cm)'],
          ['height_cm', 'Height (cm)'],
        ].map(([name, label]) => (
          <div key={name}>
            <label className={labelClass} htmlFor={name}>
              {label}
            </label>
            <input id={name} type="number" min="1" className={inputClass} {...field(name)} />
          </div>
        ))}
      </div>

      <div>
        <label className={labelClass} htmlFor="image">
          Product image (optional)
        </label>
        {form.image_url && (
          <img
            src={imageUrl(form.image_url, 400)}
            alt="Product preview"
            className="mb-2 h-40 w-40 rounded-md border object-cover"
          />
        )}
        <input
          id="image"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleFile}
          disabled={uploading}
          className="block text-sm cursor-pointer"
        />
        <p className="mt-1 text-xs text-gray-500">
          {uploading ? 'Uploading...' : 'JPEG, PNG or WebP, up to 5 MB. The image is saved when you save the product.'}
        </p>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}
      <div className="flex gap-3">
        <button type="submit" className={primaryButton} disabled={busy || uploading}>
          {busy ? 'Saving...' : 'Save product'}
        </button>
        <Link to="/admin/products" className={secondaryButton}>
          Cancel
        </Link>
      </div>
    </form>
  )
}
