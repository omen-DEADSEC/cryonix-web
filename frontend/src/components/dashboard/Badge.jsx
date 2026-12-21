import PropTypes from 'prop-types'

// Coloured label: roles (W25), notification kinds (W26), On/Active (W24), sample data.
const TONES = ['red', 'orange', 'yellow', 'green', 'blue', 'grey']

export default function Badge({ tone = 'grey', children }) {
  return <span className={`badge badge--${tone}`}>{children}</span>
}

Badge.propTypes = {
  tone: PropTypes.oneOf(TONES),
  children: PropTypes.node.isRequired,
}
