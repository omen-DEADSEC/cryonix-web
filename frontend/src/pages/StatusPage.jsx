import { useEffect, useState } from 'react'
import PropTypes from 'prop-types'

import api from '../api/client'
import { useAuth } from '../auth/useAuth'
import SatelliteImageStatus from '../components/SatelliteImageStatus'
import { ACTIONS } from '../dashboard/navigation'

// Shows whether Django, PostGIS and the model service are connected (moved here from the old
// start page). Only the Django API is called; Django checks the model service itself.
const stateOf = (part) => (part?.ok ? 'ok' : 'error')
const colors = { ok: 'var(--color-success-text)', error: 'var(--color-danger-text)' }

function StatusRow({ name, state, detail }) {
  return (
    <li>
      <strong style={{ color: colors[state] }}>{state.toUpperCase()}</strong> {name}
      {detail && <pre>{JSON.stringify(detail, null, 2)}</pre>}
    </li>
  )
}

export default function StatusPage() {
  const { user } = useAuth()
  const [health, setHealth] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api
      .get('/health/')
      .then((response) => setHealth(response.data))
      .catch((failure) => {
        if (failure.response?.data?.service) setHealth(failure.response.data)
        else setError(failure.message)
      })
  }, [])

  const rows = health
    ? [
        { name: 'Django backend', state: 'ok' },
        { name: 'PostgreSQL + PostGIS', state: stateOf(health.database), detail: health.database },
        {
          name: 'FastAPI model service',
          state: stateOf(health.model_service),
          detail: health.model_service,
        },
      ]
    : [{ name: 'Django backend', state: error ? 'error' : 'checking', detail: error }]

  return (
    <main className="home__main">
      <h1 className="home__title">System status</h1>
      <ul className="status-list">
        {rows.map((row) => (
          <StatusRow key={row.name} {...row} />
        ))}
      </ul>
      <h2 className="card__title">Satellite images</h2>
      {user?.permissions?.includes(ACTIONS.viewNetwork) ? (
        <SatelliteImageStatus />
      ) : (
        <p className="muted">Sign in with a staff account to see the image downloads.</p>
      )}
    </main>
  )
}

StatusRow.propTypes = {
  name: PropTypes.string.isRequired,
  state: PropTypes.oneOf(['ok', 'error', 'checking']).isRequired,
  detail: PropTypes.oneOfType([PropTypes.string, PropTypes.object]),
}
