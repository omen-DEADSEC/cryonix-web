import { useState } from 'react'
import { Link } from 'react-router-dom'

import { getAlerts } from '../../api/dashboard'
import Badge from '../../components/dashboard/Badge'
import DataTable from '../../components/dashboard/DataTable'
import LevelBadge from '../../components/dashboard/LevelBadge'
import ValleyPage from '../../components/dashboard/ValleyPage'
import { ShieldIcon } from '../../components/icons'
import { LEVEL_LABELS, whenText } from '../../dashboard/format'
import { useValleyData } from '../../dashboard/hooks'

const FILTERS = [
  { value: '', label: 'All' },
  { value: 'active', label: 'Active' },
  { value: 'closed', label: 'Past' },
]

const COLUMNS = [
  {
    key: 'code',
    label: 'Alert',
    strong: true,
    render: (alert) => (
      <>
        {alert.code} · lake <Link to={`/lakes/${alert.lake}`}>{alert.lake}</Link>
      </>
    ),
  },
  {
    key: 'level',
    label: 'Level',
    render: (alert) => (
      <>
        <LevelBadge level={alert.level} />
        {alert.is_above_its_lake && (
          <span className="table__label">
            <Badge tone="red">Check: lake is now at {LEVEL_LABELS[alert.lake_level]}</Badge>
          </span>
        )}
      </>
    ),
  },
  {
    key: 'area',
    label: 'Area',
    render: (alert) => alert.delivery.map((row) => row.village).join(', '),
  },
  { key: 'sent_at', label: 'Sent', render: (alert) => whenText(alert.sent_at) },
  { key: 'delivered', label: 'Delivered', render: (alert) => `${alert.delivered_percent}%` },
  {
    key: 'status',
    label: 'Status',
    render: (alert) =>
      alert.status === 'active' ? (
        <Badge tone="orange">Active</Badge>
      ) : (
        <Badge tone="green">Closed</Badge>
      ),
  },
]

// Figma W14: active and past alerts of the chosen valley (opened from the overview, DR-01).
export default function AlertsPage() {
  const data = useValleyData(getAlerts)
  const [status, setStatus] = useState('')

  return (
    <ValleyPage
      title="Alerts"
      subtitle="Active and past alerts for the selected valley"
      data={data}
    >
      {(alerts) => (
        <>
          {alerts.some((alert) => alert.is_above_its_lake) && (
            <p className="info-banner info-banner--first">
              <ShieldIcon />
              An active alert is higher than its lake. Its villages see the alert until it is
              closed.
            </p>
          )}
          <div className="chips" role="group" aria-label="Show">
            {FILTERS.map((filter) => (
              <button
                key={filter.label}
                type="button"
                className={`chip ${status === filter.value ? 'chip--active' : ''}`}
                aria-pressed={status === filter.value}
                onClick={() => setStatus(filter.value)}
              >
                {filter.label}
              </button>
            ))}
          </div>
          <DataTable
            columns={COLUMNS}
            rows={alerts.filter((alert) => !status || alert.status === status)}
            rowKey="code"
            caption="Alerts"
          />
        </>
      )}
    </ValleyPage>
  )
}
