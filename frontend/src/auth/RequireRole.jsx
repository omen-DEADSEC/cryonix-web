import { Navigate, useLocation } from 'react-router-dom'
import PropTypes from 'prop-types'

import { useAuth } from './useAuth'

/** Shows the page only to a signed-in user with one of the given roles. */
export default function RequireRole({ roles, children }) {
  const { user, checking, hasLeft } = useAuth()
  const location = useLocation()

  if (checking) return null
  if (!user) {
    const from = `${location.pathname}${location.search}`
    return <Navigate to="/sign-in" replace state={hasLeft ? null : { from }} />
  }
  if (!roles.includes(user.role)) return <Navigate to={user.home_path} replace />
  return children
}

RequireRole.propTypes = {
  roles: PropTypes.arrayOf(PropTypes.string).isRequired,
  children: PropTypes.node.isRequired,
}
