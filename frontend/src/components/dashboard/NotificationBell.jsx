import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { useNotifications } from '../../dashboard/hooks'
import { BellIcon } from '../icons'
import NotificationList from './NotificationList'

const SHOWN = 6

// Bell in the top bar (DR-04): unread count, the latest notices, and each one opens its item.
export default function NotificationBell() {
  const { items, unread, refresh, markRead, markAllRead } = useNotifications()
  const [open, setOpen] = useState(false)
  const panel = useRef(null)
  const navigate = useNavigate()

  useEffect(() => {
    if (!open) return undefined
    refresh()
    const close = (event) => {
      if (
        event.key === 'Escape' ||
        (event.type === 'mousedown' && !panel.current?.contains(event.target))
      ) {
        setOpen(false)
      }
    }
    document.addEventListener('keydown', close)
    document.addEventListener('mousedown', close)
    return () => {
      document.removeEventListener('keydown', close)
      document.removeEventListener('mousedown', close)
    }
  }, [open, refresh])

  const openItem = async (notice) => {
    setOpen(false)
    await navigate(notice.link)
    if (!notice.is_read) await markRead(notice.id)
  }

  const label = unread ? `Notifications, ${unread} unread` : 'Notifications'
  return (
    <div className="bell" ref={panel}>
      <button
        type="button"
        className="icon-button"
        aria-label={label}
        aria-expanded={open}
        aria-controls="bell-panel"
        onClick={() => setOpen((value) => !value)}
      >
        <BellIcon width={20} height={20} />
        {unread > 0 && <span className="bell__count">{unread > 9 ? '9+' : unread}</span>}
      </button>
      {open && (
        <div id="bell-panel" className="bell__panel" role="dialog" aria-label="Notifications">
          <div className="bell__header">
            <p className="card__title">Notifications</p>
            {unread > 0 && (
              <button type="button" className="link-button" onClick={markAllRead}>
                Mark all read
              </button>
            )}
          </div>
          <NotificationList items={items.slice(0, SHOWN)} onOpen={openItem} compact />
          <Link to="/profile" className="bell__all" onClick={() => setOpen(false)}>
            See all notifications
          </Link>
        </div>
      )}
    </div>
  )
}
