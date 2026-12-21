import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { useActiveSection } from '../../hooks/useActiveSection'
import Logo from '../Logo'
import ThemeToggle from '../ThemeToggle'
import { NAV_LINKS } from './content'

export default function NavBar() {
  const [scrolled, setScrolled] = useState(false)
  const [open, setOpen] = useState(false)
  const active = useActiveSection(NAV_LINKS.map((link) => link.id))

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24)
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  return (
    <header className={`nav ${scrolled ? 'nav--solid' : ''} ${open ? 'nav--open' : ''}`}>
      <div className="nav__inner">
        <Logo />
        <button
          type="button"
          className="nav__menu-button"
          aria-expanded={open}
          aria-controls="nav-links"
          onClick={() => setOpen((value) => !value)}
        >
          <span className="visually-hidden">Menu</span>
          <span className="nav__burger" aria-hidden="true" />
        </button>
        <nav id="nav-links" className="nav__links" aria-label="Page sections">
          {NAV_LINKS.map((link) => (
            <a
              key={link.id}
              href={`#${link.id}`}
              className={active === link.id ? 'is-active' : undefined}
              aria-current={active === link.id ? 'true' : undefined}
              onClick={() => setOpen(false)}
            >
              {link.label}
            </a>
          ))}
          <div className="nav__actions">
            <ThemeToggle />
            <Link to="/sign-in" className="nav__sign-in">
              Sign in
            </Link>
            <Link to="/request-access" className="button button--primary nav__cta">
              Request access
            </Link>
          </div>
        </nav>
      </div>
    </header>
  )
}
