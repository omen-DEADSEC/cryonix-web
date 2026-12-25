import PropTypes from 'prop-types'

// Coloured label: lake levels (W04, with an icon: LevelBadge), roles (W25), notification kinds (W26), On/Active (W24), sample data.
const TONES = ['red', 'orange', 'yellow', 'green', 'blue', 'grey']

export default function Badge({ tone = 'grey', icon: Icon, children }) {
  return (
    <span className={`badge badge--${tone}`}>
      {Icon && <Icon width={14} height={14} />}
      {children}
    </span>
  )
}

Badge.propTypes = {
  tone: PropTypes.oneOf(TONES),
  icon: PropTypes.elementType,
  children: PropTypes.node.isRequired,
}
