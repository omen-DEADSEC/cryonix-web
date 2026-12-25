import PropTypes from 'prop-types'
import { useEffect, useRef, useState } from 'react'

import { areaKm2 } from '../../dashboard/format'

const HEIGHT = 260
const MARGIN = { top: 28, right: 16, bottom: 28, left: 52 }
const GRID_LINES = 4

const dayText = (date) => date.toLocaleDateString([], { day: 'numeric', month: 'short' })
const monthText = (date) => date.toLocaleDateString([], { month: 'short' })

/** Width of the element, again when the window or the sidebar changes. */
function useWidth() {
  const ref = useRef(null)
  const [width, setWidth] = useState(0)
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.round(entry.contentRect.width)))
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [])
  return [ref, width]
}

/** A round step (1, 2, 2.5 or 5 times a power of ten) that covers `maximum` in GRID_LINES. */
function gridStep(maximum) {
  const rough = maximum / GRID_LINES
  const power = 10 ** Math.floor(Math.log10(rough))
  return [1, 2, 2.5, 5, 10].map((factor) => factor * power).find((step) => step >= rough)
}

/** The first day of every month after `first`, up to `last`. */
function monthStarts(first, last) {
  const years = last.getFullYear() - first.getFullYear()
  const count = years * 12 + last.getMonth() - first.getMonth()
  return Array.from(
    { length: count },
    (_, index) => new Date(first.getFullYear(), first.getMonth() + 1 + index, 1),
  )
}

function scalesFor(points, pastMaximum, width) {
  const first = points[0].date
  const last = points.at(-1).date
  const span = Math.max(last - first, 1)
  const step = gridStep(Math.max(pastMaximum, ...points.map((point) => point.area_ha)) * 1.05)
  const top = step * GRID_LINES
  const plotWidth = width - MARGIN.left - MARGIN.right
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom
  return {
    first,
    last,
    lines: Array.from({ length: GRID_LINES + 1 }, (_, index) => index * step),
    x: (date) => MARGIN.left + ((date - first) / span) * plotWidth,
    y: (area) => MARGIN.top + (1 - area / top) * plotHeight,
  }
}

function Tooltip({ point, x, y, width }) {
  const side = x > width / 2 ? 'chart__tooltip--left' : ''
  return (
    <div className={`chart__tooltip ${side}`} style={{ left: x, top: y }}>
      <strong>{areaKm2(point.area_ha)} km²</strong>
      <span>{dayText(point.date)}</span>
      <span>{point.sensor_name}</span>
    </div>
  )
}

const pointShape = PropTypes.shape({
  date: PropTypes.instanceOf(Date),
  acquired_at: PropTypes.string.isRequired,
  area_ha: PropTypes.number.isRequired,
  sensor_name: PropTypes.string.isRequired,
})

Tooltip.propTypes = {
  point: pointShape.isRequired,
  x: PropTypes.number.isRequired,
  y: PropTypes.number.isRequired,
  width: PropTypes.number.isRequired,
}

function Plot({ points, pastMaximum, width }) {
  const [hovered, setHovered] = useState(null)
  const { first, last, lines, x, y } = scalesFor(points, pastMaximum, width)
  const line = points.map((point) => `${x(point.date)},${y(point.area_ha)}`).join(' L')
  const months = monthStarts(first, last)
  const everyMonth = width > 520 ? 1 : 3
  const newest = points.at(-1)
  const shown = hovered ?? newest

  const onPointerMove = (event) => {
    const position = event.clientX - event.currentTarget.getBoundingClientRect().left
    const distance = (point) => Math.abs(x(point.date) - position)
    setHovered(points.reduce((best, point) => (distance(point) < distance(best) ? point : best)))
  }

  return (
    <>
      <svg
        width={width}
        height={HEIGHT}
        role="img"
        aria-label={`Lake area from ${dayText(first)} to ${dayText(last)}: now ${areaKm2(newest.area_ha)} km², past maximum ${areaKm2(pastMaximum)} km²`}
        onPointerMove={onPointerMove}
        onPointerLeave={() => setHovered(null)}
      >
        {lines.map((area) => (
          <g key={area}>
            <line className="chart__grid" x1={MARGIN.left} x2={width} y1={y(area)} y2={y(area)} />
            <text className="chart__label" x={MARGIN.left - 8} y={y(area) + 4} textAnchor="end">
              {areaKm2(area)}
            </text>
          </g>
        ))}
        {months
          .filter((month) => month.getMonth() % everyMonth === 0)
          .map((month) => (
            <text
              key={month.toISOString()}
              className="chart__label"
              x={x(month)}
              y={HEIGHT - 8}
              textAnchor="middle"
            >
              {monthText(month)}
            </text>
          ))}
        <path className="chart__area" d={`M${line} L${x(last)},${y(0)} L${x(first)},${y(0)} Z`} />
        <path className="chart__line" d={`M${line}`} />
        <line
          className="chart__maximum"
          x1={MARGIN.left}
          x2={width}
          y1={y(pastMaximum)}
          y2={y(pastMaximum)}
        />
        <text className="chart__label" x={MARGIN.left + 6} y={y(pastMaximum) - 8}>
          Past maximum {areaKm2(pastMaximum)}
        </text>
        {hovered && (
          <line
            className="chart__cross"
            x1={x(hovered.date)}
            x2={x(hovered.date)}
            y1={MARGIN.top}
            y2={y(0)}
          />
        )}
        <circle className="chart__dot" cx={x(shown.date)} cy={y(shown.area_ha)} r={5} />
      </svg>
      {hovered && (
        <Tooltip point={hovered} x={x(hovered.date)} y={y(hovered.area_ha)} width={width} />
      )}
    </>
  )
}

Plot.propTypes = {
  points: PropTypes.arrayOf(pointShape).isRequired,
  pastMaximum: PropTypes.number.isRequired,
  width: PropTypes.number.isRequired,
}

// LM-05 (Figma W05): lake area against time with the past maximum as a dashed line. Move over
// the chart to read a value; "Show the numbers" opens the same data as a table.
export default function AreaChart({ history, pastMaximum }) {
  const [ref, width] = useWidth()
  const points = history.map((point) => ({ ...point, date: new Date(point.acquired_at) }))

  return (
    <>
      <div ref={ref} className="chart">
        {width > 0 && <Plot points={points} pastMaximum={pastMaximum} width={width} />}
      </div>
      <ul className="map-legend">
        <li>
          <span className="chart__key" /> Area (km²)
        </li>
        <li>
          <span className="chart__key chart__key--maximum" /> Past maximum
        </li>
      </ul>
      <details className="chart-data">
        <summary>Show the numbers</summary>
        <div className="table-card">
          <table className="table">
            <caption className="visually-hidden">Lake area history</caption>
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">Area (km²)</th>
                <th scope="col">Sensor</th>
              </tr>
            </thead>
            <tbody>
              {points.toReversed().map((point) => (
                <tr key={point.acquired_at}>
                  <td>{point.date.toLocaleDateString([], { dateStyle: 'medium' })}</td>
                  <td>{areaKm2(point.area_ha)}</td>
                  <td>{point.sensor_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  )
}

AreaChart.propTypes = {
  history: PropTypes.arrayOf(pointShape).isRequired,
  pastMaximum: PropTypes.number.isRequired,
}
