import { createContext, useContext } from 'react'
import type { LoginCredentials, UserProfile } from '../api/types'

export type AuthContextValue = {
  profile: UserProfile | null
  isSigningIn: boolean
  login: (credentials: LoginCredentials) => Promise<void>
  logout: () => void
  request: (path: string, init?: RequestInit) => Promise<Response>
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider.')
  return context
}