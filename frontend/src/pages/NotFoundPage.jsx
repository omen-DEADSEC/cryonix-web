import { Link } from 'react-router-dom'

import AuthLayout from '../components/AuthLayout'

export default function NotFoundPage() {
  return (
    <AuthLayout>
      <section className="auth-card" aria-labelledby="not-found-title">
        <h1 id="not-found-title" className="auth-card__title">
          Page not found
        </h1>
        <p className="auth-card__subtitle">The address may be wrong, or the page has moved.</p>
        <Link to="/" className="button button--primary button--block">
          Go to the start page
        </Link>
      </section>
    </AuthLayout>
  )
}
