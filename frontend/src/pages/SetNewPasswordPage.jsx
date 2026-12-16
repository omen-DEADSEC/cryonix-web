import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { confirmPasswordReset } from '../api/accounts'
import { readApiError } from '../api/client'
import Alert from '../components/Alert'
import AuthLayout from '../components/AuthLayout'
import Button from '../components/Button'
import TextField from '../components/TextField'
import { ChevronLeftIcon } from '../components/icons'

// AC-05 (FC-18), step 2: the link from the email opens this page. It works once, for 30 minutes.
export default function SetNewPasswordPage() {
  const { uid, token } = useParams()
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
  const [linkInvalid, setLinkInvalid] = useState(false)
  const [done, setDone] = useState(null)
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setMessage(null)
    if (password !== repeat) {
      setErrors({ repeat: 'The two passwords are not the same.' })
      return
    }
    setBusy(true)
    try {
      const answer = await confirmPasswordReset(uid, token, password)
      setDone(answer.detail)
    } catch (failure) {
      const { message: text, fields } = readApiError(failure)
      if (fields.token || fields.uid) {
        setLinkInvalid(true)
        setMessage(fields.token ?? fields.uid)
      } else {
        setErrors({ password: fields.new_password })
        setMessage(text)
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout>
      <section className="auth-card" aria-labelledby="new-password-title">
        <h1 id="new-password-title" className="auth-card__title">
          Set a new password
        </h1>

        {done ? (
          <>
            <Alert kind="success">{done}</Alert>
            <Link to="/sign-in" className="button button--primary button--block">
              Sign in
            </Link>
          </>
        ) : linkInvalid ? (
          <>
            <Alert kind="error">{message}</Alert>
            <Link to="/reset-password" className="button button--primary button--block">
              Ask for a new link
            </Link>
          </>
        ) : (
          <>
            <p className="auth-card__subtitle">
              Use at least 8 characters. Avoid common words and your name.
            </p>
            <form className="auth-card__form" onSubmit={submit} noValidate>
              <Alert kind="error">{message}</Alert>
              <TextField
                label="New password"
                name="new_password"
                type="password"
                autoComplete="new-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                error={errors.password}
              />
              <TextField
                label="Repeat new password"
                name="repeat_password"
                type="password"
                autoComplete="new-password"
                required
                value={repeat}
                onChange={(event) => setRepeat(event.target.value)}
                error={errors.repeat}
              />
              <Button type="submit" block busy={busy}>
                {busy ? 'Saving…' : 'Save new password'}
              </Button>
            </form>
          </>
        )}

        <Link to="/sign-in" className="back-link">
          <ChevronLeftIcon /> Back to sign in
        </Link>
      </section>
    </AuthLayout>
  )
}
