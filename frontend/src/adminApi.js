import { getToken } from './api'

const BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

// DELETE answers with "204 No Content" (an empty body), so it needs its own small helper.
export async function hideProduct(id) {
  const response = await fetch(`${BASE}/products/${id}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${getToken()}` },
  })
  if (!response.ok) {
    let detail = 'Could not hide the product'
    try {
      detail = (await response.json()).detail || detail
    } catch {
      /* keep the default message */
    }
    throw new Error(detail)
  }
}

// Sends an image file to the API, which stores it on Cloudinary and returns its web address.
export async function uploadImage(file) {
  const body = new FormData()
  body.append('file', file)
  const response = await fetch(`${BASE}/admin/uploads`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${getToken()}` }, // no Content-Type: the browser sets it for files
    body,
  })
  let data = {}
  try {
    data = await response.json()
  } catch {
    /* empty or non-JSON reply */
  }
  if (!response.ok) throw new Error(data.detail || 'Upload failed')
  return data.url
}
