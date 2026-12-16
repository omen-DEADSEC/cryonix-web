import PropTypes from 'prop-types'

/** A message box. Errors are announced at once; other messages politely. */
export default function Alert({ kind = 'info', children }) {
  if (!children) return null
  return (
    <div className={`alert alert--${kind}`} role={kind === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  )
}

Alert.propTypes = {
  kind: PropTypes.oneOf(['info', 'success', 'error']),
  children: PropTypes.node,
}
