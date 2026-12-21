import { useState } from 'react'
import { Link } from 'react-router-dom'

import { getLakes } from '../../api/dashboard'
import Badge from '../../components/dashboard/Badge'
import DataTable from '../../components/dashboard/DataTable'
import ValleyPage from '../../components/dashboard/ValleyPage'
import { SearchIcon } from '../../components/icons'
import { LEVEL_LABELS, LEVEL_TONES, whenText } from '../../dashboard/format'
import { useValleyData } from '../../dashboard/hooks'

const FILTERS = ['', 'advisory', 'watch', 'warning']

const COLUMNS = [
  {
    key: 'code',
    label: 'Lake',
    strong: true,
    render: (lake) => (
      <Link to={`/lakes/${lake.code}`}>
        {lake.code} · {lake.name}
      </Link>
    ),
  },
  { key: 'dam_type', label: 'Type' },
  { key: 'area_ha', label: 'Area (ha)' },
  {
    key: 'change',
    label: 'Change',
    render: (lake) =>
      `${lake.area_change_percent > 0 ? '+' : ''}${lake.area_change_percent}% vs maximum`,
  },
  { key: 'hazard_rank', label: 'Hazard rank' },
  {
    key: 'level',
    label: 'Level',
    render: (lake) => <Badge tone={LEVEL_TONES[lake.level]}>{LEVEL_LABELS[lake.level]}</Badge>,
  },
  { key: 'last_pass', label: 'Last pass', render: (lake) => whenText(lake.last_pass) },
]

// Figma W04: every monitored lake of the chosen valley (opened from the overview, DR-01).
export default function LakesPage() {
  const data = useValleyData(getLakes)
  const [level, setLevel] = useState('')
  const [query, setQuery] = useState('')

  const matches = (lake) => {
    const text = query.trim().toLowerCase()
    return (
      (!level || lake.level === level) &&
      (!text || `${lake.code} ${lake.name}`.toLowerCase().includes(text))
    )
  }

  return (
    <ValleyPage title="Lakes" subtitle="All monitored lakes in the selected valley" data={data}>
      {(lakes) => {
        const shown = lakes.filter(matches)
        return (
          <>
            <div className="toolbar">
              <label className="search-field">
                <SearchIcon />
                <span className="visually-hidden">Search by lake code or name</span>
                <input
                  type="search"
                  placeholder="Search by lake code or name"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                />
              </label>
              <div className="chips" role="group" aria-label="Level">
                {FILTERS.map((value) => (
                  <button
                    key={value || 'all'}
                    type="button"
                    className={`chip ${level === value ? 'chip--active' : ''}`}
                    aria-pressed={level === value}
                    onClick={() => setLevel(value)}
                  >
                    {value ? LEVEL_LABELS[value] : 'All'}
                  </button>
                ))}
              </div>
            </div>
            <DataTable columns={COLUMNS} rows={shown} rowKey="code" caption="Lakes" />
            <p className="field__hint section-gap">
              Showing {shown.length} of {lakes.length} lakes
            </p>
          </>
        )
      }}
    </ValleyPage>
  )
}
