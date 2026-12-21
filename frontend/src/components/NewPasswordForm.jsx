import PropTypes from 'prop-types'
import { useState } from 'react'

import { readApiError } from '../api/client'
import Alert from './Alert'
import Button from './Button'
import TextField from './TextField'

/**
 * New password + repeat, used by "Set a new password" (AC-05) and "Set up your account" (AC-06).
 * `save(password)` sends it; a `token`/`uid` error means the link is no longer valid.
 */
export default function NewPasswordForm({ save, submitLabel, onDone, onLinkInvalid }) {
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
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
      onDone(await save(password))
    } catch (failure) {
      const { message: text, fields } = readApiError(failure)
      if (fields.token || fields.uid) {
        onLinkInvalid(fields.token ?? fields.uid)
      } else {
        setErrors({ password: fields.new_password })
        setMessage(text)
      }
    } finally {
      setBusy(false)
    }
  }

  return (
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
          {busy ? 'Saving…' : submitLabel}
        </Button>
      </form>
    </>
  )
}

NewPasswordForm.propTypes = {
  save: PropTypes.func.isRequired,
  submitLabel: PropTypes.string.isRequired,
  onDone: PropTypes.func.isRequired,
  onLinkInvalid: PropTypes.func.isRequired,
}
