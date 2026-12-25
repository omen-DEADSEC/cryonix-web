import 'maplibre-gl/dist/maplibre-gl.css'

import PropTypes from 'prop-types'
import { useEffect, useRef, useState } from 'react'

import { LEVEL_LABELS } from '../../dashboard/format'
import { createSentinelMap, maplibregl } from '../../utils/mapImagery'

const IMAGERY_YEAR = '2024' // latest Sentinel-2 cloudless year
const LAYER_LABELS = { lakes: 'Lake', shelters: 'Shelter', nodes: 'Node' }

// Colour class of each marker: lake level, shelter status, node online or silent
function markerClass(layer, point) {
  if (layer === 'lakes') return `valley-marker--${point.level}`
  if (layer === 'shelters') return `valley-marker--shelter valley-marker--${point.status}`
  return point.online ? 'valley-marker--node' : 'valley-marker--silent'
}

function markerElement(layer, point, onOpen) {
  const element = document.createElement('button')
  element.type = 'button'
  element.className = `valley-marker ${markerClass(layer, point)}`
  const named = point.code ? `${point.code} · ${point.name}` : point.name
  const name = layer === 'lakes' ? `${named}, ${LEVEL_LABELS[point.level]}` : named
  element.setAttribute('aria-label', `${LAYER_LABELS[layer]} ${name}`)
  element.title = name
  if (layer === 'lakes') {
    const label = document.createElement('span')
    label.className = 'valley-marker__label'
    label.textContent = point.code
    element.append(label)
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
    Object.entries(points).forEach(([layer, items]) => {
      items.forEach((point) => {
        bounds.extend([point.lng, point.lat])
        if (!layers.includes(layer)) return
        const element = markerElement(layer, point, (...args) => openRef.current(...args))
        markers.current.push(
          new maplibregl.Marker({ element }).setLngLat([point.lng, point.lat]).addTo(instance),
        )
      })
    })
    if (!bounds.isEmpty()) instance.fitBounds(bounds, { padding: 60, maxZoom: 11, duration: 0 })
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
