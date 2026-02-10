import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { getMe, loginUser, registerUser, logoutUser } from '../api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  // On mount, check for existing token
  useEffect(() => {
    const token = localStorage.getItem('datalens_token')
    if (token) {
      getMe()
        .then((u) => setUser(u))
        .catch(() => {
          localStorage.removeItem('datalens_token')
        })
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  const login = useCallback(async (email, password) => {
    const res = await loginUser(email, password)
    localStorage.setItem('datalens_token', res.access_token)
    setUser(res.user)
    return res.user
  }, [])

  const register = useCallback(async (fields) => {
    const res = await registerUser(fields)
    localStorage.setItem('datalens_token', res.access_token)
    setUser(res.user)
    return res.user
  }, [])

  const logout = useCallback(async () => {
    try {
      await logoutUser()
    } catch (_) {
      // Best-effort — token may already be expired
    }
    localStorage.removeItem('datalens_token')
    setUser(null)
  }, [])

  const refreshUser = useCallback(async () => {
    const u = await getMe()
    setUser(u)
    return u
  }, [])

  const isAdmin = user?.role === 'admin'

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, isAdmin }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
