import { Route, Routes } from 'react-router-dom'

import RequireRole from './auth/RequireRole'
import AboutPage from './pages/AboutPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import NotFoundPage from './pages/NotFoundPage'
import RequestAccessPage from './pages/RequestAccessPage'
import RoleHomePage from './pages/RoleHomePage'
import SetNewPasswordPage from './pages/SetNewPasswordPage'
import SignInPage from './pages/SignInPage'
import StatusPage from './pages/StatusPage'

// The home path of each role comes from the backend (apps/accounts/services.py HOME_PATHS).
const ROLE_HOMES = [
  { path: '/admin-home', role: 'admin', title: 'System administration' },
  { path: '/officer-home', role: 'officer', title: 'Authority dashboard' },
  { path: '/staff-home', role: 'staff', title: 'Organisation dashboard' },
]

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<AboutPage />} />
      <Route path="/request-access" element={<RequestAccessPage />} />
      <Route path="/sign-in" element={<SignInPage />} />
      <Route path="/reset-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password/:uid/:token" element={<SetNewPasswordPage />} />
      <Route path="/status" element={<StatusPage />} />
      {ROLE_HOMES.map(({ path, role, title }) => (
        <Route
          key={path}
          path={path}
          element={
            <RequireRole roles={[role]}>
              <RoleHomePage title={title} />
            </RequireRole>
          }
        />
      ))}
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
