import PropTypes from 'prop-types'
import { Link } from 'react-router-dom'

import { useAuth } from '../../auth/useAuth'
import { LEVEL_LABELS, whenText } from '../../dashboard/format'
import { ACTIONS } from '../../dashboard/navigation'
import { ShieldIcon } from '../icons'

import Badge from './Badge'

const STATUS_TONES = { confirmed: 'green', rejected: 'grey' }

/** LM-06: a flag of this lake is in the review queue. Only reviewers get the link (LM-11). */
export function WaitsForReview({ flag }) {
  const { user } = useAuth()
  const mayReview = user.permissions.includes(ACTIONS.reviewLakes)
  return (
    <p className="info-banner info-banner--flat">
      <ShieldIcon />
      <span>
        <strong>Waits for review: {flag.reason_name}.</strong> {flag.text}{' '}
        {mayReview && <Link to="/review-queue">Open the review queue</Link>}
      </span>
    </p>
  )
}

WaitsForReview.propTypes = {
  flag: PropTypes.shape({
    reason_name: PropTypes.string.isRequired,
    text: PropTypes.string.isRequired,
  }).isRequired,
}

/** LM-07: who decided what about this lake, and when. */
export function PastReviews({ reviews }) {
  return (
    <section className="card" aria-labelledby="reviews-title">
      <h2 id="reviews-title" className="card__title">
        Reviews
      </h2>
      {reviews.length === 0 && <p className="muted">No review of this lake yet.</p>}
      <ul className="row-list">
        {reviews.map((review) => (
          <li key={review.id} className="row-list__item row-list__item--top">
            <div>
              <p className="row-list__title">
                {review.reason_name} · {LEVEL_LABELS[review.suggested_level]}
              </p>
              <p>{review.note}</p>
              <p className="muted">
                {review.decided_by}, {whenText(review.decided_at)}
              </p>
            </div>
            <Badge tone={STATUS_TONES[review.status]}>{review.status_name}</Badge>
          </li>
        ))}
      </ul>
    </section>
  )
}

PastReviews.propTypes = {
  reviews: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.number.isRequired,
      status: PropTypes.oneOf(Object.keys(STATUS_TONES)).isRequired,
      status_name: PropTypes.string.isRequired,
      reason_name: PropTypes.string.isRequired,
      suggested_level: PropTypes.string.isRequired,
      decided_at: PropTypes.string.isRequired,
      decided_by: PropTypes.string.isRequired,
      note: PropTypes.string.isRequired,
    }),
  ).isRequired,
}
