import { useCallback, useEffect, useState } from 'react'

import { getOrganisations } from '../../api/admin'
import { readApiError } from '../../api/client'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import Badge from '../../components/dashboard/Badge'
import EmptyState from '../../components/dashboard/EmptyState'
import PageHeader from '../../components/dashboard/PageHeader'
import OrganisationDialog from '../../components/dashboard/users/OrganisationDialog'
import { PencilIcon } from '../../components/icons'

// AC-08 (FC-21), Figma W23: authorities and partners, and the valleys each one can see.
export default function OrganisationsPage() {
  const [organisations, setOrganisations] = useState(null)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [editing, setEditing] = useState(null) // {} to add, an organisation to change

  const load = useCallback(() => {
    getOrganisations()
      .then((rows) => {
        setOrganisations(rows)
        setError(null)
      })
      .catch((failure) => setError(readApiError(failure).message))
  }, [])

  useEffect(load, [load])

  return (
    <>
      <PageHeader
        title="Organisations"
        subtitle="Authorities and partner organisations, and the valleys each one can see"
        actions={<Button onClick={() => setEditing({})}>Add organisation</Button>}
      />
      <Alert kind="success">{notice}</Alert>
      <Alert kind="error">{error}</Alert>
      {organisations?.length === 0 && (
        <div className="card">
          <EmptyState title="No organisations yet" text="Add the first one." />
        </div>
      )}
      {organisations?.length > 0 && (
        <div className="table-card">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Organisation</th>
                <th scope="col">Type</th>
                <th scope="col">Valleys visible</th>
                <th scope="col">Users</th>
                <th scope="col">Can send alerts</th>
                <th scope="col">
                  <span className="visually-hidden">Edit</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {organisations.map((row) => (
                <tr key={row.id}>
                  <td className="table__strong">{row.name}</td>
                  <td>{row.kind_label}</td>
                  <td>{row.valley_names.join(', ')}</td>
                  <td>{row.user_count}</td>
                  <td>
                    <Badge tone={row.can_send_alerts ? 'green' : 'grey'}>
                      {row.can_send_alerts ? 'Yes' : 'No'}
                    </Badge>
                  </td>
                  <td className="table__action">
                    <button
                      type="button"
                      className="icon-button"
                      aria-label={`Edit ${row.name}`}
                      onClick={() => setEditing(row)}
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
      <p className="field__hint section-gap">
        Organisation staff see the data of their organisation’s valleys only. Administrators and
        officers see all valleys.
      </p>
      {editing && (
        <OrganisationDialog
          organisation={editing.id ? editing : null}
          onClose={() => setEditing(null)}
          onSaved={(saved) => {
            setEditing(null)
            setNotice(`${saved.name} is saved.`)
            load()
          }}
        />
      )}
    </>
  )
}
