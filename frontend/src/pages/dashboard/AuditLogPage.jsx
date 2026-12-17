import { useEffect, useState } from 'react'

import { readApiError } from '../../api/client'
import { exportAuditLog, getAuditLog } from '../../api/dashboard'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import Badge from '../../components/dashboard/Badge'
import EmptyState from '../../components/dashboard/EmptyState'
import PageHeader from '../../components/dashboard/PageHeader'
import { ROLE_TONES, whenText } from '../../dashboard/format'
import { readBlobError, saveDownload } from '../../utils/download'

const FILTERS = [
  { value: '', label: 'All' },
  { value: 'alerts', label: 'Alerts' },
  { value: 'levels', label: 'Levels' },
  { value: 'users', label: 'Users' },
  { value: 'settings', label: 'Settings' },
]

// Figma W25: every action on alerts, levels, users and settings. DR-05 writes settings changes.
export default function AuditLogPage() {
  const [category, setCategory] = useState('')
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    getAuditLog({ category: category || undefined, page })
      .then((body) => {
        setData(body)
        setError(null)
      })
      .catch((failure) => setError(readApiError(failure).message))
  }, [category, page])

  const choose = (value) => {
    setCategory(value)
    setPage(1)
  }

  const download = async () => {
    try {
      const response = await exportAuditLog({ category: category || undefined })
      saveDownload(response, 'cryonix-audit-log.csv')
    } catch (failure) {
      setError(readApiError(await readBlobError(failure)).message)
    }
  }

  const rows = data?.results ?? []
  return (
    <>
      <PageHeader
        title="Audit log"
        subtitle="Every action on alerts, levels, users and settings"
        actions={
          <Button variant="secondary" onClick={download}>
            Export
          </Button>
        }
      />
      <div className="chips" role="group" aria-label="Show">
        {FILTERS.map((filter) => (
          <button
            key={filter.label}
            type="button"
            className={`chip ${category === filter.value ? 'chip--active' : ''}`}
            aria-pressed={category === filter.value}
            onClick={() => choose(filter.value)}
          >
            {filter.label}
          </button>
        ))}
      </div>
      <Alert kind="error">{error}</Alert>

      {data && rows.length === 0 && (
        <div className="card">
          <EmptyState title="Nothing logged here yet" text="Try another filter." />
        </div>
      )}
      {rows.length > 0 && (
        <div className="table-card">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Time</th>
                <th scope="col">User</th>
                <th scope="col">Role</th>
                <th scope="col">Action</th>
                <th scope="col">Target</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td className="table__strong">
                    <time dateTime={row.created_at}>{whenText(row.created_at)}</time>
                  </td>
                  <td>
                    {row.actor_name}
                    {row.is_sample && (
                      <span className="table__sample">
                        <Badge tone="grey">Sample</Badge>
                      </span>
                    )}
                  </td>
                  <td>
                    <Badge tone={ROLE_TONES[row.actor_role] ?? 'grey'}>
                      {row.actor_role_label}
                    </Badge>
                  </td>
                  <td>{row.action}</td>
                  <td>{row.target}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && (data.next || data.previous) && (
        <div className="pager">
          <Button variant="secondary" disabled={!data.previous} onClick={() => setPage(page - 1)}>
            Newer
          </Button>
          <span className="muted">Page {page}</span>
          <Button variant="secondary" disabled={!data.next} onClick={() => setPage(page + 1)}>
            Older
          </Button>
        </div>
      )}
    </>
  )
}
