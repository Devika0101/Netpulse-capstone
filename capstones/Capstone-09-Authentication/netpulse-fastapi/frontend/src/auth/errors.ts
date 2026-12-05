export type AuthErrorKind = 'credentials' | 'service'

export class AuthError extends Error {
  readonly kind: AuthErrorKind

  constructor(kind: AuthErrorKind) {
    super(kind)
    this.name = 'AuthError'
    this.kind = kind
  }
}