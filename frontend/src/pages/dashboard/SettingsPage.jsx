import { useEffect, useState } from 'react'

import { readApiError } from '../../api/client'
import { getSettings, saveSettings } from '../../api/dashboard'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import PageHeader from '../../components/dashboard/PageHeader'
import Switch from '../../components/dashboard/Switch'
import { PencilIcon } from '../../components/icons'
import TextField from '../../components/TextField'
import ThemeToggle from '../../components/ThemeToggle'
import { useValley } from '../../dashboard/hooks'

const NUMBER_FIELDS = [
  'advisory_growth_percent',
  'watch_growth_percent',
  'heat_above_normal_c',
  'heat_days',
  'heavy_rain_mm',
  'shelter_filling_percent',
  'node_report_minutes',
  'node_silent_after_missed',
  'satellite_check_hours',
]
const TEMPLATES = [
  { field: 'watch_message', label: 'Watch' },
  { field: 'warning_message', label: 'Warning' },
  { field: 'all_clear_message', label: 'All clear' },
]
const CHANNELS = [
  {
    field: 'lora_enabled',
    label: 'LoRa mesh to loudspeakers',
    detail: 'Loudspeakers of mosques and jamatkhanas',
  },
  { field: 'app_enabled', label: 'Mobile app', detail: 'Push notifications' },
  {
    field: 'cell_broadcast_enabled',
    label: 'Cell broadcast and robocall',
    detail: 'Through the gateway',
  },
]
const SMS_LENGTH = 160

// The form keeps numbers as text while typing; they are sent as numbers.
function toPayload(form) {
  const payload = { ...form }
  NUMBER_FIELDS.forEach((field) => {
    payload[field] = form[field] === '' ? null : Number(form[field])
  })
  delete payload.updated_at
  return payload
}

// DR-05 (FC-96), Figma W24: thresholds, intervals, templates, valleys, channels, appearance.
export default function SettingsPage() {
  const { valleys } = useValley()
  const [form, setForm] = useState(null)
  const [saved, setSaved] = useState(null)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
  const [success, setSuccess] = useState(null)
  const [editing, setEditing] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getSettings()
      .then((data) => {
        setForm(data)
        setSaved(data)
      })
      .catch((failure) => setMessage(readApiError(failure).message))
  }, [])

  if (!form) {
    return (
      <>
        <PageHeader
          title="Settings"
          subtitle="Thresholds, message templates, valleys and appearance"
        />
        <Alert kind="error">{message}</Alert>
      </>
    )
  }

  const changed = JSON.stringify(toPayload(form)) !== JSON.stringify(toPayload(saved))

  const set = (field, value) => {
    setForm((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined, channels: undefined }))
    setSuccess(null)
  }
  const onInput = (event) => set(event.target.name, event.target.value)

  const toggleValley = (id, on) => {
    const next = on
      ? [...form.active_valleys, id]
      : form.active_valleys.filter((item) => item !== id)
    set('active_valleys', next)
  }

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    setSuccess(null)
    try {
      const result = await saveSettings(toPayload(form))
      setForm(result)
      setSaved(result)
      setEditing(null)
      setSuccess(
        result.changes_logged === 1
          ? 'Saved. 1 change was written to the audit log.'
          : `Saved. ${result.changes_logged} changes were written to the audit log.`,
      )
    } catch (failure) {
      const { message: text, fields } = readApiError(failure)
      setErrors(fields)
      setMessage(text ?? 'Some values need fixing. Nothing was saved.')
    } finally {
      setBusy(false)
    }
  }

  const numberField = (name, label, hint) => (
    <TextField
      label={label}
      name={name}
      type="number"
      inputMode="numeric"
      value={String(form[name] ?? '')}
      onChange={onInput}
      error={errors[name]}
      hint={hint}
    />
  )

  return (
    <form onSubmit={submit} noValidate>
      <PageHeader
        title="Settings"
        subtitle="Thresholds, message templates, valleys and appearance"
        actions={
          <Button type="submit" busy={busy} disabled={!changed}>
            {busy ? 'Saving…' : 'Save changes'}
          </Button>
        }
      />
      <div className="page-messages">
        <Alert kind="error">{message}</Alert>
        <Alert kind="success">{success}</Alert>
        {errors.channels && <Alert kind="error">{errors.channels}</Alert>}
        {errors.active_valleys && <Alert kind="error">{errors.active_valleys}</Alert>}
      </div>

      <div className="settings-grid">
        <div className="settings-grid__main">
          <section className="card" aria-labelledby="thresholds-title">
            <h2 id="thresholds-title" className="card__title">
              Alert thresholds
            </h2>
            {numberField(
              'advisory_growth_percent',
              'Advisory when lake area is above past maximum by (%)',
            )}
            {numberField(
              'watch_growth_percent',
              'Watch when lake area is above past maximum by (%)',
            )}
            <label className="checkbox">
              <input
                type="checkbox"
                checked={form.watch_needs_weather_risk}
                onChange={(event) => set('watch_needs_weather_risk', event.target.checked)}
              />
              Watch only when growth and a heat wave or heavy rain occur together
            </label>
            <div className="form-row form-row--three">
              {numberField('heat_above_normal_c', 'Heat: above normal (°C)')}
              {numberField('heat_days', 'Heat: days in a row')}
              {numberField(
                'heavy_rain_mm',
                'Heavy rain: from (mm a day)',
                'Empty: rain does not count',
              )}
            </div>
            {numberField(
              'shelter_filling_percent',
              'Shelter is marked "filling" at (% of capacity)',
            )}
          </section>

          <section className="card" aria-labelledby="intervals-title">
            <h2 id="intervals-title" className="card__title">
              Monitoring intervals
            </h2>
            <div className="form-row form-row--three">
              {numberField('node_report_minutes', 'Node reports every (minutes)')}
              {numberField('node_silent_after_missed', 'Silent after missed reports')}
              {numberField('satellite_check_hours', 'Satellite check every (hours)')}
            </div>
          </section>

          <section className="card" aria-labelledby="templates-title">
            <h2 id="templates-title" className="card__title">
              Message templates
            </h2>
            <ul className="row-list">
              {TEMPLATES.map(({ field, label }) => (
                <li key={field} className="row-list__item row-list__item--top">
                  {editing === field ? (
                    <TextField
                      label={label}
                      name={field}
                      multiline
                      maxLength={SMS_LENGTH}
                      value={form[field]}
                      onChange={onInput}
                      error={errors[field]}
                      hint={`${form[field].length} of ${SMS_LENGTH} characters (one SMS)`}
                    />
                  ) : (
                    <div>
                      <p className="row-list__title">{label}</p>
                      <p className="muted">{form[field]}</p>
                      {errors[field] && <p className="field__error">{errors[field]}</p>}
                    </div>
                  )}
                  {editing !== field && (
                    <button
                      type="button"
                      className="icon-button"
                      aria-label={`Edit the ${label} message`}
                      onClick={() => setEditing(field)}
                    >
                      <PencilIcon />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </section>
        </div>

        <div className="settings-grid__side">
          <section className="card" aria-labelledby="appearance-title">
            <h2 id="appearance-title" className="card__title">
              Appearance
            </h2>
            <div className="row-list__item">
              <span>Theme</span>
              <ThemeToggle />
            </div>
            <p className="muted">
              Light and dark themes are available on web and app. Your choice is saved on your
              account straight away.
            </p>
          </section>

          <section className="card" aria-labelledby="valleys-title">
            <h2 id="valleys-title" className="card__title">
              Valleys
            </h2>
            <ul className="row-list">
              {valleys.map((valley) => (
                <li key={valley.id} className="row-list__item">
                  <div>
                    <p className="row-list__title">{valley.name} valley</p>
                    <p className="muted">
                      {valley.district} · {valley.village_count} villages
                    </p>
                  </div>
                  <Switch
                    label={`${valley.name} valley active`}
                    checked={form.active_valleys.includes(valley.id)}
                    onChange={(on) => toggleValley(valley.id, on)}
                    onText="Active"
                    offText="Off"
                  />
                </li>
              ))}
            </ul>
          </section>

          <section className="card" aria-labelledby="channels-title">
            <h2 id="channels-title" className="card__title">
              Alert channels
            </h2>
            <ul className="row-list">
              {CHANNELS.map(({ field, label, detail }) => (
                <li key={field} className="row-list__item">
                  <div>
                    <p className="row-list__title">{label}</p>
                    <p className="muted">{detail}</p>
                  </div>
                  <Switch label={label} checked={form[field]} onChange={(on) => set(field, on)} />
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </form>
  )
}
