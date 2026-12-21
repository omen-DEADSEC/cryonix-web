import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { setUpAccount } from '../api/admin'
import Alert from '../components/Alert'
import AuthLayout from '../components/AuthLayout'
import NewPasswordForm from '../components/NewPasswordForm'

// AC-06 (FC-19): the link in the "your Cryonix account is ready" email. Works once, for 24 hours.
export default function AccountSetupPage() {
  const { token } = useParams()
  const [invalidLink, setInvalidLink] = useState(null)
  const [done, setDone] = useState(null)

  let body
  if (done) {
    body = (
      <>
        <Alert kind="success">{done.detail}</Alert>
        <Link
          to="/sign-in"
          state={{ email: done.email }}
          className="button button--primary button--block"
        >
          Sign in
        </Link>
      </>
    )
  } else if (invalidLink) {
    body = <Alert kind="error">{invalidLink}</Alert>
  } else {
    body = (
      <NewPasswordForm
        save={(password) => setUpAccount(token, password)}
        submitLabel="Set password"
        onDone={setDone}
        onLinkInvalid={setInvalidLink}
      />
    )
  }

  return (
    <AuthLayout>
      <section className="auth-card" aria-labelledby="setup-title">
        <h1 id="setup-title" className="auth-card__title">
          Set up your account
        </h1>
        {body}
      </section>
    </AuthLayout>
  )
}
