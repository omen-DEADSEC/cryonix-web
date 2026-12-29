import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'

import * as accounts from '../src/api/accounts'
import { AuthProvider } from '../src/auth/AuthProvider'
import RequireRole from '../src/auth/RequireRole'
import { useAuth } from '../src/auth/useAuth'
import SignInPage from '../src/pages/SignInPage'
import { ThemeProvider } from '../src/theme/ThemeProvider'

vi.mock('../src/api/accounts')

function LeaveButton() {
  const { signOut } = useAuth()
  return (
    <button type="button" onClick={signOut}>
      Sign out
    </button>
  )
}

const staffOnly = (page) => <RequireRole roles={['officer', 'staff']}>{page}</RequireRole>
const adminOnly = (page) => <RequireRole roles={['admin']}>{page}</RequireRole>

function openPage(path) {
  const router = createMemoryRouter(
    [
      { path: '/sign-in', element: <SignInPage /> },
      { path: '/officer-home', element: staffOnly(<h1>Home</h1>) },
      { path: '/lakes/:code', element: staffOnly(<LeaveButton />) },
      { path: '/users', element: adminOnly(<h1>Users</h1>) },
    ],
    { initialEntries: [path] },
  )
  render(
    <ThemeProvider>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </ThemeProvider>,
  )
  return () => `${router.state.location.pathname}${router.state.location.search}`
}

async function signIn() {
  await userEvent.type(await screen.findByLabelText(/Email/), 'officer@example.org')
  await userEvent.type(screen.getByLabelText(/Password/), 'not-a-real-one')
  await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))
}

// AC-04 (FC-17), DR-04 (FC-95)
describe('Sign in', () => {
  beforeEach(() => {
    window.sessionStorage.clear()
    accounts.signIn.mockResolvedValue({
      token: 'abc',
      user: { role: 'officer', home_path: '/officer-home' },
    })
    accounts.signOut.mockResolvedValue()
  })

  it('opens the page of the link in an email', async () => {
    const address = openPage('/lakes/L-001?from=email')
    await signIn()

    expect(await screen.findByText('Sign out')).toBeTruthy()
    expect(address()).toBe('/lakes/L-001?from=email')
  })

  it('opens the home page without a link', async () => {
    openPage('/sign-in')
    await signIn()

    expect(await screen.findByText('Home')).toBeTruthy()
  })

  it('opens the home page when the role may not open the page', async () => {
    openPage('/users')
    await signIn()

    expect(await screen.findByText('Home')).toBeTruthy()
  })

  it('starts at the home page after "Sign out"', async () => {
    openPage('/lakes/L-001')
    await signIn()
    await userEvent.click(await screen.findByText('Sign out'))
    await signIn()

    expect(await screen.findByText('Home')).toBeTruthy()
  })
})
