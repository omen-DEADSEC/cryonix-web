import { useEffect, useState } from 'react'

import { getRoles } from '../../api/admin'
import { readApiError } from '../../api/client'
import Alert from '../../components/Alert'
import PageHeader from '../../components/dashboard/PageHeader'
import { CheckCircleIcon, ShieldIcon } from '../../components/icons'

// AC-09 (FC-22), Figma W22: each role against each action. The table comes from the server,
// which uses the same rules to refuse actions, so the page cannot disagree with it.
export default function RolesPage() {
  const [table, setTable] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    getRoles()
      .then(setTable)
      .catch((failure) => setError(readApiError(failure).message))
  }, [])

  return (
    <>
      <PageHeader
        title="Roles and permissions"
        subtitle="Role-based access. Each account has one role."
      />
      <Alert kind="error">{error}</Alert>
      {table && (
        <div className="table-card">
          <table className="table permissions">
            <thead>
              <tr>
                <th scope="col">Permission</th>
                {table.roles.map((role) => (
                  <th key={role.key} scope="col">
                    {role.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {table.actions.map((action) => (
                <tr key={action.key}>
                  <th scope="row" className="table__strong">
                    {action.label}
                  </th>
                  {table.roles.map((role) =>
                    role.allowed.includes(action.key) ? (
                      <td key={role.key} className="permissions__yes">
                        <CheckCircleIcon width={20} height={20} />
                        <span className="visually-hidden">Allowed</span>
                      </td>
                    ) : (
                      <td key={role.key} className="permissions__no">
                        <span aria-hidden="true">—</span>
                        <span className="visually-hidden">Not allowed</span>
                      </td>
                    ),
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="info-banner">
        <ShieldIcon />
        Actions a role may not do are hidden in its menus and refused by the server.
      </p>
    </>
  )
}
