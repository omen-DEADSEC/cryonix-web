import { Navigate } from 'react-router-dom'
import PropTypes from 'prop-types'

import { useAuth } from './useAuth'

/**
 * AC-09: shows the page only when the user's role allows the action.
 * Used inside the dashboard layout, which already checks sign-in. The server checks again.
 */
export default function RequirePermission({ action, children }) {
  const { user } = useAuth()
  if (!user?.permissions?.includes(action)) return <Navigate to={user?.home_path ?? '/'} replace />
  return children
}

RequirePermission.propTypes = {
  action: PropTypes.string.isRequired,
  children: PropTypes.node.isRequired,
}
