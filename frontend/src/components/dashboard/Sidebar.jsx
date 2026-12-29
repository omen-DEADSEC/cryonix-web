import { NavLink, Link } from 'react-router-dom'

import { useAuth } from '../../auth/useAuth'
import { initialsOf } from '../../dashboard/format'
import { useNotifications } from '../../dashboard/hooks'
import { navigationFor } from '../../dashboard/navigation'
import Logo from '../Logo'

export default function Sidebar() {
  const { user } = useAuth()
  const { waiting } = useNotifications()
  const sections = navigationFor(user)

  return (
    <aside className="sidebar" aria-label="Main menu">
      <div className="sidebar__brand">
        <Logo to={user.home_path} />
      </div>
      <nav className="sidebar__nav">
        {sections.map((section) => (
          <div key={section.title ?? 'home'} className="sidebar__section">
            {section.title && <p className="sidebar__heading">{section.title}</p>}
            <ul>
              {section.items.map(({ key, label, path, icon: Icon }) => (
                <li key={key}>
                  <NavLink to={path} end className="sidebar__link">
                    <Icon width={20} height={20} />
                    {label}
                    {waiting[key] > 0 && (
                      <span className="sidebar__count">
                        {waiting[key]}
                        <span className="visually-hidden"> waiting</span>
                      </span>
                    )}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
      <Link to="/profile" className="sidebar__user">
        <span className="avatar">{initialsOf(user)}</span>
        <span>
          <span className="sidebar__user-name">Signed in</span>
          <span className="sidebar__user-role">Role: {user.role_label}</span>
        </span>
      </Link>
    </aside>
  )
}
