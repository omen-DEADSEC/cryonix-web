import { Link } from 'react-router-dom'

import Logo from '../Logo'
import { NAV_LINKS } from './content'

const YEAR = new Date().getFullYear()

export default function Footer() {
  return (
    <footer className="footer">
      <div className="container footer__inner">
        <div className="footer__brand">
          <Logo />
          <p>
            An AI-based glacial lake monitoring, evacuation-planning and alert-delivery system for
            Northern Pakistan. A final year project.
          </p>
        </div>
        <nav aria-label="Footer">
          <p className="footer__heading">On this page</p>
          <ul>
            {NAV_LINKS.map((link) => (
              <li key={link.id}>
                <a href={`#${link.id}`}>{link.label}</a>
              </li>
            ))}
          </ul>
        </nav>
        <nav aria-label="Accounts">
          <p className="footer__heading">Accounts</p>
          <ul>
            <li>
              <Link to="/sign-in">Sign in</Link>
            </li>
            <li>
              <Link to="/request-access">Request access</Link>
            </li>
            <li>
              <Link to="/reset-password">Forgot password</Link>
            </li>
          </ul>
        </nav>
      </div>
      <div className="container footer__bottom">
        <p>© {YEAR} Cryonix</p>
        <p>
          Satellite imagery:{' '}
          <a href="https://s2maps.eu" target="_blank" rel="noreferrer">
            Sentinel-2 cloudless
          </a>{' '}
          by EOX IT Services GmbH, contains modified Copernicus Sentinel data.
        </p>
      </div>
    </footer>
  )
}
