import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import api from '../lib/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('smarthire_user')
    return saved ? JSON.parse(saved) : null
  })
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('smarthire_token')))

  useEffect(() => {
    const token = localStorage.getItem('smarthire_token')
    if (!token) {
      return
    }

    api.get('/auth/me')
      .then((response) => {
        setUser(response.data.user)
        localStorage.setItem('smarthire_user', JSON.stringify(response.data.user))
      })
      .catch(() => {
        setUser(null)
        localStorage.removeItem('smarthire_token')
        localStorage.removeItem('smarthire_user')
      })
      .finally(() => setLoading(false))
  }, [])

  const saveSession = (data) => {
    localStorage.setItem('smarthire_token', data.access_token)
    localStorage.setItem('smarthire_user', JSON.stringify(data.user))
    setUser(data.user)
  }

  const register = async (values) => {
    const response = await api.post('/auth/register', values)
    saveSession(response.data)
  }

  const login = async (values) => {
    const response = await api.post('/auth/login', values)
    saveSession(response.data)
  }

  const logout = async () => {
    try {
      await api.post('/auth/logout')
    } finally {
      localStorage.removeItem('smarthire_token')
      localStorage.removeItem('smarthire_user')
      setUser(null)
    }
  }

  const value = useMemo(
    () => ({ user, setUser, loading, register, login, logout }),
    [user, loading],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}
