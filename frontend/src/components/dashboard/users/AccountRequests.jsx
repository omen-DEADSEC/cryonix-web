import PropTypes from 'prop-types'
import { useCallback, useEffect, useState } from 'react'

import { getAccountRequests } from '../../../api/admin'
import { readApiError } from '../../../api/client'
import { whenText } from '../../../dashboard/format'
import Alert from '../../Alert'
import Button from '../../Button'
import Badge from '../Badge'
import EmptyState from '../EmptyState'
import { ApproveDialog, RejectDialog } from './RequestDialogs'
import { organisationShape } from './shapes'

const VIEWS = [
  { value: 'waiting', label: 'Waiting' },
  { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' },
]

function decisionText(request) {
  if (request.status === 'waiting') return null
  const who = request.decided_by ?? 'An administrator'
  const verb = request.status === 'approved' ? 'Approved' : 'Rejected'
  return `${verb} by ${who}, ${whenText(request.decided_at)}`
}

// AC-06 (FC-19): account requests from the public "Request access" form, on the users page.
export default function AccountRequests({ organisations, onDecided, onNotice }) {
  const [view, setView] = useState('waiting')
  const [requests, setRequests] = useState(null)
  const [error, setError] = useState(null)
  const [dialog, setDialog] = useState(null)

  const load = useCallback(() => {
    getAccountRequests(view)
      .then((rows) => {
        setRequests(rows)
        setError(null)
      })
      .catch((failure) => setError(readApiError(failure).message))
  }, [view])

  useEffect(load, [load])

  const decided = (text) => {
    setDialog(null)
    onNotice(text)
    onDecided()
    load()
  }

  return (
    <section className="card section-gap" aria-labelledby="requests-title">
      <div className="card__header">
        <h2 id="requests-title" className="card__title">
          Account requests
        </h2>
        <div className="chips" role="group" aria-label="Show requests">
          {VIEWS.map((item) => (
            <button
              key={item.value}
              type="button"
              className={`chip ${view === item.value ? 'chip--active' : ''}`}
              aria-pressed={view === item.value}
              onClick={() => setView(item.value)}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>
      <Alert kind="error">{error}</Alert>
      {requests?.length === 0 && (
        <EmptyState
          title={view === 'waiting' ? 'No requests waiting' : 'Nothing here yet'}
          text="Requests from the public “Request access” page appear here."
        />
      )}
      {requests?.length > 0 && (
        <ul className="request-list">
          {requests.map((request) => (
            <li key={request.id} className="request">
              <div className="request__body">
                <p className="request__name">
                  {request.full_name} <span className="muted">· {request.organisation}</span>
                </p>
                <p className="muted">
                  {request.email} · asked {whenText(request.created_at)}
                </p>
                <p className="request__reason">{request.reason}</p>
                {decisionText(request) && <p className="muted">{decisionText(request)}</p>}
                {request.rejection_reason && (
                  <p>
                    <Badge tone="red">Reason</Badge> {request.rejection_reason}
                  </p>
                )}
              </div>
              {request.status === 'waiting' && (
                <div className="request__actions">
                  <Button
                    variant="secondary"
                    onClick={() => setDialog({ kind: 'reject', request })}
                  >
                    Reject
                  </Button>
                  <Button onClick={() => setDialog({ kind: 'approve', request })}>Approve</Button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}

      {dialog?.kind === 'approve' && (
        <ApproveDialog
          request={dialog.request}
          organisations={organisations}
          onClose={() => setDialog(null)}
          onSaved={() =>
            decided(`${dialog.request.full_name} is approved. A set-up email is on its way.`)
          }
        />
      )}
      {dialog?.kind === 'reject' && (
        <RejectDialog
          request={dialog.request}
          onClose={() => setDialog(null)}
          onSaved={() => decided(`The request from ${dialog.request.full_name} is rejected.`)}
        />
      )}
    </section>
  )
}

AccountRequests.propTypes = {
  organisations: PropTypes.arrayOf(organisationShape).isRequired,
  onDecided: PropTypes.func.isRequired,
  onNotice: PropTypes.func.isRequired,
}
