import PropTypes from 'prop-types'
import { lazy, Suspense } from 'react'
import { useNavigate } from 'react-router-dom'

// The map library is large, so it loads only on pages that show a map.
const ValleyMap = lazy(() => import('./ValleyMap'))

const ITEM_PATHS = {
  lakes: (point) => `/lakes/${point.code}`,
  shelters: () => '/shelters',
  nodes: (point) => `/network/${point.code}`,
}

const NO_POINTS = { lakes: [], shelters: [], nodes: [] }

// Valley map with the imagery credit (Overview W03, Exposure W09, Network W17).
// Clicking a marker opens its lake, node or the shelters page.
export default function MapPanel({ points, layers, legend }) {
  const navigate = useNavigate()
  return (
    <>
      <Suspense fallback={<div className="valley-map valley-map--loading">Loading map…</div>}>
        <ValleyMap
          points={{ ...NO_POINTS, ...points }}
          layers={layers}
          onOpen={(layer, point) => navigate(ITEM_PATHS[layer](point))}
        />
      </Suspense>
      {legend}
      <p className="map-credit">
        Imagery: Sentinel-2 cloudless by EOX IT Services GmbH (contains modified Copernicus Sentinel
        data 2024). Shelters, nodes and sample lakes are sample points.
      </p>
    </>
  )
}

const pointList = PropTypes.arrayOf(
  PropTypes.shape({ lat: PropTypes.number.isRequired, lng: PropTypes.number.isRequired }),
)

MapPanel.propTypes = {
  points: PropTypes.shape({ lakes: pointList, shelters: pointList, nodes: pointList }).isRequired,
  layers: PropTypes.arrayOf(PropTypes.oneOf(['lakes', 'shelters', 'nodes'])).isRequired,
  legend: PropTypes.node,
}
