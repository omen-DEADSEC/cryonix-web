import PropTypes from 'prop-types'

import Logo from './Logo'
import MountainIllustration from './MountainIllustration'
import ThemeToggle from './ThemeToggle'
import { AlertIcon, LakeIcon, RouteIcon } from './icons'

const FEATURES = [
  { icon: LakeIcon, text: 'Lakes checked at every satellite pass' },
  { icon: RouteIcon, text: 'Time each household has to reach safety' },
  { icon: AlertIcon, text: 'Alerts on three channels, with or without mobile network' },
]

/** Split screen from Figma W01 / W02: brand panel on the left, the page's card on the right. */
export default function AuthLayout({ children }) {
  return (
    <div className="auth">
      <aside className="brand-panel">
        <Logo />
        <div className="brand-panel__art">
          <MountainIllustration />
        </div>
        <p className="brand-panel__headline">
          From a changing lake to a safe route for every household
        </p>
        <ul className="feature-list">
          {FEATURES.map(({ icon: Icon, text }) => (
            <li key={text} className="feature-list__item">
              <span className="feature-list__icon">
                <Icon />
              </span>
              {text}
            </li>
          ))}
        </ul>
      </aside>
      <main className="auth__main">
        {children}
        <ThemeToggle />
      </main>
    </div>
  )
}

AuthLayout.propTypes = {
  children: PropTypes.node.isRequired,
}
