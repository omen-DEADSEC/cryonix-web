import { useNavigate } from 'react-router-dom'
import PropTypes from 'prop-types'

import { useAuth } from '../auth/useAuth'
import Button from '../components/Button'
import Logo from '../components/Logo'
import ThemeToggle from '../components/ThemeToggle'

// The home screen each role opens after sign-in (AC-04). The dashboards come in later stories.
export default function RoleHomePage({ title }) {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()

  const leave = async () => {
    await signOut()
    navigate('/sign-in', { replace: true })
  }

  return (
    <div className="home">
      <header className="home__bar">
        <Logo to={user.home_path} />
        <div className="home__bar-actions">
          <ThemeToggle />
          <Button variant="secondary" onClick={leave}>
            Sign out
          </Button>
        </div>
      </header>
      <main className="home__main">
        <h1 className="home__title">{title}</h1>
        <p>
          Signed in as <strong>{user.full_name || user.email}</strong> ({user.role_label}).
        </p>
        <p className="home__muted">This dashboard is built in a later sprint.</p>
      </main>
    </div>
  )
}

RoleHomePage.propTypes = {
  title: PropTypes.string.isRequired,
}
