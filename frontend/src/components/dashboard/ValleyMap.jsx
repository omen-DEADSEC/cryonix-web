import 'maplibre-gl/dist/maplibre-gl.css'

import PropTypes from 'prop-types'
import { useEffect, useRef, useState } from 'react'

import { areaKm2, dayText, LEVEL_LABELS } from '../../dashboard/format'
import { placeLabels } from '../../utils/mapLabels'
import { createSentinelMap, maplibregl } from '../../utils/mapImagery'

const IMAGERY_YEAR = '2024' // latest Sentinel-2 cloudless year
const LAYER_LABELS = { lakes: 'Lake', shelters: 'Shelter', nodes: 'Node' }

// Colour class of each marker: lake level, shelter status, node online or silent
function markerClass(layer, point) {
  if (layer === 'lakes') return `valley-marker--${point.level}`
  if (layer === 'shelters') return `valley-marker--shelter valley-marker--${point.status}`
  return point.online ? 'valley-marker--node' : 'valley-marker--silent'
}

// LM-04: the map shows ID, area and last update of a lake, and its level by colour and in the
// spoken name. Pages that send no area (the overview) show the ID only.
const lakeFacts = (point) =>
  point.area_ha === undefined
    ? null
    : `${areaKm2(point.area_ha)} km² · ${dayText(point.last_pass_at)}`

function lakeLabel(point) {
  const label = document.createElement('span')
  label.className = 'valley-marker__label'
  label.textContent = point.code
  const text = lakeFacts(point)
  if (text) {
    const facts = document.createElement('span')
    facts.className = 'valley-marker__facts'
    facts.textContent = text
    label.append(facts)
  }
  return label
}

function markerName(layer, point) {
  const name = point.code ? `${point.code} · ${point.name}` : point.name
  if (layer !== 'lakes') return name
  return [name, LEVEL_LABELS[point.level], lakeFacts(point)].filter(Boolean).join(', ')
}

function markerElement(layer, point, onOpen) {
  const element = document.createElement('button')
  element.type = 'button'
  element.className = `valley-marker ${markerClass(layer, point)}`
  const name = markerName(layer, point)
  element.setAttribute('aria-label', `${LAYER_LABELS[layer]} ${name}`)
  element.title = name
  if (layer === 'lakes') {
    element.append(lakeLabel(point))
  }
  element.addEventListener('click', () => onOpen(layer, point))
  return element
}

// DR-01 (Figma W03): lakes by level, shelters and LoRa nodes of one valley on Sentinel-2
// imagery. Markers open the item; `layers` says which groups are shown.
export default function ValleyMap({ points, layers, onOpen }) {
  const container = useRef(null)
  const map = useRef(null)
  const markers = useRef([])
  const [failed, setFailed] = useState(false)
  const openRef = useRef(onOpen)
  useEffect(() => {
    openRef.current = onOpen
  }, [onOpen])

  useEffect(() => {
    const instance = createSentinelMap(container.current, {
      year: IMAGERY_YEAR,
      center: [73.2, 36.2],
      zoom: 8,
      onImagery: (ok) => setFailed(!ok),
    })
    instance.on('zoomend', () => placeLabels(instance, markers.current))
    instance.on('resize', () => placeLabels(instance, markers.current))
    map.current = instance
    return () => {
      instance.remove()
      map.current = null
    }
  }, [])

  // Markers of the shown layers; the view fits all points of the valley
  useEffect(() => {
    const instance = map.current
    if (!instance) return
    markers.current.forEach((marker) => marker.remove())
    markers.current = []
    const bounds = new maplibregl.LngLatBounds()
    const everyPoint = Object.values(points).flat()
    everyPoint.forEach((point) => bounds.extend([point.lng, point.lat]))
    Object.entries(points).forEach(([layer, items]) => {
      items.forEach((point) => {
        if (!layers.includes(layer)) return
        const element = markerElement(layer, point, (...args) => openRef.current(...args))
        markers.current.push(
          new maplibregl.Marker({ element }).setLngLat([point.lng, point.lat]).addTo(instance),
        )
      })
    })
    if (!bounds.isEmpty()) instance.fitBounds(bounds, { padding: 60, maxZoom: 11, duration: 0 })
    placeLabels(instance, markers.current)
  }, [points, layers])

  return (
    <div className="valley-map">
      <div ref={container} className="valley-map__canvas" />
      {failed && (
        <p className="sat-map__offline">
          The satellite imagery could not be loaded. Check the internet connection.
        </p>
      )}
    </div>
  )
}

const pointShape = PropTypes.shape({
  lat: PropTypes.number.isRequired,
  lng: PropTypes.number.isRequired,
})

ValleyMap.propTypes = {
  points: PropTypes.shape({
    lakes: PropTypes.arrayOf(pointShape).isRequired,
    shelters: PropTypes.arrayOf(pointShape).isRequired,
    nodes: PropTypes.arrayOf(pointShape).isRequired,
  }).isRequired,
  layers: PropTypes.arrayOf(PropTypes.oneOf(['lakes', 'shelters', 'nodes'])).isRequired,
  onOpen: PropTypes.func.isRequired,
}
