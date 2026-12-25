import { LAKE_LEVELS, LEVEL_LABELS } from '../../dashboard/format'

// Colours of the lake markers, under a map (W03, W04)
export default function LevelLegend() {
  return (
    <ul className="map-legend" aria-label="Lake levels">
      {LAKE_LEVELS.map((level) => (
        <li key={level}>
          <span className={`map-legend__dot valley-marker--${level}`} />
          {LEVEL_LABELS[level]}
        </li>
      ))}
    </ul>
  )
}
