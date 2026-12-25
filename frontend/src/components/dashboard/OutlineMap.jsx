import 'maplibre-gl/dist/maplibre-gl.css'

import PropTypes from 'prop-types'
import { useEffect, useRef, useState } from 'react'

import { createSentinelMap, maplibregl, satelliteAndMapStyle } from '../../utils/mapImagery'

const IMAGERY_YEAR = '2024'
const OUTLINE_COLOUR = '#38e0ff'
const EARLIER_COLOUR = '#ffffff'
const UNCERTAIN_COLOUR = '#ff9f1c'

function boundsOf(outlines) {
  const bounds = new maplibregl.LngLatBounds()
  const rings = outlines.flatMap((outline) => outline.coordinates.flat())
  rings.flat().forEach((position) => bounds.extend(position))
  return bounds
}

const feature = (geometry) => ({ type: 'Feature', properties: {}, geometry })

function addOutlineLayers(map, { outline, other, uncertain }) {
  map.addSource('outline', { type: 'geojson', data: feature(outline) })
  map.addLayer({
    id: 'outline-fill',
    type: 'fill',
    source: 'outline',
    paint: { 'fill-color': OUTLINE_COLOUR, 'fill-opacity': 0.25 },
  })
  if (uncertain) {
    map.addSource('uncertain', { type: 'geojson', data: feature(uncertain) })
    map.addLayer({
      id: 'uncertain-fill',
      type: 'fill',
      source: 'uncertain',
      paint: { 'fill-color': UNCERTAIN_COLOUR, 'fill-opacity': 0.55 },
    })
  }
  map.addLayer({
    id: 'outline-line',
    type: 'line',
    source: 'outline',
    paint: { 'line-color': OUTLINE_COLOUR, 'line-width': 2 },
  })
  if (!other) return
  map.addSource('other', { type: 'geojson', data: feature(other) })
  map.addLayer({
    id: 'other-line',
    type: 'line',
    source: 'other',
    paint: { 'line-color': EARLIER_COLOUR, 'line-width': 2, 'line-dasharray': [2, 2] },
  })
}

// LM-05 (Figma W05): the outline of one lake on satellite imagery or on the drawn map.
// `other` is a second outline, dashed, to compare with. `uncertain` are the parts that only
// some models call water, in orange (LM-09). A new outline makes a new map (`key`
// in the callers), so nothing of the previous one is left.
export default function OutlineMap({ outline, other, uncertain, view, label }) {
  const container = useRef(null)
  const map = useRef(null)
  const [failed, setFailed] = useState(false)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    const bounds = boundsOf([outline, other, uncertain].filter(Boolean))
    const instance = createSentinelMap(container.current, {
      center: bounds.getCenter(),
      zoom: 13,
      maxZoom: 16,
      style: satelliteAndMapStyle(IMAGERY_YEAR),
      onImagery: (ok) => setFailed(!ok),
    })
    instance.fitBounds(bounds, { padding: 45, duration: 0 })
    instance.on('load', () => {
      addOutlineLayers(instance, { outline, other, uncertain })
      setReady(true)
    })
    map.current = instance
    return () => {
      instance.remove()
      map.current = null
    }
  }, [outline, other, uncertain])

  useEffect(() => {
    if (!ready || !map.current) return
    const show = (visible) => (visible ? 'visible' : 'none')
    map.current.setLayoutProperty('s2', 'visibility', show(view === 'satellite'))
    map.current.setLayoutProperty('terrain', 'visibility', show(view === 'map'))
  }, [ready, view])

  return (
    <section className="valley-map outline-map" aria-label={label}>
      <div ref={container} className="valley-map__canvas" />
      {failed && (
        <p className="sat-map__offline">
          The satellite imagery could not be loaded. Check the internet connection.
        </p>
      )}
    </section>
  )
}

const outlineShape = PropTypes.shape({
  type: PropTypes.oneOf(['MultiPolygon']).isRequired,
  coordinates: PropTypes.array.isRequired,
})

OutlineMap.propTypes = {
  outline: outlineShape.isRequired,
  other: outlineShape,
  uncertain: outlineShape,
  view: PropTypes.oneOf(['satellite', 'map']).isRequired,
  label: PropTypes.string.isRequired,
}
