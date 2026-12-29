import PropTypes from 'prop-types'

import { whenText } from '../../dashboard/format'
import Badge from './Badge'
import EmptyState from './EmptyState'

const KIND_TONES = { lake: 'orange', node: 'red', account: 'blue' }

// Notifications as in Figma W26: title, time and detail, and a kind badge. Unread ones are marked.
export default function NotificationList({ items, onOpen, compact = false }) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No notifications yet"
        text="You will see flagged lakes, silent network nodes and other work that waits here."
      />
    )
  }
  return (
    <ul className={`notice-list ${compact ? 'notice-list--compact' : ''}`}>
      {items.map((notice) => (
        <li key={notice.id}>
          <button
            type="button"
            className={`notice ${notice.is_read ? '' : 'notice--unread'}`}
            onClick={() => onOpen(notice)}
          >
            <span className="notice__text">
              <span className="notice__title">
                {!notice.is_read && <span className="notice__dot" aria-label="Unread" />}
                {notice.title}
              </span>
              <span className="notice__meta">
                {whenText(notice.created_at)}
                {!compact && notice.body && ` · ${notice.body}`}
              </span>
            </span>
            <Badge tone={KIND_TONES[notice.kind] ?? 'grey'}>{notice.kind_label}</Badge>
          </button>
        </li>
      ))}
    </ul>
  )
}

NotificationList.propTypes = {
  items: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.number.isRequired,
      kind: PropTypes.string.isRequired,
      kind_label: PropTypes.string.isRequired,
      title: PropTypes.string.isRequired,
      body: PropTypes.string,
      link: PropTypes.string.isRequired,
      created_at: PropTypes.string.isRequired,
      is_read: PropTypes.bool.isRequired,
    }),
  ).isRequired,
  onOpen: PropTypes.func.isRequired,
  compact: PropTypes.bool,
}
