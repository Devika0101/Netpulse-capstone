import { useState, type FormEvent } from 'react'
import { Activity, Eye, EyeOff, KeyRound, LoaderCircle, Network } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { AuthError } from '../auth/errors'
import './LoginPage.css'

export default function LoginPage() {
  const { login, isSigningIn } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage('')
    try {
      await login({ username, password })
      setPassword('')
    } catch (error) {
      setPassword('')
      setErrorMessage(error instanceof AuthError && error.kind === 'credentials'
        ? 'Sign-in failed. Check your username and password.'
        : 'NetPulse could not sign you in. Check the connection and try again.')
    }
  }

  return (
    <div className="login-page">
      <header className="login-topbar">
        <a className="login-brand" href="/" aria-label="NetPulse sign in">
          <span className="login-brand-mark"><Activity aria-hidden="true" size={19} /></span>
          <span>NetPulse</span>
        </a>
        <span className="login-topbar-label"><span /> SECURE ACCESS</span>
      </header>

      <main className="login-main">
        <section className="login-intro" aria-label="NetPulse network operations">
          <div className="login-network-icon"><Network aria-hidden="true" size={25} /></div>
          <p className="login-kicker">NETWORK OPERATIONS / ACCESS</p>
          <h1>Stay connected<br />to your network.</h1>
          <p className="login-intro-copy">A clear view of your devices, alerts, and infrastructure status.</p>
          <div className="login-signal" aria-hidden="true">
            <span /><span /><span /><span /><span /><span /><span /><span /><span />
          </div>
        </section>

        <section className="login-panel" aria-labelledby="login-title">
          <div className="login-panel-heading">
            <span className="login-lock"><KeyRound aria-hidden="true" size={17} /></span>
            <p className="login-kicker">AUTHORIZED PERSONNEL</p>
          </div>
          <h2 id="login-title">Sign in to NetPulse</h2>
          <p className="login-description">Enter your account credentials to continue.</p>

          {errorMessage && <p className="login-error" role="alert">{errorMessage}</p>}

          <form className="login-form" onSubmit={submit} aria-busy={isSigningIn}>
            <label htmlFor="login-username">Username</label>
            <input
              id="login-username"
              name="username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
              maxLength={100}
              disabled={isSigningIn}
            />

            <label htmlFor="login-password">Password</label>
            <div className="login-password-control">
              <input
                id="login-password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
                maxLength={256}
                disabled={isSigningIn}
              />
              <button
                className="password-visibility"
                type="button"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                aria-pressed={showPassword}
                onClick={() => setShowPassword((visible) => !visible)}
                disabled={isSigningIn}
              >
                {showPassword
                  ? <EyeOff aria-hidden="true" size={17} />
                  : <Eye aria-hidden="true" size={17} />}
              </button>
            </div>

            <button className="login-submit" type="submit" disabled={isSigningIn}>
              {isSigningIn && <LoaderCircle aria-hidden="true" size={17} className="login-spinner" />}
              {isSigningIn ? 'Signing in…' : 'Sign in'}
            </button>
          </form>
          <p className="login-footnote">Access is limited to authorized network operations staff.</p>
        </section>
      </main>

      <footer className="login-footer">
        <span>NETPULSE / DEVICE MONITORING</span>
        <span>SESSION CREDENTIALS ARE NOT STORED IN THIS BROWSER</span>
      </footer>
    </div>
  )
}