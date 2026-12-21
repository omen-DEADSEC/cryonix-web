import { lazy, Suspense, useState } from 'react'
import PropTypes from 'prop-types'

import { AREAS, IMAGERY_YEARS } from './content'
import Reveal from './Reveal'
import SectionHeading from './SectionHeading'

// The map library is large, so it loads only when this section is reached.
const SatelliteMap = lazy(() => import('./SatelliteMap'))

const VALLEY = PropTypes.shape({
  name: PropTypes.string.isRequired,
  district: PropTypes.string,
  villages: PropTypes.arrayOf(PropTypes.string).isRequired,
})

const ATTRIBUTION_YEARS = { 2018: '2017 & 2018' }

export default function PilotValleys({ valleys, loading }) {
  const [selected, setSelected] = useState(null)
  const [year, setYear] = useState(IMAGERY_YEARS.at(-1))
  const area = AREAS.find((item) => item.id === selected)

  return (
    <section id="valleys" className="section section--dark" aria-labelledby="valleys-title">
      <div className="container">
        <SectionHeading
          id="valleys-title"
          eyebrow="Pilot valleys"
          title="Where Cryonix works first"
        >
          Four corridors in Gilgit-Baltistan and Chitral where glacial floods have already hit
          villages. Pick a corridor to fly there on real Sentinel-2 satellite imagery, and move the
          year slider to compare how the valley looked.
        </SectionHeading>

        <Reveal className="valleys">
          <div className="valleys__panel">
            <ul className="valleys__list">
              {AREAS.map((item) => (
                <li key={item.id}>
                  <button
                    type="button"
                    className={`valley-card ${item.id === selected ? 'is-active' : ''}`}
                    aria-pressed={item.id === selected}
                    onClick={() => setSelected(item.id === selected ? null : item.id)}
                  >
                    <span className="valley-card__valley">{item.valley}</span>
                    <span className="valley-card__name">{item.name}</span>
                    <span className="valley-card__villages">{item.villages.join(' · ')}</span>
                  </button>
                </li>
              ))}
            </ul>

            <div className="valleys__detail" aria-live="polite">
              {area ? (
                <>
                  <p className="valleys__detail-title">{area.name}</p>
                  <p>{area.note}</p>
                  <button type="button" className="link-button" onClick={() => setSelected(null)}>
                    Back to all valleys
                  </button>
                </>
              ) : (
                <ValleySummary valleys={valleys} loading={loading} />
              )}
            </div>

            <label className="year-slider">
              <span>
                Imagery year <strong>{year}</strong>
              </span>
              <input
                type="range"
                min={0}
                max={IMAGERY_YEARS.length - 1}
                value={IMAGERY_YEARS.indexOf(year)}
                onChange={(event) => setYear(IMAGERY_YEARS[Number(event.target.value)])}
                aria-valuetext={year}
              />
              <span className="year-slider__ends">
                <span>{IMAGERY_YEARS[0]}</span>
                <span>{IMAGERY_YEARS.at(-1)}</span>
              </span>
            </label>
          </div>

          <div className="valleys__map">
            <Suspense
              fallback={<div className="sat-map sat-map--loading">Loading satellite map…</div>}
            >
              <SatelliteMap selected={selected} onSelect={setSelected} year={year} />
            </Suspense>
            <p className="sat-map__credit">
              <a href="https://s2maps.eu" target="_blank" rel="noreferrer">
                Sentinel-2 cloudless
              </a>{' '}
              by EOX IT Services GmbH (contains modified Copernicus Sentinel data{' '}
              {ATTRIBUTION_YEARS[year] ?? year}). Markers show the main town or site of each
              corridor.
            </p>
          </div>
        </Reveal>
      </div>
    </section>
  )
}

function ValleySummary({ valleys, loading }) {
  if (loading) return <p>Loading the pilot villages…</p>
  if (!valleys?.length) return <p>Pick a corridor to see it on the map.</p>
  return (
    <ul className="valleys__summary">
      {valleys.map((valley) => (
        <li key={valley.name}>
          <strong>{valley.name}</strong> <span className="muted">({valley.district})</span>
          <br />
          {valley.villages.join(', ')}
        </li>
      ))}
    </ul>
  )
}

PilotValleys.propTypes = {
  valleys: PropTypes.arrayOf(VALLEY),
  loading: PropTypes.bool,
}

ValleySummary.propTypes = {
  valleys: PropTypes.arrayOf(VALLEY),
  loading: PropTypes.bool,
}
