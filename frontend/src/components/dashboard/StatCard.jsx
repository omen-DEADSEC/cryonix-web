import PropTypes from 'prop-types'
import { Link } from 'react-router-dom'

// Key number with an icon (Figma W03, W09, W12, W17). With `to`, the card opens that page.
export default function StatCard({ icon: Icon, label, value, note, tone = 'blue', to }) {
  const body = (
    <>
      <span className="kpi__head">
        <span className={`kpi__icon kpi__icon--${tone}`}>
          <Icon width={20} height={20} />
        </span>
        {label}
      </span>
      <span className="kpi__value">{value}</span>
      {note && <span className="kpi__note">{note}</span>}
    </>
  )
  if (!to) return <div className="card kpi">{body}</div>
  return (
    <Link to={to} className="card kpi kpi--link" aria-label={`${label}: ${value}. Open ${label}`}>
      {body}
    </Link>
  )
}

StatCard.propTypes = {
  icon: PropTypes.elementType.isRequired,
  label: PropTypes.string.isRequired,
  value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
  note: PropTypes.string,
  tone: PropTypes.oneOf(['blue', 'yellow', 'orange', 'red', 'green']),
  to: PropTypes.string,
}
