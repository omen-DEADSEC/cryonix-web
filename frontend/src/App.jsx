import { useEffect, useState } from 'react'
import api from './api/client'

// Temporary start page: shows whether Django, PostGIS and the model service are connected.
// Only the Django API is called; Django checks the model service itself, because the model
// service is never exposed to browsers. Replace this page with the real layout in Sprint 1.

const colors = { ok: '#15803d', error: '#b91c1c', checking: '#6b7280' }

function StatusRow({ name, state, detail }) {
  return (
    <li style={{ margin: '12px 0' }}>
      <strong style={{ color: colors[state] }}>{state.toUpperCase()}</strong> {name}
      {detail && (
        <pre style={{ textAlign: 'left', fontSize: 12, background: '#f3f4f6', padding: 8 }}>
          {JSON.stringify(detail, null, 2)}
        </pre>
      )}
    </li>
  )
}

const stateOf = (part) => (part?.ok ? 'ok' : 'error')

function App() {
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
    <main style={{ maxWidth: 640, margin: '48px auto', fontFamily: 'system-ui, sans-serif' }}>
      <h1>Cryonix</h1>
      <p>System status</p>
      <ul style={{ listStyle: 'none', padding: 0 }}>
        {rows.map((row) => (
          <StatusRow key={row.name} {...row} />
        ))}
      </ul>
    </main>
  )
}

export default App
