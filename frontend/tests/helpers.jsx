import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

import { AuthContext } from '../src/auth/context'
import { NotificationsContext, ValleyContext } from '../src/dashboard/context'
import { ThemeProvider } from '../src/theme/ThemeProvider'

const GHIZER = { id: 1, name: 'Ghizer', district: 'Ghizer', village_count: 6, is_pilot: true }
const CHITRAL = { id: 2, name: 'Chitral', district: 'Chitral', village_count: 2, is_pilot: true }

/** Shows a page as a signed-in user sees it, without a server. Returns the context values. */
export function renderPage(page, { path = '/', permissions = [], waiting = {} } = {}) {
  const user = { full_name: 'Test User', role_label: 'Officer', home_path: '/home', permissions }
  const valley = {
    valleys: [GHIZER, CHITRAL],
    active: [GHIZER, CHITRAL],
    valley: GHIZER,
    chooseValley: vi.fn(),
    reloadValleys: vi.fn(),
  }
  const notices = { items: [], unread: 0, waiting, loaded: true, refresh: vi.fn() }
  render(
    <MemoryRouter initialEntries={[path]}>
      <ThemeProvider>
        <AuthContext.Provider value={{ user, checking: false, updateUser: vi.fn() }}>
          <ValleyContext.Provider value={valley}>
            <NotificationsContext.Provider value={notices}>{page}</NotificationsContext.Provider>
          </ValleyContext.Provider>
        </AuthContext.Provider>
      </ThemeProvider>
    </MemoryRouter>,
  )
  return { valley, notices }
}
