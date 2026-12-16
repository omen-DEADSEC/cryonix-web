import PropTypes from 'prop-types'

export default function Button({
  variant = 'primary',
  block = false,
  busy = false,
  children,
  ...props
}) {
  const classes = ['button', `button--${variant}`, block && 'button--block']
  return (
    <button
      type="button"
      className={classes.filter(Boolean).join(' ')}
      disabled={busy || props.disabled}
      aria-busy={busy || undefined}
      {...props}
    >
      {children}
    </button>
  )
}

Button.propTypes = {
  variant: PropTypes.oneOf(['primary', 'secondary']),
  block: PropTypes.bool,
  busy: PropTypes.bool,
  disabled: PropTypes.bool,
  children: PropTypes.node.isRequired,
}
