type AuthOptions = {
  token?: string | null
  onUnauthorized?: () => void
}

const configuredApiBase = import.meta.env.VITE_API_BASE_URL?.trim().replace(/\/+$/, '') ?? ''
const configuredApiOrigin = configuredApiBase
  ? new URL(configuredApiBase).origin
  : window.location.origin

function resolveApiUrl(path: string) {
  if (!path.startsWith('/') || path.startsWith('//')) {
    throw new TypeError('API paths must be root-relative.')
  }
  return configuredApiBase ? new URL(path, `${configuredApiBase}/`).toString() : path
}

export async function apiRequest(
  path: string,
  init: RequestInit = {},
  auth: AuthOptions = {},
): Promise<Response> {
  const url = resolveApiUrl(path)
  const requestOrigin = new URL(url, window.location.origin).origin
  const headers = new Headers(init.headers)

  if (auth.token && requestOrigin === configuredApiOrigin) {
    headers.set('Authorization', `Bearer ${auth.token}`)
  }

  const response = await fetch(url, { ...init, headers })
  if (response.status === 401 && auth.token) auth.onUnauthorized?.()
  return response
}