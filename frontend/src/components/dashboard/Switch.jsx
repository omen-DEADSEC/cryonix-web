import PropTypes from 'prop-types'

import Badge from './Badge'

// On/Off switch used in Settings (valleys, channels) and for accounts (AC-07). Shows the state as a badge too.
export default function Switch({
  label,
  checked,
  onChange,
  onText = 'On',
  offText = 'Off',
  disabled = false,
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      className={`switch ${checked ? 'switch--on' : ''}`}
      onClick={() => onChange(!checked)}
    >
      <Badge tone={checked ? 'green' : 'grey'}>{checked ? onText : offText}</Badge>
      <span className="switch__track">
        <span className="switch__thumb" />
      </span>
    </button>
  )
}

Switch.propTypes = {
  label: PropTypes.string.isRequired,
  checked: PropTypes.bool.isRequired,
  onChange: PropTypes.func.isRequired,
  onText: PropTypes.string,
  offText: PropTypes.string,
  disabled: PropTypes.bool,
}
