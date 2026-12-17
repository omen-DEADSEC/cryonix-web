import { getShelters } from '../../api/dashboard'
import Badge from '../../components/dashboard/Badge'
import DataTable from '../../components/dashboard/DataTable'
import StatCard from '../../components/dashboard/StatCard'
import ValleyPage from '../../components/dashboard/ValleyPage'
import { CheckCircleIcon, PeopleIcon, ShelterIcon } from '../../components/icons'
import { formatNumber, SHELTER_LABELS, SHELTER_TONES } from '../../dashboard/format'
import { useValleyData } from '../../dashboard/hooks'

const COLUMNS = [
  { key: 'name', label: 'Shelter', strong: true },
  { key: 'village', label: 'Village' },
  { key: 'capacity', label: 'Capacity', render: (row) => formatNumber(row.capacity) },
  { key: 'inside_now', label: 'Inside now', render: (row) => formatNumber(row.inside_now) },
  { key: 'free', label: 'Free', render: (row) => formatNumber(row.free) },
  {
    key: 'status',
    label: 'Status',
    render: (row) => <Badge tone={SHELTER_TONES[row.status]}>{SHELTER_LABELS[row.status]}</Badge>,
  },
  {
    key: 'counter',
    label: 'Counter',
    render: (row) =>
      row.counter_online ? <Badge tone="green">Online</Badge> : <Badge tone="grey">Offline</Badge>,
  },
]

const total = (rows, field) => rows.reduce((sum, row) => sum + row[field], 0)

// Figma W12: capacity and occupancy of every shelter of the valley (opened from DR-01).
export default function SheltersPage() {
  const data = useValleyData(getShelters)

  return (
    <ValleyPage
      title="Shelters"
      subtitle="Capacity and live occupancy of every shelter"
      data={data}
    >
      {(rows) => {
        const offline = rows.filter((row) => !row.counter_online).length
        return (
          <>
            <div className="kpi-grid">
              <StatCard
                icon={ShelterIcon}
                label="Shelters"
                value={rows.length}
                note={offline ? `${offline} counter offline` : 'All counters online'}
              />
              <StatCard
                icon={PeopleIcon}
                label="Total capacity"
                value={formatNumber(total(rows, 'capacity'))}
              />
              <StatCard
                icon={PeopleIcon}
                tone="orange"
                label="Inside now"
                value={formatNumber(total(rows, 'inside_now'))}
              />
              <StatCard
                icon={CheckCircleIcon}
                tone="green"
                label="Places free"
                value={formatNumber(total(rows, 'free'))}
                note="Across the valley"
              />
            </div>
            <DataTable columns={COLUMNS} rows={rows} rowKey="name" caption="Shelters" />
          </>
        )
      }}
    </ValleyPage>
  )
}
