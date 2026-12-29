import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Link, Route, Routes } from 'react-router-dom'

import { getSettings, saveSettings } from '../src/api/dashboard'
import { toPayload } from '../src/dashboard/settingsForm'
import SettingsPage from '../src/pages/dashboard/SettingsPage'
import { renderPage } from './helpers'

vi.mock('../src/api/dashboard')

const SETTINGS = {
  advisory_growth_percent: 5,
  watch_growth_percent: 10,
  heat_above_normal_c: 5,
  heat_days: 3,
  heavy_rain_mm: null,
  shelter_filling_percent: 90,
  node_report_minutes: 15,
  node_silent_after_missed: 4,
  satellite_check_hours: 24,
  watch_needs_weather_risk: true,
  watch_message: 'Be ready.',
  warning_message: 'Go now.',
  all_clear_message: 'It is safe.',
  lora_enabled: true,
  app_enabled: true,
  cell_broadcast_enabled: true,
  active_valleys: [1, 2],
  updated_at: '2026-12-29T10:00:00Z',
}

// DR-05 (FC-96)
describe('Settings', () => {
  beforeEach(() => {
    getSettings.mockResolvedValue(SETTINGS)
    saveSettings.mockImplementation((values) => Promise.resolve({ ...values, changes_logged: 1 }))
  })

  it('keeps an empty rain limit empty when another value is saved', async () => {
    const { valley } = renderPage(<SettingsPage />)
    const heatDays = await screen.findByLabelText('Heat: days in a row')

    await userEvent.clear(heatDays)
    await userEvent.type(heatDays, '4')
    await userEvent.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(saveSettings).toHaveBeenCalledWith(
      expect.objectContaining({ heavy_rain_mm: null, heat_days: 4 }),
    )
    expect(await screen.findByText(/1 change was written/)).toBeTruthy()
    expect(valley.reloadValleys).toHaveBeenCalled()
  })

  it('has nothing to save before something is changed', async () => {
    renderPage(<SettingsPage />)

    expect((await screen.findByRole('button', { name: 'Save changes' })).disabled).toBe(true)
  })

  it('asks before a change that is not saved is left', async () => {
    renderPage(
      <Routes>
        <Route
          path="/settings"
          element={
            <>
              <Link to="/lakes">Lakes</Link>
              <SettingsPage />
            </>
          }
        />
        <Route path="/lakes" element={<h1>Lakes page</h1>} />
      </Routes>,
      { path: '/settings' },
    )
    const heatDays = await screen.findByLabelText('Heat: days in a row')
    expect(screen.queryByText('Not saved yet')).toBeNull()

    await userEvent.type(heatDays, '0')
    expect(screen.getByText('Not saved yet')).toBeTruthy()
    await userEvent.click(screen.getByRole('link', { name: 'Lakes' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Stay on this page' }))
    expect(screen.getByLabelText('Heat: days in a row').value).toBe('30')

    await userEvent.click(screen.getByRole('link', { name: 'Lakes' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Leave without saving' }))
    expect(await screen.findByText('Lakes page')).toBeTruthy()
  })

  it('does not ask after saving', async () => {
    renderPage(<SettingsPage />)
    await userEvent.type(await screen.findByLabelText('Heat: days in a row'), '0')

    await userEvent.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText(/1 change was written/)).toBeTruthy()
    expect(screen.queryByText('Not saved yet')).toBeNull()
  })

  it.each([
    [null, null],
    ['', null],
    ['0', 0],
    ['25', 25],
    [25, 25],
  ])('sends a rain limit of %o as %o', (typed, sent) => {
    expect(toPayload({ heavy_rain_mm: typed }).heavy_rain_mm).toBe(sent)
  })
})
