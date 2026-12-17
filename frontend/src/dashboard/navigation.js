// Sidebar of the dashboard (Figma W03–W26), with the roles that see each item.
// `ready: false` items open the "later sprint" page until their stories are built.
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
const OFFICERS = ['admin', 'officer']
const ADMINS = ['admin']

export const NAV_SECTIONS = [
  {
    title: null,
    items: [{ key: 'overview', label: 'Overview', icon: HomeIcon, roles: STAFF_ROLES, home: true }],
  },
  {
    title: 'Monitoring',
    items: [
      { key: 'lakes', label: 'Lakes', path: '/lakes', icon: LakeIcon, roles: STAFF_ROLES },
      {
        key: 'review',
        label: 'Review queue',
        path: '/review-queue',
        icon: CheckSquareIcon,
        roles: OFFICERS,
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
        roles: STAFF_ROLES,
      },
      {
        key: 'exposure',
        label: 'Exposure',
        path: '/exposure',
        icon: PeopleIcon,
        roles: STAFF_ROLES,
      },
      {
        key: 'evacuation',
        label: 'Evacuation',
        path: '/evacuation',
        icon: RouteIcon,
        roles: STAFF_ROLES,
      },
      {
        key: 'shelters',
        label: 'Shelters',
        path: '/shelters',
        icon: ShelterIcon,
        roles: STAFF_ROLES,
      },
    ],
  },
  {
    title: 'Alerting',
    items: [
      { key: 'alerts', label: 'Alerts', path: '/alerts', icon: TriangleIcon, roles: STAFF_ROLES },
      {
        key: 'network',
        label: 'Network health',
        path: '/network',
        icon: SignalIcon,
        roles: OFFICERS,
      },
      {
        key: 'reports',
        label: 'Reports',
        path: '/reports',
        icon: FileIcon,
        roles: STAFF_ROLES,
        ready: true,
      },
    ],
  },
  {
    title: 'Administration',
    items: [
      { key: 'users', label: 'Users and roles', path: '/users', icon: UserIcon, roles: ADMINS },
      {
        key: 'organisations',
        label: 'Organisations',
        path: '/organisations',
        icon: BuildingIcon,
        roles: ADMINS,
      },
      {
        key: 'settings',
        label: 'Settings',
        path: '/settings',
        icon: GearIcon,
        roles: ADMINS,
        ready: true,
      },
      {
        key: 'audit',
        label: 'Audit log',
        path: '/audit-log',
        icon: ListIcon,
        roles: ADMINS,
        ready: true,
      },
    ],
  },
]

/** Pages of later sprints, for the routes that show the "coming later" page. */
export const LATER_PAGES = NAV_SECTIONS.flatMap((section) => section.items).filter(
  (item) => item.path && !item.ready,
)

/** The sidebar for one role: sections without any visible item are dropped. */
export function navigationFor(role, homePath) {
  return NAV_SECTIONS.map((section) => ({
    ...section,
    items: section.items
      .filter((item) => item.roles.includes(role))
      .map((item) => (item.home ? { ...item, path: homePath } : item)),
  })).filter((section) => section.items.length > 0)
}
