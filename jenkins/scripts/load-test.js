// k6 load test for staging: ramps up virtual users on the pages and API that the backend and
// frontend serve, so CPU rises and the Horizontal Pod Autoscaler adds copies.
// Run by load-test.sh:  k6 run -e BASE_URL=http://staging.<ip>.nip.io jenkins/scripts/load-test.js
import http from 'k6/http'
import { check, sleep } from 'k6'

const BASE = __ENV.BASE_URL
const PEAK = Number(__ENV.PEAK_USERS || 60)

export const options = {
  stages: [
    { duration: '1m', target: Math.round(PEAK / 3) },
    { duration: '3m', target: PEAK },
    { duration: '2m', target: PEAK },
    { duration: '1m', target: 0 },
  ],
  // The test fails if more than 1% of requests fail or the slowest 5% take over 1.5 s
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1500'],
    checks: ['rate>0.99'],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'max'],
}

export default function () {
  const api = http.get(`${BASE}/api/health/`, { tags: { name: 'api-health' } })
  check(api, {
    'api 200': (r) => r.status === 200,
    'database ok': (r) => r.json('database.ok') === true,
  })

  const page = http.get(`${BASE}/`, { tags: { name: 'frontend' } })
  check(page, { 'page 200': (r) => r.status === 200 })

  sleep(0.5)
}

export function handleSummary(data) {
  return {
    'reports/load-test-summary.json': JSON.stringify(data, null, 2),
    stdout: `\nRequests: ${data.metrics.http_reqs.values.count}, ` +
      `failed: ${(data.metrics.http_req_failed.values.rate * 100).toFixed(2)}%, ` +
      `p95: ${data.metrics.http_req_duration.values['p(95)'].toFixed(0)} ms\n`,
  }
}
