import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { savePreferences } from '../../api/dashboard'
import { useAuth } from '../../auth/useAuth'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import Badge from '../../components/dashboard/Badge'
import NotificationList from '../../components/dashboard/NotificationList'
import PageHeader from '../../components/dashboard/PageHeader'
import {
  ChangePasswordDialog,
  EditProfileDialog,
} from '../../components/dashboard/profile/ProfileDialogs'
import Switch from '../../components/dashboard/Switch'
import { initialsOf, ROLE_TONES } from '../../dashboard/format'
import { useNotifications } from '../../dashboard/hooks'

// AC-11: one switch for each notification type the user's role receives
const KIND_CHOICES = {
  lake: {
    field: 'lake_notifications',
    title: 'Lake level changes',
    text: 'A lake moves to Advisory, Watch or Warning',
  },
  node: {
    field: 'node_notifications',
    title: 'Network faults',
    text: 'A LoRa node stops reporting',
  },
}

// Figma W26: the account (AC-11: name, phone, password), every notification (DR-04), and
// which notification types to receive and whether by email too (AC-11, DR-04).
export default function ProfilePage() {
  const { user, signOut, updateUser } = useAuth()
  const { items, unread, loaded, markRead, markAllRead } = useNotifications()
  const navigate = useNavigate()
  const [emailError, setEmailError] = useState(null)
  const [dialog, setDialog] = useState(null)
  const [notice, setNotice] = useState(null)

  const openItem = async (notice) => {
    await navigate(notice.link)
    if (!notice.is_read) await markRead(notice.id)
  }

  const setChoice = (field, on) => {
    setEmailError(null)
    savePreferences({ [field]: on })
      .then(updateUser)
      .catch(() => setEmailError('Could not save. Try again.'))
  }

  const closeWith = (text) => {
    setDialog(null)
    setNotice(text)
  }

  const leave = async () => {
    await signOut()
    await navigate('/sign-in', { replace: true })
  }

  return (
    <>
      <PageHeader
        title="Profile and notifications"
        subtitle="Your account and recent notifications"
      />
      <Alert kind="success">{notice}</Alert>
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
            <div>
              <dt>Mobile number</dt>
              <dd>{user.phone || 'Not set'}</dd>
            </div>
            {user.organisation && (
              <div>
                <dt>Organisation</dt>
                <dd>{user.organisation}</dd>
              </div>
            )}
          </dl>
          <div className="button-row">
            <Button variant="secondary" onClick={() => setDialog('profile')}>
              Edit profile
            </Button>
            <Button variant="secondary" onClick={() => setDialog('password')}>
              Change password
            </Button>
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
          {(user.notification_kinds ?? []).map((kind) => {
            const choice = KIND_CHOICES[kind]
            return (
              <div key={kind} className="row-list__item">
                <div>
                  <p className="row-list__title">{choice.title}</p>
                  <p className="muted">{choice.text}</p>
                </div>
                <Switch
                  label={`Notifications: ${choice.title}`}
                  checked={user[choice.field]}
                  onChange={(on) => setChoice(choice.field, on)}
                />
              </div>
            )
          })}
          <div className="row-list__item">
            <div>
              <p className="row-list__title">Also send them by email</p>
              <p className="muted">To {user.email}</p>
            </div>
            <Switch
              label="Send notifications by email"
              checked={user.email_notifications}
              onChange={(on) => setChoice('email_notifications', on)}
            />
          </div>
          {emailError && <p className="field__error">{emailError}</p>}
          {loaded && <NotificationList items={items} onOpen={openItem} />}
        </section>
      </div>
      {dialog === 'profile' && (
        <EditProfileDialog
          user={user}
          onClose={() => setDialog(null)}
          onSaved={(saved) => {
            updateUser(saved)
            closeWith('Your profile is saved.')
          }}
        />
      )}
      {dialog === 'password' && (
        <ChangePasswordDialog
          onClose={() => setDialog(null)}
          onSaved={(answer) => closeWith(answer.detail)}
        />
      )}
    </>
  )
}
