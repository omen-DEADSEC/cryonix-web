import * as maplibregl from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'

// MapLibre finds its worker next to its own file, which breaks once Vite bundles it; point
// it at the worker file that Vite serves (dev) or copies into the build (production).
maplibregl.setWorkerUrl(workerUrl)

// Real Sentinel-2 imagery (EOX "Sentinel-2 cloudless", one cloud-free picture of the Earth per
// year). Licence: free for non-commercial use with the attribution shown under each map.
export const sentinelTiles = (year) => [
  `https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-${year}_3857/default/g/{z}/{y}/{x}.jpg`,
]

/** A MapLibre style with only the Sentinel-2 layer of `year`. */
export const sentinelStyle = (year) => ({
  version: 8,
  sources: { s2: { type: 'raster', tiles: sentinelTiles(year), tileSize: 256, maxzoom: 14 } },
  layers: [{ id: 's2', type: 'raster', source: 's2' }],
})

export { maplibregl }

/**
 * A Sentinel-2 map in `container` with zoom buttons. `onImagery(ok)` is called with false when
 * tiles cannot be loaded (offline) and with true when they load again.
 */
export function createSentinelMap(container, { year, center, zoom, onImagery }) {
  const instance = new maplibregl.Map({
    container,
    style: sentinelStyle(year),
    center,
    zoom,
    attributionControl: false,
    cooperativeGestures: true,
    maxZoom: 14,
  })
  instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
  instance.on('error', (event) => {
    if (event?.sourceId === 's2' || event?.tile) onImagery(false)
  })
  instance.on('data', (event) => {
    if (event.sourceId === 's2' && event.tile) onImagery(true)
  })
  return instance
}
