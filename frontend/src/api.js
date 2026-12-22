const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

export const getToken = () => localStorage.getItem('token')
export const setToken = (token) =>
  token ? localStorage.setItem('token', token) : localStorage.removeItem('token')

export async function api(path, { method = 'GET', body, form, auth = true } = {}) {
  const headers = {}
  const token = getToken()
  if (auth && token) headers.Authorization = `Bearer ${token}`

  let payload
  if (form) {
    payload = new URLSearchParams(form)
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
  } else if (body !== undefined) {
    payload = JSON.stringify(body)
    headers['Content-Type'] = 'application/json'
  }

  const res = await fetch(`${API_URL}${path}`, { method, headers, body: payload })
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)

  if (!res.ok) {
    const detail = data?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join(', ')
          : 'Something went wrong'
    const error = new Error(message)
    error.status = res.status
    throw error
  }
  return data
}

export const formatPrice = (pence) =>
  new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP' }).format(pence / 100)