import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { readApiError } from '../../api/client'
import { getReviews } from '../../api/dashboard'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import DataTable from '../../components/dashboard/DataTable'
import EmptyState from '../../components/dashboard/EmptyState'
import LevelBadge from '../../components/dashboard/LevelBadge'
import NeedsReviewBadge from '../../components/dashboard/NeedsReviewBadge'
import PageHeader from '../../components/dashboard/PageHeader'
import ReviewDialog from '../../components/dashboard/ReviewDialog'
import { ShieldIcon } from '../../components/icons'
import { dayText, LEVEL_LABELS } from '../../dashboard/format'
import { useNotifications } from '../../dashboard/hooks'

function columnsFor(open) {
  return [
    {
      key: 'lake',
      label: 'Lake',
      strong: true,
      render: (flag) => (
        <>
          <Link to={`/lakes/${flag.lake}`}>{flag.lake}</Link>
          <span className="table__sub">
            {flag.lake_name}, {flag.valley}
          </span>
        </>
      ),
    },
    {
      key: 'reason',
      label: 'Why flagged',
      render: (flag) => (
        <>
          {flag.reason_name}
          <span className="table__sub">
            Compared {dayText(flag.compared_from)} with {dayText(flag.compared_to)}
          </span>
        </>
      ),
    },
    {
      key: 'agreement',
      label: 'Model agreement',
      render: (flag) => (
        <>
          {flag.agreement_percent === null ? 'One model' : `${flag.agreement_percent}%`}
          {flag.needs_review && (
            <span className="table__label">
              <NeedsReviewBadge />
            </span>
          )}
        </>
      ),
    },
    {
      key: 'passes',
      label: 'Passes seen',
      render: (flag) => (flag.passes ? `${flag.passes.seen} of ${flag.passes.of}` : '–'),
    },
    {
      key: 'suggested_level',
      label: 'Suggested level',
      render: (flag) => <LevelBadge level={flag.confirmed_level} />,
    },
    {
      key: 'decision',
      label: 'Decision',
      render: (flag) => (
        <div className="review-buttons">
          <Button aria-label={`Confirm ${flag.lake}`} onClick={() => open(flag, 'confirm')}>
            Confirm
          </Button>
          <Button
            variant="secondary"
            aria-label={`Reject ${flag.lake}`}
            onClick={() => open(flag, 'reject')}
          >
            Reject
          </Button>
        </div>
      ),
    },
  ]
}

function resultText({ flag, decision }, answer) {
  const level = LEVEL_LABELS[answer.level]
  return decision === 'confirm'
    ? `${flag.lake} confirmed. Its level is now ${level}.`
    : `${flag.lake} rejected. Its level stays ${level}.`
}

// LM-06 and LM-07 (FC-30, FC-31), Figma W06: flagged lakes of every valley, and the decision.
export default function ReviewQueuePage() {
  const { refresh } = useNotifications()
  const [flags, setFlags] = useState(null)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)
  const [review, setReview] = useState(null)
  const [version, setVersion] = useState(0) // a new number loads the queue again

  useEffect(() => {
    getReviews()
      .then((body) => setFlags(body.results))
      .catch((failure) => setError(readApiError(failure).message))
  }, [version])

  const columns = useMemo(
    () =>
      columnsFor((flag, decision) => {
        setSuccess(null)
        setReview({ flag, decision })
      }),
    [],
  )

  // Also after a dialog that was closed: another officer may have decided in the meantime
  const close = () => {
    setReview(null)
    setVersion((current) => current + 1)
    refresh() // the number beside the menu item
  }
  const done = (answer) => {
    setSuccess(resultText(review, answer))
    close()
  }

  return (
    <>
      <PageHeader
        title="Review queue"
        subtitle="Lakes flagged by the models. Confirm or reject before the level changes."
      />
      <div className="page-messages">
        <Alert kind="error">{error}</Alert>
        <Alert kind="success">{success}</Alert>
      </div>
      <p className="info-banner info-banner--first">
        <ShieldIcon />A lake goes to Advisory, or back to Baseline, only when an officer confirms
        it. Watch follows by itself when a confirmed lake grows further and dangerous weather is
        forecast.
      </p>
      {!flags && !error && <p className="muted">Loading…</p>}
      {flags?.length === 0 && (
        <div className="card">
          <EmptyState
            title="Nothing to review"
            text="A lake appears here when it grows past its limit, its surroundings change or it suddenly loses water."
          />
        </div>
      )}
      {flags?.length > 0 && (
        <DataTable
          columns={columns}
          rows={flags}
          rowKey="id"
          caption="Lakes that wait for review"
          cards
        />
      )}
      {review && (
        <ReviewDialog flag={review.flag} decision={review.decision} onClose={close} onDone={done} />
      )}
    </>
  )
}
