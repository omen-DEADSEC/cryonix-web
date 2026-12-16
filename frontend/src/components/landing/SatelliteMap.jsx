import 'maplibre-gl/dist/maplibre-gl.css'

import * as maplibregl from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import { useEffect, useRef, useState } from 'react'
import PropTypes from 'prop-types'

import { useReducedMotion } from '../../hooks/useReducedMotion'
import { AREAS, IMAGERY_YEARS } from './content'

// Real Sentinel-2 imagery (EOX "Sentinel-2 cloudless", one cloud-free picture of the Earth per
// year). Licence: free for non-commercial use with the attribution shown under the map.
const tilesFor = (year) => [
  `https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-${year}_3857/default/g/{z}/{y}/{x}.jpg`,
]
// MapLibre finds its worker next to its own file, which breaks once Vite bundles it; point
// it at the worker file that Vite serves (dev) or copies into the build (production).
maplibregl.setWorkerUrl(workerUrl)

const OVERVIEW = { center: [72.95, 36.22], zoom: 7.6 }

export default function SatelliteMap({ selected, onSelect, year }) {
  const container = useRef(null)
  const map = useRef(null)
  const markers = useRef({})
  const [failed, setFailed] = useState(false)
  const reduced = useReducedMotion()
  // Markers are created once; they call the latest onSelect through this ref.
  const selectRef = useRef(onSelect)
  useEffect(() => {
    selectRef.current = onSelect
  }, [onSelect])

  // Create the map once.
  useEffect(() => {
    const instance = new maplibregl.Map({
      container: container.current,
      style: {
        version: 8,
        sources: {
          s2: { type: 'raster', tiles: tilesFor(IMAGERY_YEARS.at(-1)), tileSize: 256, maxzoom: 14 },
        },
        layers: [{ id: 's2', type: 'raster', source: 's2' }],
      },
      ...OVERVIEW,
      attributionControl: false,
      cooperativeGestures: true,
      maxZoom: 14,
    })
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    instance.on('error', (event) => {
      if (event?.sourceId === 's2' || event?.tile) setFailed(true)
    })
    instance.on('data', (event) => {
      if (event.sourceId === 's2' && event.tile) setFailed(false)
    })

    AREAS.forEach((area) => {
      const element = document.createElement('button')
      element.type = 'button'
      element.className = 'map-marker'
      element.setAttribute('aria-label', `${area.name}, ${area.valley}`)
      const dot = document.createElement('span')
      dot.className = 'map-marker__dot'
      const label = document.createElement('span')
      label.className = 'map-marker__label'
      label.textContent = area.name
      element.append(dot, label)
      element.addEventListener('click', () => selectRef.current(area.id))
      markers.current[area.id] = new maplibregl.Marker({ element })
        .setLngLat(area.lngLat)
        .addTo(instance)
    })

    map.current = instance
    return () => {
      instance.remove()
      map.current = null
      markers.current = {}
    }
  }, [])

  // Change the imagery year.
  useEffect(() => {
    const instance = map.current
    if (!instance) return
    const apply = () => instance.getSource('s2')?.setTiles(tilesFor(year))
    if (instance.isStyleLoaded()) apply()
    else instance.once('load', apply)
  }, [year])

  // Fly to the chosen corridor, or back to the overview.
  useEffect(() => {
    const instance = map.current
    if (!instance) return
    Object.entries(markers.current).forEach(([id, marker]) =>
      marker.getElement().classList.toggle('is-active', id === selected),
    )
    const area = AREAS.find((item) => item.id === selected)
    const target = area ? { center: area.lngLat, zoom: 11.2 } : OVERVIEW
    if (reduced) instance.jumpTo(target)
    else instance.flyTo({ ...target, speed: 0.9, curve: 1.4, essential: false })
  }, [selected, reduced])

  return (
    <div className="sat-map">
      <div ref={container} className="sat-map__canvas" />
      {failed && (
        <p className="sat-map__offline">
          The satellite imagery could not be loaded. Check the internet connection.
        </p>
      )}
    </div>
  )
}

SatelliteMap.propTypes = {
  selected: PropTypes.string,
  onSelect: PropTypes.func.isRequired,
  year: PropTypes.string.isRequired,
}
