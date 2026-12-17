import { useState } from 'react'
import { Link } from 'react-router-dom'

import { getExposure } from '../../api/dashboard'
import DataTable from '../../components/dashboard/DataTable'
import StatCard from '../../components/dashboard/StatCard'
import ValleyPage from '../../components/dashboard/ValleyPage'
import { BuildingIcon, PeopleIcon, ShieldIcon, WavesIcon } from '../../components/icons'
import { formatNumber } from '../../dashboard/format'
import { useValleyData } from '../../dashboard/hooks'

const COLUMNS = [
  {
    key: 'lake',
    label: 'Lake',
    strong: true,
    render: (row) => <Link to={`/lakes/${row.lake}`}>{row.lake}</Link>,
  },
  { key: 'people', label: 'People', render: (row) => formatNumber(row.people) },
  { key: 'buildings', label: 'Buildings', render: (row) => formatNumber(row.buildings) },
  { key: 'services', label: 'Services inside' },
]

const total = (rows, field) => rows.reduce((sum, row) => sum + row[field], 0)

// Figma W09: people, buildings and services inside each flood scenario of the valley.
export default function ExposurePage() {
  const data = useValleyData(getExposure)
  const [chosen, setChosen] = useState(null)

  return (
    <ValleyPage
      title="Exposure"
      subtitle="People, buildings and services inside the selected flood scenario"
      data={data}
    >
      {(rows) => {
        const scenarios = [...new Set(rows.map((row) => row.scenario))]
        const scenario = scenarios.includes(chosen) ? chosen : scenarios.at(-1)
        const shown = rows.filter((row) => row.scenario === scenario)
        return (
          <>
            <div className="chips" role="group" aria-label="Flood scenario">
              {scenarios.map((name) => (
                <button
                  key={name}
                  type="button"
                  className={`chip ${scenario === name ? 'chip--active' : ''}`}
                  aria-pressed={scenario === name}
                  onClick={() => setChosen(name)}
                >
                  {name}
                </button>
              ))}
            </div>
            <div className="kpi-grid">
              <StatCard
                icon={PeopleIcon}
                tone="red"
                label="People in flood zone"
                value={formatNumber(total(shown, 'people'))}
                note="Estimate from open data"
              />
              <StatCard
                icon={BuildingIcon}
                label="Buildings"
                value={formatNumber(total(shown, 'buildings'))}
                note="From building footprints"
              />
              <StatCard
                icon={WavesIcon}
                label="Lakes in this scenario"
                value={shown.length}
                note={scenario}
              />
            </div>
            <DataTable columns={COLUMNS} rows={shown} rowKey="lake" caption="Exposure per lake" />
            <p className="info-banner">
              <ShieldIcon />
              Figures are estimates. No village-level census is published.
            </p>
          </>
        )
      }}
    </ValleyPage>
  )
}
