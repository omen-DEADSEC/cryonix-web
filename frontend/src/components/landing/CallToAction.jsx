import { Link } from 'react-router-dom'
import PropTypes from 'prop-types'

import Reveal from './Reveal'

export default function CallToAction({ notice }) {
  return (
    <section className="section" aria-labelledby="cta-title">
      <div className="container">
        <Reveal className="cta">
          <div>
            <h2 id="cta-title" className="cta__title">
              Working with GB-DMA, PDMA, NDMA or a partner organisation?
            </h2>
            <p className="cta__text">
              Ask for an account. An administrator checks every request before access is given.
            </p>
          </div>
          <div className="cta__actions">
            <Link to="/request-access" className="button button--light button--lg">
              Request access
            </Link>
            <Link to="/sign-in" className="button button--ghost button--lg">
              Sign in
            </Link>
          </div>
        </Reveal>

        {notice && (
          <aside className="notice" aria-label="Official warnings">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 3 2 21h20L12 3z" />
              <path d="M12 10v5M12 18h.01" />
            </svg>
            <p>{notice}</p>
          </aside>
        )}
      </div>
    </section>
  )
}

CallToAction.propTypes = {
  notice: PropTypes.string,
}
