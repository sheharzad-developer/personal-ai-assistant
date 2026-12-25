import { useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api, setUnauthorizedHandler, tokenStore } from '../api/client'
import type { User } from '../api/types'
import { AuthContext } from './AuthContext'
import type { AuthContextValue } from './AuthContext'

export default function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(() => tokenStore.get() !== null)

  // If the server rejects the saved token later (e.g. it expired), sign out.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      tokenStore.clear()
      setUser(null)
    })
    return () => setUnauthorizedHandler(null)
  }, [])

  // On page load, turn a saved token back into a signed-in user.
  useEffect(() => {
    if (tokenStore.get() === null) return
    let cancelled = false
    api
      .me()
      .then((me) => {
        if (!cancelled) setUser(me)
      })
      .catch(() => tokenStore.clear())
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      async login(email, password) {
        const result = await api.login({ email, password })
        tokenStore.set(result.access_token)
        setUser(result.user)
      },
      async register(fullName, email, password) {
        const result = await api.register({ full_name: fullName, email, password })
        tokenStore.set(result.access_token)
        setUser(result.user)
      },
      logout() {
        tokenStore.clear()
        setUser(null)
      },
      setUser,
    }),
    [user, loading],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
