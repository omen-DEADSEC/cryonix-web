import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'

import { getAlerts, getLake, getLakes, getReviews, sendReview } from '../src/api/dashboard'
import Sidebar from '../src/components/dashboard/Sidebar'
import { navigationFor } from '../src/dashboard/navigation'
import AlertsPage from '../src/pages/dashboard/AlertsPage'
import LakePage from '../src/pages/dashboard/LakePage'
import LakesPage from '../src/pages/dashboard/LakesPage'
import ReviewQueuePage from '../src/pages/dashboard/ReviewQueuePage'
import { renderPage } from './helpers'

vi.mock('../src/api/dashboard')
vi.mock('../src/components/dashboard/OutlineMap', () => ({ default: () => <p>Map</p> }))
vi.mock('../src/components/dashboard/ValleyMap', () => ({ default: () => <p>Map</p> }))

const IMAGE = {
  scene_id: 'S2_1',
  acquired_at: '2026-12-20T05:40:00Z',
  sensor_name: 'Sentinel-2',
  cloud_percent: 5,
  area_ha: 4.9,
  outline: { type: 'MultiPolygon', coordinates: [[[[73, 36]]]] },
  agreement_percent: null,
  uncertain: null,
}
const FLAG = {
  id: 7,
  lake: 'L-003',
  lake_name: 'Tildas glacier pond',
  valley: 'Ghizer',
  level: 'warning',
  reason_name: 'Area above past maximum · Surroundings changed',
  text: 'Area +6.5% against its past maximum.',
  compared_from: '2026-07-15',
  compared_to: '2026-12-20',
  area_from_ha: 4.6,
  area_to_ha: 4.9,
  suggested_level: 'advisory',
  confirmed_level: 'warning',
  agreement_percent: null,
  needs_review: false,
  passes: { seen: 1, of: 3 },
  image: IMAGE,
  is_sample: true,
}

// LM-06, LM-07 (FC-30, FC-31)
describe('Review queue', () => {
  it('names every reason and never offers a lower level', async () => {
    getReviews.mockResolvedValue({ results: [FLAG] })
    sendReview.mockResolvedValue({ level: 'warning' })
    const { notices } = renderPage(<ReviewQueuePage />)

    expect(await screen.findByText(FLAG.reason_name)).toBeTruthy()
    await userEvent.click(screen.getByRole('button', { name: 'Confirm L-003' }))
    const dialog = screen.getByRole('dialog')
    await userEvent.type(within(dialog).getByLabelText(/Note/), 'Seen on both images.')
    await userEvent.click(within(dialog).getByRole('button', { name: 'Confirm Warning' }))

    expect(sendReview).toHaveBeenCalledWith(7, 'confirm', 'Seen on both images.')
    expect(await screen.findByText('L-003 confirmed. Its level is now Warning.')).toBeTruthy()
    expect(notices.refresh).toHaveBeenCalled()
  })
})

// CA-02 and DR-04: an active alert whose lake went down
describe('Alerts', () => {
  const alert = {
    code: 'A-0012',
    lake: 'L-001',
    level: 'watch',
    lake_level: 'advisory',
    is_above_its_lake: true,
    status: 'active',
    sent_at: '2026-12-12T10:00:00Z',
    delivered_percent: 85,
    delivery: [{ village: 'Badswat' }],
  }

  it('marks an alert that is higher than its lake', async () => {
    getAlerts.mockResolvedValue({ results: [alert] })
    renderPage(<AlertsPage />, { permissions: ['create_alerts'] })

    expect(await screen.findByText('Check: lake is now at Advisory')).toBeTruthy()
    expect(screen.queryByText('Create alert')).toBeNull() // comes with the Alert epic
  })

  it('does not mark other alerts', async () => {
    getAlerts.mockResolvedValue({ results: [{ ...alert, is_above_its_lake: false }] })
    renderPage(<AlertsPage />)

    expect(await screen.findByText('Badswat')).toBeTruthy()
    expect(screen.queryByText(/Check:/)).toBeNull()
  })
})

// A lake that the trained model mapped once, in 2020
const MODEL_LAKE = {
  code: 'L-006',
  name: 'Unnamed lake',
  valley: 'Ghizer',
  dam_type: 'Not known yet',
  first_village: '',
  village_distance_km: null,
  level: 'baseline',
  area_ha: 44.5,
  past_max_ha: 44.5,
  area_change_percent: 0,
  growth_30_days_percent: null,
  hazard_score: 50,
  hazard_rank: 2,
  lakes_in_valley: 138,
  hazard_factors: [],
  last_pass_at: '2020-09-22T07:00:00Z',
  sensor_name: 'Sentinel-2',
  is_under_cloud: false,
  is_sample: false,
  needs_review: false,
  open_flag: null,
  weather: null,
  notes: [],
  reviews: [],
  images: [{ ...IMAGE, acquired_at: '2020-09-22T07:00:00Z', cloud_percent: null }],
  history: [{ acquired_at: '2020-09-22T07:00:00Z', area_ha: 44.5, sensor_name: 'Sentinel-2' }],
}

// LM-04 (FC-28)
describe('Lakes', () => {
  it('tells real lakes from sample lakes and shows the year of an old image', async () => {
    getLakes.mockResolvedValue({
      results: [MODEL_LAKE, { ...MODEL_LAKE, code: 'L-001', name: 'Badswat', is_sample: true }],
    })
    renderPage(<LakesPage />)

    const row = async (name) => (await screen.findByRole('link', { name })).closest('tr')
    expect(within(await row(/L-001/)).getByText('Sample data')).toBeTruthy()
    const real = within(await row(/L-006/))
    expect(real.queryByText('Sample data')).toBeNull()
    expect(real.getByText(/2020/)).toBeTruthy()
    expect(real.getByText('Not known yet', { selector: 'td:nth-child(5)' })).toBeTruthy()
  })
})

// LM-05 (FC-29)
describe('Lake page', () => {
  it('says that a model lake was seen once and in which year', async () => {
    getLake.mockResolvedValue(MODEL_LAKE)
    renderPage(
      <Routes>
        <Route path="/lakes/:code" element={<LakePage />} />
      </Routes>,
      { path: '/lakes/L-006' },
    )

    expect((await screen.findByText('Model result')).closest('p').textContent).toMatch(
      /images of .*2020.* only image so far/,
    )
    expect(screen.queryByText('Sample data')).toBeNull()
  })

  it('moves the top bar to the valley of the lake', async () => {
    const dry = { ...IMAGE, scene_id: 'S2_2', area_ha: 0, outline: { coordinates: [] } }
    getLake.mockResolvedValue({
      code: 'L-004',
      name: 'Golen Gol upper lake',
      valley: 'Chitral',
      dam_type: 'Not known yet',
      first_village: 'Golen',
      village_distance_km: 5.6,
      level: 'warning',
      area_ha: 0,
      past_max_ha: 10.5,
      growth_30_days_percent: -100,
      hazard_score: 60,
      hazard_rank: 1,
      lakes_in_valley: 2,
      hazard_factors: [],
      last_pass_at: dry.acquired_at,
      sensor_name: 'Sentinel-2',
      is_under_cloud: false,
      is_sample: true,
      needs_review: false,
      open_flag: null,
      weather: null,
      notes: [],
      reviews: [],
      images: [dry, IMAGE],
      history: [
        { acquired_at: '2026-12-15T05:40:00Z', area_ha: 4.9, sensor_name: 'Sentinel-2' },
        { acquired_at: dry.acquired_at, area_ha: 0, sensor_name: 'Sentinel-2' },
      ],
    })

    const { valley } = renderPage(
      <Routes>
        <Route path="/lakes/:code" element={<LakePage />} />
      </Routes>,
      { path: '/lakes/L-004' },
    )

    expect(await screen.findByText(/No water was seen in this image/)).toBeTruthy()
    expect(valley.chooseValley).toHaveBeenCalledWith(2)
    expect(screen.getByText(/^Dam type not known yet · /)).toBeTruthy()
  })
})

// DR-01, AC-02: the menu
describe('Menu', () => {
  it('shows how much work waits', () => {
    renderPage(<Sidebar />, {
      permissions: ['review_lakes', 'manage_users'],
      waiting: { review: 2, users: 0 },
    })

    expect(screen.getByRole('link', { name: /Review queue/ }).textContent).toContain('2')
    expect(screen.getByRole('link', { name: 'Users and roles' })).toBeTruthy()
  })

  it('lists no page that does not work yet', () => {
    const user = { permissions: ['view_exposure', 'plan_evacuation'], home_path: '/home' }
    const labels = navigationFor(user).flatMap((part) => part.items.map((item) => item.label))

    expect(labels).toEqual(['Exposure'])
  })
})
