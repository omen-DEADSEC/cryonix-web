import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { confirmPasswordReset } from '../api/accounts'
import Alert from '../components/Alert'
import AuthLayout from '../components/AuthLayout'
import NewPasswordForm from '../components/NewPasswordForm'
import { ChevronLeftIcon } from '../components/icons'

// AC-05 (FC-18), step 2: the link from the email opens this page. It works once, for 30 minutes.
export default function SetNewPasswordPage() {
  const { uid, token } = useParams()
  const [invalidLink, setInvalidLink] = useState(null)
  const [done, setDone] = useState(null)

  // One of three states: password saved, link no longer valid, or the form.
  let body
  if (done) {
    body = (
      <>
        <Alert kind="success">{done}</Alert>
        <Link to="/sign-in" className="button button--primary button--block">
          Sign in
        </Link>
      </>
    )
  } else if (invalidLink) {
    body = (
      <>
        <Alert kind="error">{invalidLink}</Alert>
        <Link to="/reset-password" className="button button--primary button--block">
          Ask for a new link
        </Link>
      </>
    )
  } else {
    body = (
      <NewPasswordForm
        save={(password) => confirmPasswordReset(uid, token, password)}
        submitLabel="Save new password"
        onDone={(answer) => setDone(answer.detail)}
        onLinkInvalid={setInvalidLink}
      />
    )
  }

  return (
    <AuthLayout>
      <section className="auth-card" aria-labelledby="new-password-title">
        <h1 id="new-password-title" className="auth-card__title">
          Set a new password
        </h1>

        {body}

        <Link to="/sign-in" className="back-link">
          <ChevronLeftIcon /> Back to sign in
        </Link>
      </section>
    </AuthLayout>
  )
}
