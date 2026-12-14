import axios from 'axios'
import { useEffect, useState } from 'react'
import api from './api/client'

// Temporary start page: checks that React, Django, PostGIS and FastAPI are connected.
// Replace it with the real app layout in Sprint 1.

const checks = [
  { name: 'Django backend + PostGIS', load: () => api.get('/health/') },
  { name: 'FastAPI model service', load: () => axios.get('/model/health') },
]

function StatusRow({ name, result }) {
  const color = result.state === 'ok' ? '#15803d' : result.state === 'error' ? '#b91c1c' : '#6b7280'
  return (
    <li style={{ margin: '12px 0' }}>
      <strong style={{ color }}>{result.state.toUpperCase()}</strong> {name}
      {result.detail && (
        <pre style={{ textAlign: 'left', fontSize: 12, background: '#f3f4f6', padding: 8 }}>
          {JSON.stringify(result.detail, null, 2)}
        </pre>
      )}
    </li>
  )
}

function App() {
  const [results, setResults] = useState(checks.map(() => ({ state: 'checking' })))

  useEffect(() => {
    checks.forEach((check, index) => {
      check
        .load()
        .then((response) => ({ state: 'ok', detail: response.data }))
        .catch((error) => ({ state: 'error', detail: error.response?.data ?? error.message }))
        .then((result) =>
          setResults((previous) => previous.map((item, i) => (i === index ? result : item))),
        )
    })
  }, [])

  return (
    <main style={{ maxWidth: 640, margin: '48px auto', fontFamily: 'system-ui, sans-serif' }}>
      <h1>Cryonix</h1>
      <p>Local development status</p>
      <ul style={{ listStyle: 'none', padding: 0 }}>
        {checks.map((check, index) => (
          <StatusRow key={check.name} name={check.name} result={results[index]} />
        ))}
      </ul>
    </main>
  )
}

export default App
