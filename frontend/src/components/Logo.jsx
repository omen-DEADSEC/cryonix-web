import { Link } from 'react-router-dom'
import PropTypes from 'prop-types'

import { LakeIcon } from './icons'

export default function Logo({ to = '/' }) {
  return (
    <Link to={to} className="brand" aria-label="Cryonix home">
      <span className="brand__mark">
        <LakeIcon width={22} height={22} />
      </span>
      Cryonix
    </Link>
  )
}

Logo.propTypes = {
  to: PropTypes.string,
}
