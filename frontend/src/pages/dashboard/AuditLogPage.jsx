import { useEffect, useState } from 'react'

import { readApiError } from '../../api/client'
import { getAuditActors } from '../../api/admin'
import { exportAuditLog, getAuditLog } from '../../api/dashboard'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import Badge from '../../components/dashboard/Badge'
import EmptyState from '../../components/dashboard/EmptyState'
import PageHeader from '../../components/dashboard/PageHeader'
import SelectField from '../../components/SelectField'
import TextField from '../../components/TextField'
import { ROLE_TONES, whenText } from '../../dashboard/format'
import { readBlobError, saveDownload } from '../../utils/download'

const FILTERS = [
  { value: '', label: 'All' },
  { value: 'alerts', label: 'Alerts' },
  { value: 'levels', label: 'Levels' },
  { value: 'users', label: 'Users' },
  { value: 'settings', label: 'Settings' },
]

const NO_FILTERS = { category: '', actor: '', q: '', start: '', end: '' }

// Only the filters that are set are sent
const paramsOf = (filters) =>
  Object.fromEntries(Object.entries(filters).filter(([, value]) => value !== ''))

// Figma W25: every action on alerts, levels, users and settings (DR-05),
// with sign-ins and user changes (AC-10), filtered by action, user and date.
export default function AuditLogPage() {
  const [filters, setFilters] = useState(NO_FILTERS)
  const [actors, setActors] = useState([])
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})

  useEffect(() => {
    const timer = setTimeout(() => {
      getAuditLog({ ...paramsOf(filters), page })
        .then((body) => {
          setData(body)
          setError(null)
          setFieldErrors({})
        })
        .catch((failure) => {
          const { message, fields } = readApiError(failure)
          setFieldErrors(fields)
          setError(message)
        })
    }, 250) // wait for the typing to pause
    return () => clearTimeout(timer)
  }, [filters, page])

  useEffect(() => {
    getAuditActors()
      .then(setActors)
      .catch(() => setActors([]))
  }, [])

  const setFilter = (name, value) => {
    setFilters((current) => ({ ...current, [name]: value }))
    setPage(1)
  }
  const update = (event) => setFilter(event.target.name, event.target.value)
  const category = filters.category

  const download = async () => {
    try {
      const response = await exportAuditLog(paramsOf(filters))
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
            onClick={() => setFilter('category', filter.value)}
          >
            {filter.label}
          </button>
        ))}
      </div>
      <div className="filters">
        <TextField
          label="Search"
          name="q"
          type="search"
          placeholder="Action or target"
          value={filters.q}
          onChange={update}
        />
        <SelectField
          label="User"
          name="actor"
          value={filters.actor}
          options={[
            { value: '', label: 'Everyone' },
            ...actors.map((actor) => ({ value: actor.id, label: actor.name })),
          ]}
          onChange={update}
        />
        <TextField
          label="From"
          name="start"
          type="date"
          value={filters.start}
          error={fieldErrors.start}
          onChange={update}
        />
        <TextField
          label="To"
          name="end"
          type="date"
          value={filters.end}
          error={fieldErrors.end}
          onChange={update}
        />
        <Button variant="secondary" onClick={() => setFilters(NO_FILTERS)}>
          Clear
        </Button>
      </div>
      <Alert kind="error">{error}</Alert>
      <p className="field__hint filters-note">
        Entries are kept as written: nobody can edit or delete them.
      </p>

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
