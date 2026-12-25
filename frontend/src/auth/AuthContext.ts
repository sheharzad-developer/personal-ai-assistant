import { createContext, useContext } from 'react'
import type { Settings, User } from '../api/types'

export type AuthContextValue = {
  user: User | null
  settings: Settings | null // the signed-in user's app preferences (theme, defaults)
  loading: boolean // true while checking a saved sign-in on page load
  login: (email: string, password: string) => Promise<void>
  register: (fullName: string, email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  setUser: (user: User) => void
  updateSettings: (changes: Partial<Pick<Settings, 'theme' | 'default_task_priority'>>) => Promise<void>
  /** After a password change: keep this session with the new token. */
  replaceToken: (token: string) => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside <AuthProvider>')
  return value
}
