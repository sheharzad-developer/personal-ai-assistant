import { createContext, useContext } from 'react'
import type { User } from '../api/types'

export type AuthContextValue = {
  user: User | null
  loading: boolean // true while checking a saved sign-in on page load
  login: (email: string, password: string) => Promise<void>
  register: (fullName: string, email: string, password: string) => Promise<void>
  logout: () => void
  setUser: (user: User) => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside <AuthProvider>')
  return value
}
