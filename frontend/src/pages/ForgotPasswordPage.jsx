import { useState } from 'react'
import { Link } from 'react-router-dom'

import { requestPasswordReset } from '../api/accounts'
import { readApiError } from '../api/client'
import Alert from '../components/Alert'
import AuthLayout from '../components/AuthLayout'
import Button from '../components/Button'
import TextField from '../components/TextField'
import { ChevronLeftIcon } from '../components/icons'

// AC-05 (FC-18), step 1: ask for a reset link by email (Figma W02).
export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
  const [sent, setSent] = useState(null)
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    try {
      const answer = await requestPasswordReset(email)
      setSent(answer.detail)
    } catch (failure) {
      const { message: text, fields } = readApiError(failure)
      setErrors(fields)
      setMessage(text)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout>
      <section className="auth-card" aria-labelledby="reset-title">
        <h1 id="reset-title" className="auth-card__title">
          Reset password
        </h1>
        <p className="auth-card__subtitle">
          Enter your account email. We will send a link to set a new password.
        </p>

        {sent ? (
          <Alert kind="success">{sent}</Alert>
        ) : (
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
            <Button type="submit" block busy={busy}>
              {busy ? 'Sending…' : 'Send reset link'}
            </Button>
          </form>
        )}

        <Link to="/sign-in" className="back-link">
          <ChevronLeftIcon /> Back to sign in
        </Link>
      </section>
    </AuthLayout>
  )
}
