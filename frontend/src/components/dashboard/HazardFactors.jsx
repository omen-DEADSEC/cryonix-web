import PropTypes from 'prop-types'

const MOST_POINTS = 20 // of one factor, as in backend/apps/lakes/hazard.py

// LM-10: the hazard score of a lake and the five factors behind it.
export default function HazardFactors({ lake }) {
  return (
    <section className="card" aria-labelledby="hazard-title">
      <h2 id="hazard-title" className="card__title">
        Hazard score
      </h2>
      <p>
        <strong>{lake.hazard_score} of 100</strong> · rank {lake.hazard_rank} of{' '}
        {lake.lakes_in_valley} in {lake.valley}
      </p>
      <ul className="bars">
        {lake.hazard_factors.map((factor) => (
          <li key={factor.key}>
            <div className="bars__label">
              <span>{factor.name}</span>
              <span>
                {factor.points} of {MOST_POINTS}
              </span>
            </div>
            <span className="bars__track" aria-hidden="true">
              <span
                className="bars__fill"
                style={{ width: `${(factor.points / MOST_POINTS) * 100}%` }}
              />
            </span>
            <span className="muted">{factor.value}</span>
          </li>
        ))}
      </ul>
      <p className="muted">
        Every factor gives up to {MOST_POINTS} points. A factor that is not known yet counts half.
      </p>
    </section>
  )
}

HazardFactors.propTypes = {
  lake: PropTypes.shape({
    valley: PropTypes.string.isRequired,
    hazard_score: PropTypes.number.isRequired,
    hazard_rank: PropTypes.number.isRequired,
    lakes_in_valley: PropTypes.number.isRequired,
    hazard_factors: PropTypes.arrayOf(
      PropTypes.shape({
        key: PropTypes.string.isRequired,
        name: PropTypes.string.isRequired,
        value: PropTypes.string.isRequired,
        points: PropTypes.number.isRequired,
      }),
    ).isRequired,
  }).isRequired,
}
