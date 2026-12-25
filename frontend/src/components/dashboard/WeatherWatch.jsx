import PropTypes from 'prop-types'

import { dayText, formatNumber, whenText } from '../../dashboard/format'
import Alert from '../Alert'

import Badge from './Badge'
import DataTable from './DataTable'

function againstNormal(day) {
  const degrees = Math.round((day.max_temp_c - day.normal_max_c) * 10) / 10
  if (degrees === 0) return 'normal'
  return `${Math.abs(degrees)}° ${degrees > 0 ? 'above' : 'below'} normal`
}

const COLUMNS = [
  { key: 'date', label: 'Day', strong: true, render: (day) => dayText(day.date) },
  {
    key: 'max_temp_c',
    label: 'Highest',
    render: (day) => (
      <>
        {day.max_temp_c} °C
        <span className="table__sub">{againstNormal(day)}</span>
      </>
    ),
  },
  {
    key: 'freezing_level_m',
    label: 'Freezing level',
    render: (day) => `${formatNumber(day.freezing_level_m)} m`,
  },
  { key: 'rain_mm', label: 'Rain', render: (day) => `${day.rain_mm} mm` },
]

function Forecast({ weather }) {
  return (
    <>
      <div className="weather__state">
        <Badge tone={weather.is_dangerous ? 'orange' : 'green'}>
          {weather.is_dangerous ? 'Dangerous weather' : 'No danger'}
        </Badge>
        {weather.is_sample && <Badge tone="blue">Test forecast</Badge>}
      </div>
      <p>{weather.text}</p>
      <details className="chart-data">
        <summary>Forecast for {weather.days.length} days</summary>
        <DataTable
          columns={COLUMNS}
          rows={weather.days}
          rowKey="date"
          caption="Weather forecast at the lake"
        />
      </details>
      <p className="muted">
        Last read: {whenText(weather.checked_at)}.{' '}
        {!weather.is_sample && (
          <>
            Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a> (CC BY 4.0).
          </>
        )}
      </p>
    </>
  )
}

// LM-08, Figma W05 "Weather watch": the forecast that decides between Advisory and Watch.
export default function WeatherWatch({ weather }) {
  return (
    <section className="card weather" aria-labelledby="weather-title">
      <h2 id="weather-title" className="card__title">
        Weather watch
      </h2>
      {!weather && (
        <p className="muted">
          No forecast read yet. It is read once a day while a lake is flagged.
        </p>
      )}
      {weather?.error && (
        <Alert kind="error">
          The last reading failed: {weather.error} The level stays until the next one.
        </Alert>
      )}
      {weather?.days.length > 0 && <Forecast weather={weather} />}
    </section>
  )
}

const weatherShape = PropTypes.shape({
  error: PropTypes.string.isRequired,
  checked_at: PropTypes.string.isRequired,
  text: PropTypes.string.isRequired,
  is_dangerous: PropTypes.bool.isRequired,
  is_sample: PropTypes.bool.isRequired,
  days: PropTypes.arrayOf(
    PropTypes.shape({
      date: PropTypes.string.isRequired,
      max_temp_c: PropTypes.number.isRequired,
      normal_max_c: PropTypes.number.isRequired,
      freezing_level_m: PropTypes.number.isRequired,
      rain_mm: PropTypes.number.isRequired,
    }),
  ).isRequired,
})

Forecast.propTypes = { weather: weatherShape.isRequired }
WeatherWatch.propTypes = { weather: weatherShape }
