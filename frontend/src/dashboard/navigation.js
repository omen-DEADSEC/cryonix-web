// Sidebar of the dashboard (Figma W03–W26). Each item names the action it needs (AC-09):
// the signed-in user's `permissions` (from /api/auth/me/) decide what is shown.
// Only pages that work are listed; each has its route in App.jsx. Flood scenarios (Exposure epic),
// Evacuation and "Create alert" are added with their stories in a later sprint.
import {
  BuildingIcon,
  CheckSquareIcon,
  FileIcon,
  GearIcon,
  HomeIcon,
  LakeIcon,
  ListIcon,
  PeopleIcon,
  ShelterIcon,
  SignalIcon,
  TriangleIcon,
  UserIcon,
} from '../components/icons'

export const STAFF_ROLES = ['admin', 'officer', 'staff']

// Same keys as backend/apps/accounts/roles.py (class Action)
export const ACTIONS = {
  viewLakes: 'view_lakes',
  reviewLakes: 'review_lakes',
  viewExposure: 'view_exposure',
  planEvacuation: 'plan_evacuation',
  manageShelters: 'manage_shelters',
  createAlerts: 'create_alerts',
  viewNetwork: 'view_network',
  downloadReports: 'download_reports',
  manageUsers: 'manage_users',
  changeSettings: 'change_settings',
  viewAuditLog: 'view_audit_log',
}

export const NAV_SECTIONS = [
  {
    title: null,
    items: [
      { key: 'overview', label: 'Overview', icon: HomeIcon, needs: ACTIONS.viewLakes, home: true },
    ],
  },
  {
    title: 'Monitoring',
    items: [
      {
        key: 'lakes',
        label: 'Lakes',
        path: '/lakes',
        icon: LakeIcon,
        needs: ACTIONS.viewLakes,
      },
      {
        key: 'review',
        label: 'Review queue',
        path: '/review-queue',
        icon: CheckSquareIcon,
        needs: ACTIONS.reviewLakes,
      },
    ],
  },
  {
    title: 'Flood and evacuation',
    items: [
      {
        key: 'exposure',
        label: 'Exposure',
        path: '/exposure',
        icon: PeopleIcon,
        needs: ACTIONS.viewExposure,
      },
      {
        key: 'shelters',
        label: 'Shelters',
        path: '/shelters',
        icon: ShelterIcon,
        needs: ACTIONS.manageShelters,
      },
    ],
  },
  {
    title: 'Alerting',
    items: [
      {
        key: 'alerts',
        label: 'Alerts',
        path: '/alerts',
        icon: TriangleIcon,
        needs: ACTIONS.viewLakes,
      },
      {
        key: 'network',
        label: 'Network health',
        path: '/network',
        icon: SignalIcon,
        needs: ACTIONS.viewNetwork,
      },
      {
        key: 'reports',
        label: 'Reports',
        path: '/reports',
        icon: FileIcon,
        needs: ACTIONS.downloadReports,
      },
    ],
  },
  {
    title: 'Administration',
    items: [
      {
        key: 'users',
        label: 'Users and roles',
        path: '/users',
        icon: UserIcon,
        needs: ACTIONS.manageUsers,
      },
      {
        key: 'organisations',
        label: 'Organisations',
        path: '/organisations',
        icon: BuildingIcon,
        needs: ACTIONS.manageUsers,
      },
      {
        key: 'settings',
        label: 'Settings',
        path: '/settings',
        icon: GearIcon,
        needs: ACTIONS.changeSettings,
      },
      {
        key: 'audit',
        label: 'Audit log',
        path: '/audit-log',
        icon: ListIcon,
        needs: ACTIONS.viewAuditLog,
      },
    ],
  },
]

/** The sidebar for one user: items they may not use are hidden, then empty sections. */
export function navigationFor(user) {
  const allowed = new Set(user.permissions ?? [])
  return NAV_SECTIONS.map((section) => ({
    ...section,
    items: section.items
      .filter((item) => allowed.has(item.needs))
      .map((item) => (item.home ? { ...item, path: user.home_path } : item)),
  })).filter((section) => section.items.length > 0)
}
