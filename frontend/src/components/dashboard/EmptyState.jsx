import PropTypes from 'prop-types'

import { SearchIcon } from '../icons'

// Empty state from Figma W26
export default function EmptyState({ title, text, action }) {
  return (
    <div className="empty-state">
      <span className="empty-state__icon">
        <SearchIcon width={24} height={24} />
      </span>
      <p className="empty-state__title">{title}</p>
      {text && <p className="empty-state__text">{text}</p>}
      {action}
    </div>
  )
}

EmptyState.propTypes = {
  title: PropTypes.string.isRequired,
  text: PropTypes.string,
  action: PropTypes.node,
}
