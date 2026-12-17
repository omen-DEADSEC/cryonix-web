import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { savePreferences } from '../../api/dashboard'
import { useAuth } from '../../auth/useAuth'
import Button from '../../components/Button'
import Badge from '../../components/dashboard/Badge'
import NotificationList from '../../components/dashboard/NotificationList'
import PageHeader from '../../components/dashboard/PageHeader'
import Switch from '../../components/dashboard/Switch'
import { initialsOf, ROLE_TONES } from '../../dashboard/format'
import { useNotifications } from '../../dashboard/hooks'

// Figma W26: the account, and every notification (DR-04) with the choice to get them by email.
export default function ProfilePage() {
  const { user, signOut, updateUser } = useAuth()
  const { items, unread, loaded, markRead, markAllRead } = useNotifications()
  const navigate = useNavigate()
  const [emailError, setEmailError] = useState(null)

  const openItem = async (notice) => {
    navigate(notice.link)
    if (!notice.is_read) await markRead(notice.id)
  }

  const setEmails = (on) => {
    setEmailError(null)
    savePreferences({ email_notifications: on })
      .then(updateUser)
      .catch(() => setEmailError('Could not save. Try again.'))
  }

  const leave = async () => {
    await signOut()
    navigate('/sign-in', { replace: true })
  }

  return (
    <>
      <PageHeader
        title="Profile and notifications"
        subtitle="Your account and recent notifications"
      />
      <div className="profile-grid">
        <section className="card" aria-labelledby="profile-title">
          <h2 id="profile-title" className="card__title">
            Profile
          </h2>
          <div className="profile">
            <span className="avatar avatar--large">{initialsOf(user)}</span>
            <div>
              <p className="profile__name">{user.full_name || user.email}</p>
              <Badge tone={ROLE_TONES[user.role] ?? 'grey'}>{user.role_label}</Badge>
            </div>
          </div>
          <dl className="details">
            <div>
              <dt>Name</dt>
              <dd>{user.full_name || 'Not set'}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{user.email}</dd>
            </div>
          </dl>
          <div className="button-row">
            <Link to="/reset-password" className="button button--secondary">
              Change password
            </Link>
            <Button variant="secondary" onClick={leave}>
              Sign out
            </Button>
          </div>
        </section>

        <section className="card" aria-labelledby="notifications-title">
          <div className="card__header">
            <h2 id="notifications-title" className="card__title">
              Notifications
            </h2>
            {unread > 0 && (
              <button type="button" className="link-button" onClick={markAllRead}>
                Mark all read
              </button>
            )}
          </div>
          <div className="row-list__item">
            <div>
              <p className="row-list__title">Also send them by email</p>
              <p className="muted">To {user.email}</p>
            </div>
            <Switch
              label="Send notifications by email"
              checked={user.email_notifications}
              onChange={setEmails}
            />
          </div>
          {emailError && <p className="field__error">{emailError}</p>}
          {loaded && <NotificationList items={items} onOpen={openItem} />}
        </section>
      </div>
    </>
  )
}
