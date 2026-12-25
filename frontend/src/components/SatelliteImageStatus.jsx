import PropTypes from 'prop-types'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { readApiError } from '../api/client'
import { getImageStatus } from '../api/dashboard'
import { whenText } from '../dashboard/format'

import Alert from './Alert'
import Badge from './dashboard/Badge'
import DataTable from './dashboard/DataTable'

const STATUS_TONES = { waiting: 'grey', downloaded: 'green', retry: 'orange', failed: 'red' }

const COLUMNS = [
  { key: 'valley', label: 'Valley', strong: true },
  { key: 'acquired_at', label: 'Taken', render: (image) => whenText(image.acquired_at) },
  { key: 'sensor_name', label: 'Sensor' },
  {
    key: 'cloud_percent',
    label: 'Cloud cover',
    render: (image) => (image.cloud_percent === null ? 'Not affected' : `${image.cloud_percent}%`),
  },
  {
    key: 'status',
    label: 'Download',
    render: (image) => <Badge tone={STATUS_TONES[image.status]}>{image.status_name}</Badge>,
  },
]

const FAILED_COLUMNS = [
  ...COLUMNS,
  { key: 'attempts', label: 'Tries' },
  { key: 'last_error', label: 'Reason' },
]

function LastRun({ run, isOverdue, everyHours }) {
  if (!run) return <Alert kind="info">The check for new images has not run yet.</Alert>
  return (
    <>
      {isOverdue && (
        <Alert kind="error">
          The check has not run since {whenText(run.started_at)}. It should run every {everyHours}{' '}
          hours.
        </Alert>
      )}
      <p>
        Last check: {whenText(run.started_at)} · {run.status_name} · {run.new_images} new
      </p>
      {run.problems.map((problem) => (
        <Alert key={problem} kind="error">
          {problem}
        </Alert>
      ))}
    </>
  )
}

LastRun.propTypes = {
  run: PropTypes.shape({
    started_at: PropTypes.string.isRequired,
    status_name: PropTypes.string.isRequired,
    new_images: PropTypes.number.isRequired,
    problems: PropTypes.arrayOf(PropTypes.string).isRequired,
  }),
  isOverdue: PropTypes.bool.isRequired,
  everyHours: PropTypes.number.isRequired,
}

// LM-01 (FC-25): the daily image job on the system status page. Failed downloads come first;
// they are tried again by the next run.
export default function SatelliteImageStatus() {
  const [status, setStatus] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    getImageStatus()
      .then(setStatus)
      .catch((failure) => setError(readApiError(failure).message))
  }, [])

  if (error) return <Alert kind="error">{error}</Alert>
  if (!status) return <p className="muted">Loading…</p>

  const { last_run: run, failed_downloads: failed, recent_images: recent } = status
  return (
    <div className="status-images">
      <LastRun run={run} isOverdue={status.is_overdue} everyHours={status.check_every_hours} />
      <h3>Failed downloads</h3>
      {failed.length === 0 ? (
        <p className="muted">None. Every image was downloaded.</p>
      ) : (
        <DataTable
          columns={FAILED_COLUMNS}
          rows={failed}
          rowKey="scene_id"
          caption="Failed downloads"
        />
      )}
      <h3>Newest images</h3>
      <DataTable columns={COLUMNS} rows={recent} rowKey="scene_id" caption="Newest images" />
      {recent.some((image) => image.is_sample) && (
        <p className="muted">
          <Badge tone="blue">Sample data</Badge> These images are invented for testing.
        </p>
      )}
      <Link to="/lakes" className="back-link">
        Back to all lakes
      </Link>
    </div>
  )
}
