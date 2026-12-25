import { Route, Routes } from 'react-router-dom'

import RequirePermission from './auth/RequirePermission'
import RequireRole from './auth/RequireRole'
import AppLayout from './components/dashboard/AppLayout'
import { ACTIONS, LATER_PAGES, STAFF_ROLES } from './dashboard/navigation'
import AboutPage from './pages/AboutPage'
import AccountSetupPage from './pages/AccountSetupPage'
import AlertsPage from './pages/dashboard/AlertsPage'
import AuditLogPage from './pages/dashboard/AuditLogPage'
import ExposurePage from './pages/dashboard/ExposurePage'
import ItemDetailPage from './pages/dashboard/ItemDetailPage'
import LakePage from './pages/dashboard/LakePage'
import LakesPage from './pages/dashboard/LakesPage'
import LaterPage from './pages/dashboard/LaterPage'
import NetworkPage from './pages/dashboard/NetworkPage'
import OrganisationsPage from './pages/dashboard/OrganisationsPage'
import OverviewPage from './pages/dashboard/OverviewPage'
import ProfilePage from './pages/dashboard/ProfilePage'
import ReportsPage from './pages/dashboard/ReportsPage'
import ReviewQueuePage from './pages/dashboard/ReviewQueuePage'
import RolesPage from './pages/dashboard/RolesPage'
import SettingsPage from './pages/dashboard/SettingsPage'
import SheltersPage from './pages/dashboard/SheltersPage'
import UsersPage from './pages/dashboard/UsersPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import NotFoundPage from './pages/NotFoundPage'
import RequestAccessPage from './pages/RequestAccessPage'
import SetNewPasswordPage from './pages/SetNewPasswordPage'
import SignInPage from './pages/SignInPage'
import StatusPage from './pages/StatusPage'

// The home path of each role comes from the backend (apps/accounts/services.py HOME_PATHS).
// Every role's home is the overview of its valley (DR-01).
const ROLE_HOMES = [
  { path: '/admin-home', role: 'admin' },
  { path: '/officer-home', role: 'officer' },
  { path: '/staff-home', role: 'staff' },
]

// AC-09: pages open only for roles allowed the action; the server refuses the rest anyway.
const allowed = (action, page) => <RequirePermission action={action}>{page}</RequirePermission>

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<AboutPage />} />
      <Route path="/request-access" element={<RequestAccessPage />} />
      <Route path="/sign-in" element={<SignInPage />} />
      <Route path="/reset-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password/:uid/:token" element={<SetNewPasswordPage />} />
      <Route path="/status" element={<StatusPage />} />
      <Route path="/set-up-account/:token" element={<AccountSetupPage />} />

      {/* Dashboard: signed-in staff only. The server checks every role again. */}
      <Route
        element={
          <RequireRole roles={STAFF_ROLES}>
            <AppLayout />
          </RequireRole>
        }
      >
        {ROLE_HOMES.map(({ path, role }) => (
          <Route
            key={path}
            path={path}
            element={
              <RequireRole roles={[role]}>
                <OverviewPage />
              </RequireRole>
            }
          />
        ))}
        <Route path="/reports" element={allowed(ACTIONS.downloadReports, <ReportsPage />)} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/lakes" element={allowed(ACTIONS.viewLakes, <LakesPage />)} />
        <Route path="/lakes/:code" element={allowed(ACTIONS.viewLakes, <LakePage />)} />
        <Route path="/review-queue" element={allowed(ACTIONS.reviewLakes, <ReviewQueuePage />)} />
        <Route path="/alerts" element={allowed(ACTIONS.viewLakes, <AlertsPage />)} />
        <Route path="/exposure" element={allowed(ACTIONS.viewExposure, <ExposurePage />)} />
        <Route path="/shelters" element={allowed(ACTIONS.manageShelters, <SheltersPage />)} />
        <Route path="/network" element={allowed(ACTIONS.viewNetwork, <NetworkPage />)} />
        <Route path="/network/:code" element={allowed(ACTIONS.viewNetwork, <ItemDetailPage />)} />
        <Route path="/settings" element={allowed(ACTIONS.changeSettings, <SettingsPage />)} />
        <Route path="/audit-log" element={allowed(ACTIONS.viewAuditLog, <AuditLogPage />)} />
        <Route path="/users" element={allowed(ACTIONS.manageUsers, <UsersPage />)} />
        <Route path="/users/roles" element={allowed(ACTIONS.manageUsers, <RolesPage />)} />
        <Route
          path="/organisations"
          element={allowed(ACTIONS.manageUsers, <OrganisationsPage />)}
        />
        {LATER_PAGES.map((item) => (
          <Route
            key={item.key}
            path={item.path}
            element={allowed(item.needs, <LaterPage title={item.label} />)}
          />
        ))}
        <Route
          path="/alerts/new"
          element={allowed(ACTIONS.createAlerts, <LaterPage title="Create alert" />)}
        />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
