import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { secondaryButton } from '../ui'

const navLink = ({ isActive }) =>
  `rounded px-2 py-1 ${isActive ? 'font-semibold text-amber-700' : 'text-gray-700 hover:text-amber-700'}`

export default function Layout() {
  const { user, logout } = useAuth()
  const { cart } = useCart()
  const navigate = useNavigate()

  return (
    <div className="flex min-h-screen flex-col bg-stone-50 text-gray-900">
      <header className="border-b bg-white">
        <nav className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 p-4">
          <Link to="/" className="text-xl font-bold text-amber-800">
            Furniture Shop
          </Link>

          <div className="flex flex-wrap items-center gap-2 text-sm">
            <NavLink to="/cart" className={navLink}>
              Cart
              {cart.item_count > 0 && (
                <span className="ml-1 rounded-full bg-amber-700 px-2 py-0.5 text-xs text-white">
                  {cart.item_count}
                </span>
              )}
            </NavLink>

            {user ? (
              <>
                <NavLink to="/orders" className={navLink}>
                  My orders
                </NavLink>
                {user.is_admin && (
                  <NavLink to="/admin" className={navLink}>
                    Admin
                  </NavLink>
                )}
                <span className="hidden text-gray-500 sm:inline">
                  Hi, {user.full_name.split(' ')[0]}
                </span>
                <button
                  type="button"
                  className={secondaryButton}
                  onClick={() => {
                    logout()
                    navigate('/')
                  }}
                >
                  Log out
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login" className={navLink}>
                  Log in
                </NavLink>
                <NavLink to="/register" className={navLink}>
                  Register
                </NavLink>
              </>
            )}
          </div>
        </nav>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 p-4 sm:p-6">
        <Outlet />
      </main>

      <footer className="border-t bg-white py-4 text-center text-sm text-gray-500">
        Furniture Shop &middot; a portfolio project
      </footer>
    </div>
  )
}
