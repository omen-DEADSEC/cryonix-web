import PropTypes from 'prop-types'
import { lazy, Suspense, useState } from 'react'

import { areaKm2, signedPercent, whenText } from '../../dashboard/format'
import SelectField from '../SelectField'

import NeedsReviewBadge from './NeedsReviewBadge'

// The map library is large, so it loads only on pages that show a map.
const OutlineMap = lazy(() => import('./OutlineMap'))

const VIEWS = [
  { value: 'map', label: 'Map' },
  { value: 'satellite', label: 'Satellite' },
]

const CREDIT = {
  satellite:
    'Background: Sentinel-2 cloudless by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2024).',
  map: 'Background: Terrain Light. Data © OpenStreetMap contributors and others, Rendering © EOX.',
}
const SAMPLE_NOTE = 'The outline is sample data, not an observation.'

const imageShape = PropTypes.shape({
  scene_id: PropTypes.string.isRequired,
  acquired_at: PropTypes.string.isRequired,
  sensor_name: PropTypes.string.isRequired,
  cloud_percent: PropTypes.number,
  area_ha: PropTypes.number.isRequired,
  outline: PropTypes.object.isRequired,
  agreement_percent: PropTypes.number,
  uncertain: PropTypes.object,
})

const imageText = (image) => `${image.sensor_name}, ${whenText(image.acquired_at)}`

/** The outline of one image on a map. The uncertain parts are left out when two are compared. */
export function LakeOutline({ image, other, view }) {
  const isDry = image.outline.coordinates.length === 0
  if (isDry && !other?.outline.coordinates.length) {
    return <p className="outline-map outline-map--dry">No water was seen in this image.</p>
  }
  return (
    <Suspense
      fallback={<div className="valley-map outline-map valley-map--loading">Loading map…</div>}
    >
      <OutlineMap
        outline={image.outline}
        other={other?.outline}
        uncertain={other ? undefined : (image.uncertain ?? undefined)}
        view={view}
        label={`Lake outline, ${imageText(image)}`}
      />
    </Suspense>
  )
}

LakeOutline.propTypes = {
  image: imageShape.isRequired,
  other: imageShape,
  view: PropTypes.oneOf(['satellite', 'map']).isRequired,
}

/** LM-09: how far the models agree, and what the orange parts on the map mean. */
export function OutlineKey({ image, needsReview }) {
  if (image.agreement_percent == null) return null
  return (
    <div className="outline-key">
      <span>Model agreement {image.agreement_percent}%</span>
      {needsReview && <NeedsReviewBadge />}
      {image.uncertain && (
        <span className="outline-key__uncertain">
          Uncertain part: only some models call it water
        </span>
      )}
    </div>
  )
}

OutlineKey.propTypes = { image: imageShape.isRequired, needsReview: PropTypes.bool.isRequired }

export function Credit({ view, isSample }) {
  return (
    <p className="map-credit">
      {isSample && `${SAMPLE_NOTE} `}
      {CREDIT[view]}
    </p>
  )
}

Credit.propTypes = { view: PropTypes.string.isRequired, isSample: PropTypes.bool.isRequired }

/** Figma W05, "Latest image and outline", with the Map / Satellite switch. */
export function LatestImage({ image, needsReview, isSample }) {
  const [view, setView] = useState('satellite')
  return (
    <section className="card" aria-labelledby="latest-title">
      <div className="card__header">
        <h2 id="latest-title" className="card__title">
          Latest image and outline
        </h2>
        <div className="chips" role="group" aria-label="Background">
          {VIEWS.map(({ value, label }) => (
            <button
              key={value}
              type="button"
              className={`chip ${view === value ? 'chip--active' : ''}`}
              aria-pressed={view === value}
              onClick={() => setView(value)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      <LakeOutline image={image} view={view} />
      <p className="muted">
        {imageText(image)}
        {image.cloud_percent !== null && ` · ${image.cloud_percent}% cloud in the image`}
      </p>
      <OutlineKey image={image} needsReview={needsReview} />
      <Credit view={view} isSample={isSample} />
    </section>
  )
}

LatestImage.propTypes = {
  image: imageShape.isRequired,
  needsReview: PropTypes.bool.isRequired,
  isSample: PropTypes.bool.isRequired,
}

function Side({ title, images, image, other, onChoose }) {
  return (
    <div className="compare__side">
      <SelectField
        label={title}
        value={image.scene_id}
        onChange={(event) => onChoose(event.target.value)}
        options={images.map((item) => ({ value: item.scene_id, label: imageText(item) }))}
      />
      <LakeOutline image={image} other={other} view="satellite" />
      <p>
        <strong>{areaKm2(image.area_ha)} km²</strong>
      </p>
    </div>
  )
}

Side.propTypes = {
  title: PropTypes.string.isRequired,
  images: PropTypes.arrayOf(imageShape).isRequired,
  image: imageShape.isRequired,
  other: imageShape.isRequired,
  onChoose: PropTypes.func.isRequired,
}

function changeText(before, after) {
  if (before === after) return 'Same area in both images.'
  if (before === 0) return 'The left image shows no water.'
  return `Left to right: ${signedPercent(Math.round((after / before - 1) * 1000) / 10)} area.`
}

/** LM-05: two images with their outlines side by side; each can be another date. */
export function CompareImages({ images, isSample }) {
  const [earlierId, setEarlierId] = useState(images[1]?.scene_id)
  const [laterId, setLaterId] = useState(images[0].scene_id)
  const find = (id) => images.find((image) => image.scene_id === id)

  if (images.length < 2) return null
  const earlier = find(earlierId)
  const later = find(laterId)

  return (
    <section className="card" aria-labelledby="compare-title">
      <h2 id="compare-title" className="card__title">
        Compare images
      </h2>
      <div className="compare">
        <Side
          title="Left image"
          images={images}
          image={earlier}
          other={later}
          onChoose={setEarlierId}
        />
        <Side
          title="Right image"
          images={images}
          image={later}
          other={earlier}
          onChoose={setLaterId}
        />
      </div>
      <p aria-live="polite">
        {changeText(earlier.area_ha, later.area_ha)}{' '}
        <span className="muted">The dashed white line is the outline of the other image.</span>
      </p>
      <Credit view="satellite" isSample={isSample} />
    </section>
  )
}

CompareImages.propTypes = {
  images: PropTypes.arrayOf(imageShape).isRequired,
  isSample: PropTypes.bool.isRequired,
}
