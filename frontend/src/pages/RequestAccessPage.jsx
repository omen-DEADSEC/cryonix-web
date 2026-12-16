import { useState } from 'react'
import { Link } from 'react-router-dom'

import { requestAccount } from '../api/accounts'
import { readApiError } from '../api/client'
import Alert from '../components/Alert'
import AuthLayout from '../components/AuthLayout'
import Button from '../components/Button'
import TextField from '../components/TextField'
import { ChevronLeftIcon } from '../components/icons'

const EMPTY = { full_name: '', email: '', organisation: '', reason: '' }

// AC-02 (FC-15): staff of an authority or organisation ask the administrator for an account.
export default function RequestAccessPage() {
  const [form, setForm] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
  const [done, setDone] = useState(null)
  const [busy, setBusy] = useState(false)

  const update = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: undefined }))
  }

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    try {
      const answer = await requestAccount(form)
      setDone(answer.detail)
      setForm(EMPTY)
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
      <section className="auth-card" aria-labelledby="request-title">
        <h1 id="request-title" className="auth-card__title">
          Request access
        </h1>
        <p className="auth-card__subtitle">
          Accounts are for staff of authorities and organisations. An administrator checks every
          request.
        </p>

        {done ? (
          <Alert kind="success">{done}</Alert>
        ) : (
          <form className="auth-card__form" onSubmit={submit} noValidate>
            <Alert kind="error">{message}</Alert>
            <TextField
              label="Full name"
              name="full_name"
              autoComplete="name"
              required
              value={form.full_name}
              onChange={update}
              error={errors.full_name}
            />
            <TextField
              label="Official email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="name@agency.gov.pk"
              required
              value={form.email}
              onChange={update}
              error={errors.email}
            />
            <TextField
              label="Organisation"
              name="organisation"
              autoComplete="organization"
              placeholder="GB-DMA, PDMA, AKAH…"
              required
              value={form.organisation}
              onChange={update}
              error={errors.organisation}
            />
            <TextField
              label="Why do you need access?"
              name="reason"
              multiline
              maxLength={1000}
              required
              value={form.reason}
              onChange={update}
              error={errors.reason}
            />
            <Button type="submit" block busy={busy}>
              {busy ? 'Sending…' : 'Send request'}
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
