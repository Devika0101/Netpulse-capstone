import { useCallback, useRef, useState, type PropsWithChildren } from 'react'
import { apiRequest } from '../api/client'
import type { LoginCredentials, LoginResponse, UserProfile } from '../api/types'
import { AuthContext } from './AuthContext'
import { AuthError } from './errors'

function isLoginResponse(value: unknown): value is LoginResponse {
  return typeof value === 'object'
    && value !== null
    && 'access_token' in value
    && typeof value.access_token === 'string'
    && value.access_token.length > 0
}

function isUserProfile(value: unknown): value is UserProfile {
  return typeof value === 'object'
    && value !== null
    && 'user_id' in value
    && typeof value.user_id === 'number'
    && 'username' in value
    && typeof value.username === 'string'
    && 'role' in value
    && (value.role === 'admin' || value.role === 'viewer')
    && 'is_active' in value
    && value.is_active === true
    && 'created_at' in value
    && typeof value.created_at === 'string'
}

export function AuthProvider({ children }: PropsWithChildren) {
  const [token, setToken] = useState<string | null>(null)
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [isSigningIn, setIsSigningIn] = useState(false)
  const requestVersion = useRef(0)
  const activeLogin = useRef<AbortController | null>(null)

  const logout = useCallback(() => {
    requestVersion.current += 1
    activeLogin.current?.abort()
    activeLogin.current = null
    setToken(null)
    setProfile(null)
    setIsSigningIn(false)
  }, [])

  const login = useCallback(async ({ username, password }: LoginCredentials) => {
    activeLogin.current?.abort()
    const controller = new AbortController()
    activeLogin.current = controller
    const version = ++requestVersion.current
    setIsSigningIn(true)

    try {
      const loginResponse = await apiRequest('/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
        signal: controller.signal,
      })
      if (loginResponse.status === 401) throw new AuthError('credentials')
      if (!loginResponse.ok) throw new AuthError('service')

      const tokenPayload: unknown = await loginResponse.json()
      if (!isLoginResponse(tokenPayload)) throw new AuthError('service')

      const profileResponse = await apiRequest(
        '/auth/me',
        { signal: controller.signal },
        { token: tokenPayload.access_token },
      )
      if (profileResponse.status === 401) throw new AuthError('credentials')
      if (!profileResponse.ok) throw new AuthError('service')

      const profilePayload: unknown = await profileResponse.json()
      if (!isUserProfile(profilePayload)) throw new AuthError('service')
      if (version !== requestVersion.current) return

      setToken(tokenPayload.access_token)
      setProfile(profilePayload)
    } catch (error) {
      if (controller.signal.aborted) return
      if (error instanceof AuthError) throw error
      throw new AuthError('service')
    } finally {
      if (version === requestVersion.current) {
        activeLogin.current = null
        setIsSigningIn(false)
      }
    }
  }, [])

  const request = useCallback((path: string, init?: RequestInit) => (
    apiRequest(path, init, { token, onUnauthorized: logout })
  ), [token, logout])

  return (
    <AuthContext.Provider value={{ profile, isSigningIn, login, logout, request }}>
      {children}
    </AuthContext.Provider>
  )
}