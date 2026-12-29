import PropTypes from 'prop-types'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { getLakes } from '../../api/dashboard'
import Button from '../../components/Button'
import Badge from '../../components/dashboard/Badge'
import DataTable from '../../components/dashboard/DataTable'
import EmptyState from '../../components/dashboard/EmptyState'
import LevelBadge from '../../components/dashboard/LevelBadge'
import LevelLegend from '../../components/dashboard/LevelLegend'
import MapPanel from '../../components/dashboard/MapPanel'
import NeedsReviewBadge from '../../components/dashboard/NeedsReviewBadge'
import ValleyPage from '../../components/dashboard/ValleyPage'
import { SearchIcon } from '../../components/icons'
import SelectField from '../../components/SelectField'
import { areaKm2, LAKE_LEVELS, LEVEL_LABELS, signedPercent, whenText } from '../../dashboard/format'
import { useValley, useValleyData } from '../../dashboard/hooks'
import { saveCsv } from '../../utils/download'

const EVERY_DISTRICT = 'all'
const LEVEL_CHIPS = ['', ...LAKE_LEVELS]
const MAP_LAYERS = ['lakes']

// Limits in hectares (1 km² = 100 ha)
const SIZES = [
  { value: '', label: 'Any size', from: 0, to: Infinity },
  { value: 'small', label: 'Below 0.05 km²', from: 0, to: 5 },
  { value: 'medium', label: '0.05 to 0.10 km²', from: 5, to: 10 },
  { value: 'large', label: '0.10 km² and above', from: 10, to: Infinity },
]

// Above its past maximum that is the news; otherwise the last 30 days (Figma W04)
function changeText(lake) {
  if (lake.area_change_percent > 0) return `${signedPercent(lake.area_change_percent)} vs maximum`
  if (lake.growth_30_days_percent === null) return 'Not known yet'
  if (lake.growth_30_days_percent === 0) return 'No change'
  return `${signedPercent(lake.growth_30_days_percent)} in 30 days`
}

const rankText = (lake) => `${lake.hazard_rank} of ${lake.lakes_in_valley}`

const COLUMNS = [
  {
    key: 'code',
    label: 'Lake',
    strong: true,
    sortBy: (lake) => Number(lake.code.split('-')[1]), // L-1000 comes after L-999
    render: (lake) => (
      <>
        <Link to={`/lakes/${lake.code}`}>
          {lake.code} · {lake.name}
        </Link>
        {lake.needs_review && (
          <span className="table__label">
            <NeedsReviewBadge />
          </span>
        )}
        {lake.is_sample && (
          <span className="table__label">
            <Badge tone="blue">Sample data</Badge>
          </span>
        )}
      </>
    ),
  },
  { key: 'valley', label: 'District', sortBy: (lake) => lake.valley },
  { key: 'dam_type', label: 'Type' },
  {
    key: 'area',
    label: 'Area (km²)',
    sortBy: (lake) => lake.area_ha,
    render: (lake) => areaKm2(lake.area_ha),
  },
  { key: 'change', label: 'Change', render: changeText },
  {
    key: 'hazard_rank',
    label: 'Hazard rank',
    sortBy: (lake) => lake.hazard_rank,
    render: (lake) => (
      <>
        {rankText(lake)}
        <span className="table__sub">{lake.hazard_score} points</span>
      </>
    ),
  },
  {
    key: 'level',
    label: 'Level',
    sortBy: (lake) => LAKE_LEVELS.indexOf(lake.level),
    render: (lake) => <LevelBadge level={lake.level} />,
  },
  {
    key: 'last_pass',
    label: 'Last pass',
    sortBy: (lake) => lake.last_pass_at,
    render: (lake) => `${whenText(lake.last_pass_at)}${lake.is_under_cloud ? ' (cloud)' : ''}`,
  },
]

const EXPORT_COLUMNS = [
  ['Lake', (lake) => lake.code],
  ['Name', (lake) => lake.name],
  ['District', (lake) => lake.valley],
  ['Type', (lake) => lake.dam_type],
  ['Area (km²)', (lake) => areaKm2(lake.area_ha)],
  ['Change', changeText],
  ['Hazard rank', rankText],
  ['Hazard score', (lake) => lake.hazard_score],
  ['Level', (lake) => LEVEL_LABELS[lake.level]],
  ['Last pass', (lake) => lake.last_pass],
  ['Sensor', (lake) => lake.sensor_name],
  ['Model agreement (%)', (lake) => lake.agreement_percent ?? ''],
  ['Needs review', (lake) => (lake.needs_review ? 'Yes' : 'No')],
  ['Sample data', (lake) => (lake.is_sample ? 'Yes' : 'No')],
]

function LevelChips({ level, onChange }) {
  return (
    <div className="chips" role="group" aria-label="Level">
      {LEVEL_CHIPS.map((value) => (
        <button
          key={value || 'every'}
          type="button"
          className={`chip ${level === value ? 'chip--active' : ''}`}
          aria-pressed={level === value}
          onClick={() => onChange(value)}
        >
          {value ? LEVEL_LABELS[value] : 'All'}
        </button>
      ))}
    </div>
  )
}

LevelChips.propTypes = {
  level: PropTypes.string.isRequired,
  onChange: PropTypes.func.isRequired,
}

function LakeResults({ lakes, total }) {
  const points = useMemo(() => ({ lakes }), [lakes])
  if (lakes.length === 0) {
    return (
      <div className="card">
        <EmptyState title="No lake matches" text="Change the search or the filters." />
      </div>
    )
  }
  return (
    <>
      <section className="card section-gap-bottom" aria-label="Map of the lakes">
        <MapPanel points={points} layers={MAP_LAYERS} legend={<LevelLegend />} />
      </section>
      <DataTable columns={COLUMNS} rows={lakes} rowKey="code" caption="Lakes" />
      <p className="field__hint section-gap">
        Showing {lakes.length} of {total} lakes · Satellite image downloads:{' '}
        <Link to="/status">System status</Link>
      </p>
    </>
  )
}

LakeResults.propTypes = {
  lakes: PropTypes.arrayOf(PropTypes.object).isRequired,
  total: PropTypes.number.isRequired,
}

// LM-04 (FC-28), Figma W04: every lake on a map and in a list that can be sorted (table
// headings) and filtered by district, level and size. A district is a valley of the top bar;
// choosing one here changes it there too.
export default function LakesPage() {
  const { active, valley, chooseValley } = useValley()
  const [everyDistrict, setEveryDistrict] = useState(false)
  const data = useValleyData(getLakes, everyDistrict)
  const [level, setLevel] = useState('')
  const [size, setSize] = useState('')
  const [query, setQuery] = useState('')

  const shown = useMemo(() => {
    const text = query.trim().toLowerCase()
    const { from, to } = SIZES.find((item) => item.value === size)
    return (data.results ?? []).filter(
      (lake) =>
        (!level || lake.level === level) &&
        lake.area_ha >= from &&
        lake.area_ha < to &&
        `${lake.code} ${lake.name}`.toLowerCase().includes(text),
    )
  }, [data.results, level, size, query])

  const chooseDistrict = (value) => {
    setEveryDistrict(value === EVERY_DISTRICT)
    if (value !== EVERY_DISTRICT) chooseValley(Number(value))
  }

  return (
    <ValleyPage
      title="Lakes"
      subtitle={
        everyDistrict
          ? 'All monitored lakes in every district'
          : 'All monitored lakes in the selected valley'
      }
      data={data}
      isEmpty={() => false}
    >
      {(lakes) => (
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
            <LevelChips level={level} onChange={setLevel} />
            <div className="toolbar__end">
              <Button
                variant="secondary"
                disabled={shown.length === 0}
                onClick={() => saveCsv('cryonix-lakes.csv', EXPORT_COLUMNS, shown)}
              >
                Export
              </Button>
            </div>
          </div>
          <div className="filters filters--start">
            <SelectField
              label="District"
              value={everyDistrict ? EVERY_DISTRICT : valley.id}
              onChange={(event) => chooseDistrict(event.target.value)}
              options={[
                { value: EVERY_DISTRICT, label: 'All districts' },
                ...active.map((item) => ({ value: item.id, label: item.name })),
              ]}
            />
            <SelectField
              label="Size"
              value={size}
              onChange={(event) => setSize(event.target.value)}
              options={SIZES}
            />
          </div>
          <LakeResults lakes={shown} total={lakes.length} />
        </>
      )}
    </ValleyPage>
  )
}
