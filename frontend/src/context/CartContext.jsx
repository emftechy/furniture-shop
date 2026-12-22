import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api } from '../api'
import { useAuth } from './AuthContext'

const EMPTY_CART = { items: [], item_count: 0, total_pence: 0 }
const CartContext = createContext(null)

export function CartProvider({ children }) {
  const { user } = useAuth()
  const [cart, setCart] = useState(EMPTY_CART)

  const refresh = useCallback(async () => {
    if (!user) {
      setCart(EMPTY_CART)
      return
    }
    setCart(await api('/cart'))
  }, [user])

  // Reload the cart whenever the person logs in or out.
  useEffect(() => {
    refresh().catch(() => setCart(EMPTY_CART))
  }, [refresh])

  const addItem = async (productId, quantity = 1) =>
    setCart(await api('/cart/items', { method: 'POST', body: { product_id: productId, quantity } }))

  const setQuantity = async (productId, quantity) =>
    setCart(await api(`/cart/items/${productId}`, { method: 'PATCH', body: { quantity } }))

  const removeItem = async (productId) =>
    setCart(await api(`/cart/items/${productId}`, { method: 'DELETE' }))

  return (
    <CartContext.Provider value={{ cart, refresh, addItem, setQuantity, removeItem }}>
      {children}
    </CartContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useCart() {
  return useContext(CartContext)
}
