// Sidebar of the dashboard (Figma W03–W26). Each item names the action it needs (AC-09):
// the signed-in user's `permissions` (from /api/auth/me/) decide what is shown.
// Items without `ready: true` open the "later sprint" page until their stories are built;
// ready items have their own route in App.jsx.
import {
  BuildingIcon,
  CheckSquareIcon,
  FileIcon,
  GearIcon,
  HomeIcon,
  LakeIcon,
  ListIcon,
  PeopleIcon,
  RouteIcon,
  ShelterIcon,
  SignalIcon,
  TriangleIcon,
  UserIcon,
  WavesIcon,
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
        ready: true,
      },
      {
        key: 'review',
        label: 'Review queue',
        path: '/review-queue',
        icon: CheckSquareIcon,
        needs: ACTIONS.reviewLakes,
        ready: true,
      },
    ],
  },
  {
    title: 'Flood and evacuation',
    items: [
      {
        key: 'scenarios',
        label: 'Flood scenarios',
        path: '/flood-scenarios',
        icon: WavesIcon,
        needs: ACTIONS.viewExposure,
      },
      {
        key: 'exposure',
        label: 'Exposure',
        path: '/exposure',
        icon: PeopleIcon,
        needs: ACTIONS.viewExposure,
        ready: true,
      },
      {
        key: 'evacuation',
        label: 'Evacuation',
        path: '/evacuation',
        icon: RouteIcon,
        needs: ACTIONS.planEvacuation,
      },
      {
        key: 'shelters',
        label: 'Shelters',
        path: '/shelters',
        icon: ShelterIcon,
        needs: ACTIONS.manageShelters,
        ready: true,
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
        ready: true,
      },
      {
        key: 'network',
        label: 'Network health',
        path: '/network',
        icon: SignalIcon,
        needs: ACTIONS.viewNetwork,
        ready: true,
      },
      {
        key: 'reports',
        label: 'Reports',
        path: '/reports',
        icon: FileIcon,
        needs: ACTIONS.downloadReports,
        ready: true,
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
        ready: true,
      },
      {
        key: 'organisations',
        label: 'Organisations',
        path: '/organisations',
        icon: BuildingIcon,
        needs: ACTIONS.manageUsers,
        ready: true,
      },
      {
        key: 'settings',
        label: 'Settings',
        path: '/settings',
        icon: GearIcon,
        needs: ACTIONS.changeSettings,
        ready: true,
      },
      {
        key: 'audit',
        label: 'Audit log',
        path: '/audit-log',
        icon: ListIcon,
        needs: ACTIONS.viewAuditLog,
        ready: true,
      },
    ],
  },
]

/** Pages of later sprints, for the routes that show the "coming later" page. */
export const LATER_PAGES = NAV_SECTIONS.flatMap((section) => section.items).filter(
  (item) => item.path && !item.ready,
)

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
