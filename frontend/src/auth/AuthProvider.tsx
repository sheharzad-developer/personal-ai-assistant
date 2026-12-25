import { useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api, setUnauthorizedHandler, tokenStore } from '../api/client'
import type { Settings, User } from '../api/types'
import { applyTheme } from '../lib/theme'
import { AuthContext } from './AuthContext'
import type { AuthContextValue } from './AuthContext'

export default function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [settings, setSettings] = useState<Settings | null>(null)
  const [loading, setLoading] = useState(() => tokenStore.get() !== null)

  // If the server rejects the saved token later (expired, signed out elsewhere), sign out here too.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      tokenStore.clear()
      setUser(null)
      setSettings(null)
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

  // Load the user's preferences once signed in.
  const userId = user?.id ?? null
  useEffect(() => {
    if (userId === null) return
    let cancelled = false
    api
      .getSettings()
      .then((loaded) => {
        if (!cancelled) setSettings(loaded)
      })
      .catch(() => {}) // the app works with defaults
    return () => {
      cancelled = true
    }
  }, [userId])

  useEffect(() => {
    if (settings) applyTheme(settings.theme)
  }, [settings])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      settings,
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
      async logout() {
        try {
          await api.logout() // ends the session on the server too
        } catch {
          // offline or already expired: signing out locally is still right
        }
        tokenStore.clear()
        setUser(null)
        setSettings(null)
      },
      setUser,
      async updateSettings(changes) {
        setSettings(await api.updateSettings(changes))
      },
      replaceToken(token) {
        tokenStore.set(token)
      },
    }),
    [user, settings, loading],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
