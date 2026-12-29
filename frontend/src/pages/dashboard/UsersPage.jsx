import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { getOrganisations, getUsers, inviteAgain } from '../../api/admin'
import { readApiError } from '../../api/client'
import { useAuth } from '../../auth/useAuth'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import Badge from '../../components/dashboard/Badge'
import EmptyState from '../../components/dashboard/EmptyState'
import PageHeader from '../../components/dashboard/PageHeader'
import AccountRequests from '../../components/dashboard/users/AccountRequests'
import { EditUserDialog, InviteDialog } from '../../components/dashboard/users/UserDialogs'
import { PencilIcon, SearchIcon } from '../../components/icons'
import { ROLE_TONES, STATUS_LABELS } from '../../dashboard/format'
import { useNotifications } from '../../dashboard/hooks'

const ROLE_FILTERS = [
  { value: '', label: 'All roles' },
  { value: 'admin', label: 'Administrators' },
  { value: 'officer', label: 'Officers' },
  { value: 'staff', label: 'Organisation staff' },
]

// Figma W21: users, their role, organisation, valleys and status.
// AC-06 account requests and invitations, AC-07 role change and switch off.
export default function UsersPage() {
  const { user: me } = useAuth()
  const { refresh } = useNotifications()
  const [query, setQuery] = useState('')
  const [role, setRole] = useState('')
  const [users, setUsers] = useState(null)
  const [organisations, setOrganisations] = useState([])
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [dialog, setDialog] = useState(null)

  const load = useCallback(() => {
    getUsers({ q: query.trim() || undefined, role: role || undefined })
      .then((rows) => {
        setUsers(rows)
        setError(null)
      })
      .catch((failure) => setError(readApiError(failure).message))
  }, [query, role])

  useEffect(() => {
    const timer = setTimeout(load, 250) // wait for the typing to pause
    return () => clearTimeout(timer)
  }, [load])

  useEffect(() => {
    getOrganisations()
      .then(setOrganisations)
      .catch((failure) => setError(readApiError(failure).message))
  }, [])

  const saved = (text) => {
    setDialog(null)
    setNotice(text)
    load()
    refresh() // the number beside the menu item
  }

  // AC-06: the set-up link ends after 24 hours; this emails a new one
  const sendAgain = (user) => {
    setNotice(null)
    inviteAgain(user.id)
      .then(() => saved(`A new invitation was sent to ${user.email}.`))
      .catch((failure) => setError(readApiError(failure).message))
  }

  return (
    <>
      <PageHeader
        title="Users and roles"
        subtitle="Accounts are created by an administrator. Access depends on role."
        actions={<Button onClick={() => setDialog({ kind: 'invite' })}>Invite user</Button>}
      />
      <div className="toolbar">
        <label className="search-field">
          <SearchIcon />
          <span className="visually-hidden">Search by name or email</span>
          <input
            type="search"
            placeholder="Search by name or email"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <div className="chips" role="group" aria-label="Role">
          {ROLE_FILTERS.map((filter) => (
            <button
              key={filter.label}
              type="button"
              className={`chip ${role === filter.value ? 'chip--active' : ''}`}
              aria-pressed={role === filter.value}
              onClick={() => setRole(filter.value)}
            >
              {filter.label}
            </button>
          ))}
        </div>
        <Link to="/users/roles" className="button button--secondary toolbar__end">
          Roles and permissions
        </Link>
      </div>
      <Alert kind="success">{notice}</Alert>
      <Alert kind="error">{error}</Alert>

      {users?.length === 0 && (
        <div className="card">
          <EmptyState title="No users found" text="Try another search or role." />
        </div>
      )}
      {users?.length > 0 && (
        <div className="table-card">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">User</th>
                <th scope="col">Role</th>
                <th scope="col">Organisation</th>
                <th scope="col">Valleys</th>
                <th scope="col">Status</th>
                <th scope="col">
                  <span className="visually-hidden">Edit</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {users.map((row) => (
                <tr key={row.id}>
                  <td>
                    <span className="table__strong">{row.full_name || row.email}</span>
                    <span className="table__sub">{row.email}</span>
                  </td>
                  <td>
                    <Badge tone={ROLE_TONES[row.role]}>{row.role_label}</Badge>
                  </td>
                  <td>{row.organisation_name ?? '—'}</td>
                  <td>{row.valleys}</td>
                  <td>
                    {row.status === 'off' ? (
                      <Badge tone="grey">{STATUS_LABELS.off}</Badge>
                    ) : (
                      STATUS_LABELS[row.status]
                    )}
                    {row.status === 'invited' && (
                      <button type="button" className="link-button" onClick={() => sendAgain(row)}>
                        Send invitation again
                      </button>
                    )}
                  </td>
                  <td className="table__action">
                    <button
                      type="button"
                      className="icon-button"
                      aria-label={`Edit ${row.full_name || row.email}`}
                      onClick={() => setDialog({ kind: 'edit', user: row })}
                    >
                      <PencilIcon />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <AccountRequests organisations={organisations} onDecided={load} onNotice={setNotice} />

      {dialog?.kind === 'invite' && (
        <InviteDialog
          organisations={organisations}
          onClose={() => setDialog(null)}
          onSaved={(created) => saved(`Invitation sent to ${created.email}.`)}
        />
      )}
      {dialog?.kind === 'edit' && (
        <EditUserDialog
          user={dialog.user}
          isSelf={dialog.user.id === me.id}
          organisations={organisations}
          onClose={() => setDialog(null)}
          onSaved={(changed) => saved(`${changed.full_name || changed.email} is saved.`)}
        />
      )}
    </>
  )
}
