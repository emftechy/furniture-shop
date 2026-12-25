import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { inputClass, labelClass, primaryButton } from '../ui'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const data = await api('/auth/forgot-password', { method: 'POST', body: { email: email.trim() }, auth: false })
      setMessage(data.message)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-sm rounded-lg border bg-white p-6 shadow-sm">
      <h1 className="mb-2 text-2xl font-bold">Forgot your password?</h1>
      <p className="mb-4 text-sm text-gray-600">Enter your email and we will send you a link to choose a new one.</p>

      {message ? (
        <p className="rounded-md border border-green-200 bg-green-50 p-3 text-sm text-green-800">{message}</p>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className={labelClass} htmlFor="email">
              Email
            </label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              className={inputClass}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <button type="submit" className={`${primaryButton} w-full`} disabled={busy}>
            {busy ? 'Sending...' : 'Send reset link'}
          </button>
        </form>
      )}

      <p className="mt-4 text-sm">
        <Link to="/login" className="text-amber-700 underline">
          Back to log in
        </Link>
      </p>
    </div>
  )
}
