import PropTypes from 'prop-types'
import { Link, useParams } from 'react-router-dom'

import { getLake } from '../../api/dashboard'
import Alert from '../../components/Alert'
import AreaChart from '../../components/dashboard/AreaChart'
import Badge from '../../components/dashboard/Badge'
import HazardFactors from '../../components/dashboard/HazardFactors'
import { CompareImages, LatestImage } from '../../components/dashboard/LakeImages'
import LevelBadge from '../../components/dashboard/LevelBadge'
import PageHeader from '../../components/dashboard/PageHeader'
import { PastReviews, WaitsForReview } from '../../components/dashboard/LakeReviews'
import WeatherWatch from '../../components/dashboard/WeatherWatch'
import { areaKm2, dayText, formatNumber, signedPercent, whenText } from '../../dashboard/format'
import { useItem, useValleyOf } from '../../dashboard/hooks'

// The value of a new lake (backend/apps/lakes/models.py)
const DAM_NOT_KNOWN = 'Not known yet'
const NOTE_TONES = { normal: 'green', stable: 'green', moving: 'yellow', changed: 'orange' }

// "Moraine-dammed lake · 4,210 m · above Badswat village"
function subtitleOf(lake) {
  return [
    lake.dam_type === DAM_NOT_KNOWN ? 'Dam type not known yet' : `${lake.dam_type} lake`,
    lake.elevation_m && `${formatNumber(lake.elevation_m)} m`,
    lake.first_village && `above ${lake.first_village} village`,
    `${lake.valley} valley`,
  ]
    .filter(Boolean)
    .join(' · ')
}

function LakeStatus({ lake }) {
  const growth = lake.growth_30_days_percent
  const rows = [
    ['Area', `${areaKm2(lake.area_ha)} km²`],
    ['Past maximum', `${areaKm2(lake.past_max_ha)} km²`],
    ['Growth, 30 days', growth === null ? 'Not known yet' : signedPercent(growth)],
    ['Hazard rank', `${lake.hazard_rank} of ${lake.lakes_in_valley}`],
    [
      'First village',
      lake.first_village
        ? `${lake.first_village} · ${lake.village_distance_km} km`
        : 'Not known yet',
    ],
    ['Last pass', whenText(lake.last_pass_at)],
    ['Sensor used', lake.sensor_name],
  ]
  return (
    <section className="card" aria-labelledby="status-title">
      <h2 id="status-title" className="card__title">
        Status
      </h2>
      <div>
        <LevelBadge level={lake.level} />
      </div>
      <dl className="fact-rows">
        {rows.map(([name, value]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      {lake.is_under_cloud && (
        <p className="muted">
          Cloud hid this lake in the newest Sentinel-2 image and no radar image was ready, so the
          last result is shown.
        </p>
      )}
    </section>
  )
}

function LakeNotes({ notes }) {
  return (
    <section className="card" aria-labelledby="notes-title">
      <h2 id="notes-title" className="card__title">
        Chain indicators
      </h2>
      {notes.length === 0 && <p className="muted">No notes for this lake yet.</p>}
      <ul className="row-list">
        {notes.map((note) => (
          <li key={note.subject} className="row-list__item">
            <div>
              <p className="row-list__title">{note.subject_name}</p>
              <p className="muted">{note.text}</p>
            </div>
            <Badge tone={NOTE_TONES[note.state]}>{note.state_name}</Badge>
          </li>
        ))}
      </ul>
    </section>
  )
}

const lakeShape = PropTypes.shape({
  level: PropTypes.string.isRequired,
  area_ha: PropTypes.number.isRequired,
  past_max_ha: PropTypes.number.isRequired,
  growth_30_days_percent: PropTypes.number,
  hazard_rank: PropTypes.number.isRequired,
  lakes_in_valley: PropTypes.number.isRequired,
  first_village: PropTypes.string.isRequired,
  village_distance_km: PropTypes.number,
  last_pass_at: PropTypes.string.isRequired,
  sensor_name: PropTypes.string.isRequired,
  is_under_cloud: PropTypes.bool.isRequired,
})

LakeStatus.propTypes = { lake: lakeShape.isRequired }

LakeNotes.propTypes = {
  notes: PropTypes.arrayOf(
    PropTypes.shape({
      subject: PropTypes.string.isRequired,
      subject_name: PropTypes.string.isRequired,
      state: PropTypes.oneOf(Object.keys(NOTE_TONES)).isRequired,
      state_name: PropTypes.string.isRequired,
      text: PropTypes.string.isRequired,
    }),
  ).isRequired,
}

function LakeDetails({ code }) {
  const { item: lake, error } = useItem(getLake, code, 'Lake')
  useValleyOf(lake)
  if (!lake) {
    return (
      <>
        <PageHeader title={`Lake ${code}`} />
        {error ? <Alert kind="error">{error}</Alert> : <p className="muted">Loading…</p>}
      </>
    )
  }
  return (
    <>
      <PageHeader title={`${lake.code} · ${lake.name}`} subtitle={subtitleOf(lake)} />
      <div className="lake-page">
        {lake.open_flag && <WaitsForReview flag={lake.open_flag} />}
        {lake.is_sample && (
          <p className="sample-note">
            <Badge tone="blue">Sample data</Badge> An invented lake for testing; the values are not
            observations.
          </p>
        )}
        {!lake.is_sample && lake.history.length === 1 && (
          <p className="sample-note">
            <Badge tone="green">Model result</Badge> Mapped by the Cryonix model from satellite
            images of {dayText(lake.last_pass_at)}. It is the only image so far, so growth is not
            known and the lake may look different today.
          </p>
        )}
        <div className="overview-grid">
          <div className="overview-side">
            <LatestImage
              image={lake.images[0]}
              needsReview={lake.needs_review}
              isSample={lake.is_sample}
            />
            <section className="card" aria-labelledby="history-title">
              <h2 id="history-title" className="card__title">
                Lake area history
              </h2>
              <AreaChart history={lake.history} pastMaximum={lake.past_max_ha} />
            </section>
            <CompareImages images={lake.images} isSample={lake.is_sample} />
          </div>
          <div className="overview-side">
            <LakeStatus lake={lake} />
            <WeatherWatch weather={lake.weather} />
            <LakeNotes notes={lake.notes} />
            <HazardFactors lake={lake} />
            <PastReviews reviews={lake.reviews} />
          </div>
        </div>
        <Link to="/lakes" className="back-link">
          Back to all lakes
        </Link>
      </div>
    </>
  )
}

LakeDetails.propTypes = { code: PropTypes.string.isRequired }

// LM-05 (FC-29), Figma W05: area history, latest images with outlines and notes of one lake.
// The key starts a fresh page for each lake, so nothing of the previous one is shown.
export default function LakePage() {
  const { code } = useParams()
  return <LakeDetails key={code} code={code} />
}
