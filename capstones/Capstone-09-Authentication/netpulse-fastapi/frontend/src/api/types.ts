export type UserRole = 'admin' | 'viewer'

export type LoginCredentials = {
  username: string
  password: string
}

export type LoginResponse = {
  access_token: string
  token_type: 'bearer'
  expires_in: number
}

export type UserProfile = {
  user_id: number
  username: string
  role: UserRole
  is_active: boolean
  created_at: string
}