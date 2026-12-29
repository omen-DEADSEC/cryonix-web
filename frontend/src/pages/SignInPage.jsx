import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'

import { readApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'
import Alert from '../components/Alert'
import AuthLayout from '../components/AuthLayout'
import Button from '../components/Button'
import TextField from '../components/TextField'

// AC-04 (FC-17): staff sign in with email and password (Figma W01).
export default function SignInPage() {
  const { user, checking, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState(location.state?.email ?? '') // from account set-up (AC-06)
  const [password, setPassword] = useState('')
  const [keepSignedIn, setKeepSignedIn] = useState(false)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
  const [busy, setBusy] = useState(false)

  if (checking) return null
  if (user) return <Navigate to={user.home_path} replace />

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    setErrors({})
    try {
      const signedIn = await signIn(email, password, keepSignedIn)
      // Go back to the page that asked for sign-in, if it belongs to this role.
      const from = location.state?.from
      const page = from?.startsWith(signedIn.home_path) ? from : signedIn.home_path
      await navigate(page, { replace: true })
    } catch (failure) {
      const { message: text, fields } = readApiError(failure)
      setErrors(fields)
      setMessage(text)
      setPassword('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout>
      <section className="auth-card" aria-labelledby="sign-in-title">
        <h1 id="sign-in-title" className="auth-card__title">
          Welcome back
        </h1>
        <p className="auth-card__subtitle">Sign in with the account given by your administrator.</p>

        <form className="auth-card__form" onSubmit={submit} noValidate>
          <Alert kind="error">{message}</Alert>
          <TextField
            label="Email"
            name="email"
            type="email"
            autoComplete="username"
            placeholder="name@agency.gov.pk"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            error={errors.email}
          />
          <TextField
            label="Password"
            name="password"
            type="password"
            autoComplete="current-password"
            placeholder="••••••••"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            error={errors.password}
          />
          <div className="auth-card__row">
            <label className="checkbox">
              <input
                type="checkbox"
                checked={keepSignedIn}
                onChange={(event) => setKeepSignedIn(event.target.checked)}
              />
              Keep me signed in
            </label>
            <Link to="/reset-password">Forgot password?</Link>
          </div>
          <Button type="submit" block busy={busy}>
            {busy ? 'Signing in…' : 'Sign in'}
          </Button>
        </form>

        <p className="auth-card__footer">
          New here? <Link to="/request-access">Request access</Link>
        </p>
      </section>
    </AuthLayout>
  )
}
