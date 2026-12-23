import { NavLink, Outlet } from 'react-router-dom'

const tab = ({ isActive }) =>
  `rounded-md px-3 py-1.5 text-sm ${isActive ? 'bg-amber-700 text-white' : 'bg-white text-gray-700 hover:bg-gray-100 border'}`

export default function AdminLayout() {
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Admin</h1>
      <nav className="mb-6 flex gap-2">
        <NavLink to="/admin/orders" className={tab}>
          Orders
        </NavLink>
        <NavLink to="/admin/products" className={tab}>
          Products
        </NavLink>
      </nav>
      <Outlet />
    </div>
  )
}
