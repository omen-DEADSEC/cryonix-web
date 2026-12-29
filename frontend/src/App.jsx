import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'

import RequirePermission from './auth/RequirePermission'
import RequireRole from './auth/RequireRole'
import { ACTIONS, STAFF_ROLES } from './dashboard/navigation'

// Each page is its own file for the browser, loaded when it is opened. A visitor of the public
// page does not load the dashboard.
const AppLayout = lazy(() => import('./components/dashboard/AppLayout'))
const AboutPage = lazy(() => import('./pages/AboutPage'))
const AccountSetupPage = lazy(() => import('./pages/AccountSetupPage'))
const AlertsPage = lazy(() => import('./pages/dashboard/AlertsPage'))
const AuditLogPage = lazy(() => import('./pages/dashboard/AuditLogPage'))
const ExposurePage = lazy(() => import('./pages/dashboard/ExposurePage'))
const ItemDetailPage = lazy(() => import('./pages/dashboard/ItemDetailPage'))
const LakePage = lazy(() => import('./pages/dashboard/LakePage'))
const LakesPage = lazy(() => import('./pages/dashboard/LakesPage'))
const NetworkPage = lazy(() => import('./pages/dashboard/NetworkPage'))
const OrganisationsPage = lazy(() => import('./pages/dashboard/OrganisationsPage'))
const OverviewPage = lazy(() => import('./pages/dashboard/OverviewPage'))
const ProfilePage = lazy(() => import('./pages/dashboard/ProfilePage'))
const ReportsPage = lazy(() => import('./pages/dashboard/ReportsPage'))
const ReviewQueuePage = lazy(() => import('./pages/dashboard/ReviewQueuePage'))
const RolesPage = lazy(() => import('./pages/dashboard/RolesPage'))
const SettingsPage = lazy(() => import('./pages/dashboard/SettingsPage'))
const SheltersPage = lazy(() => import('./pages/dashboard/SheltersPage'))
const UsersPage = lazy(() => import('./pages/dashboard/UsersPage'))
const ForgotPasswordPage = lazy(() => import('./pages/ForgotPasswordPage'))
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'))
const RequestAccessPage = lazy(() => import('./pages/RequestAccessPage'))
const SetNewPasswordPage = lazy(() => import('./pages/SetNewPasswordPage'))
const SignInPage = lazy(() => import('./pages/SignInPage'))
const StatusPage = lazy(() => import('./pages/StatusPage'))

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
    <Suspense fallback={<p className="page-loading">Loading…</p>}>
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
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Suspense>
  )
}
