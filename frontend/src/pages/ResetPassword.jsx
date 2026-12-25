import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { inputClass, labelClass, primaryButton } from '../ui'

export default function ResetPassword() {
  const [params] = useSearchParams()
  const token = params.get('token')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (!token) {
    return (
      <p className="text-red-600">
        This reset link is incomplete.{' '}
        <Link to="/forgot-password" className="underline">
          Ask for a new one
        </Link>
        .
      </p>
    )
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (password !== confirm) {
      setError('The two passwords do not match')
      return
    }
    setBusy(true)
    setError('')
    try {
      const data = await api('/auth/reset-password', { method: 'POST', body: { token, password }, auth: false })
      setMessage(data.message)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-sm rounded-lg border bg-white p-6 shadow-sm">
      <h1 className="mb-4 text-2xl font-bold">Choose a new password</h1>

      {message ? (
        <>
          <p className="rounded-md border border-green-200 bg-green-50 p-3 text-sm text-green-800">{message}</p>
          <Link to="/login" className={`${primaryButton} mt-4 w-full`}>
            Log in
          </Link>
        </>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className={labelClass} htmlFor="password">
              New password (8 characters or more)
            </label>
            <input
              id="password"
              type="password"
              required
              minLength={8}
              maxLength={64}
              autoComplete="new-password"
              className={inputClass}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <div>
            <label className={labelClass} htmlFor="confirm">
              Repeat the password
            </label>
            <input
              id="confirm"
              type="password"
              required
              autoComplete="new-password"
              className={inputClass}
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
            />
          </div>
          {error && (
            <p className="text-sm text-red-600">
              {error}.{' '}
              <Link to="/forgot-password" className="underline">
                Ask for a new link
              </Link>
            </p>
          )}
          <button type="submit" className={`${primaryButton} w-full`} disabled={busy}>
            {busy ? 'Saving...' : 'Change password'}
          </button>
        </form>
      )}
    </div>
  )
}
