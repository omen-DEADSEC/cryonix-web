import { Link } from 'react-router-dom'

import HeroScene from './HeroScene'

export default function Hero() {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <HeroScene />
      <div className="hero__content">
        <p className="hero__badge">
          <span className="dot dot--green dot--live" /> Glacial lake monitoring for Northern
          Pakistan
        </p>
        <h1 id="hero-title" className="hero__title">
          From a changing lake to a <span className="hero__accent">safe route</span> for every
          household
        </h1>
        <p className="hero__lead">
          Cryonix watches glacial lakes from space, works out which homes a flood could reach and
          how fast, plans a safe way out for every family, and helps the authorities send warnings
          that arrive even when the mobile network is down.
        </p>
        <div className="hero__actions">
          <a href="#how" className="button button--primary button--lg">
            See how it works
          </a>
          <a href="#valleys" className="button button--ghost button--lg">
            Explore the pilot valleys
          </a>
        </div>
        <p className="hero__signin">
          Work for an authority or partner? <Link to="/sign-in">Sign in</Link> or{' '}
          <Link to="/request-access">request access</Link>.
        </p>
      </div>
      <a href="#stats" className="hero__scroll" aria-label="Scroll to the next section">
        <span />
      </a>
    </section>
  )
}
