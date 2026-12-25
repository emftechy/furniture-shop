import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

// Only logged-in admins get through. The API checks this too, so this is just for a friendly screen.
export default function RequireAdmin({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <p className="p-6 text-gray-500">Loading...</p>
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (!user.is_admin) {
    return <p className="rounded-md border border-red-200 bg-red-50 p-4 text-red-700">Admins only.</p>
  }
  return children
}
