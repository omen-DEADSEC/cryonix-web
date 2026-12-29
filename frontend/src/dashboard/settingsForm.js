// Values of the Settings page (DR-05), without the page itself.

export const NUMBER_FIELDS = [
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

// An empty field stays empty: Number(null) and Number('') are 0, and a rain limit of 0 mm would
// turn every lake to Watch on a dry day.
const toNumber = (value) => (value === '' || value == null ? null : Number(value))

/** The form keeps numbers as text while typing; they are sent as numbers. */
export function toPayload(form) {
  const payload = { ...form }
  NUMBER_FIELDS.forEach((field) => {
    payload[field] = toNumber(form[field])
  })
  delete payload.updated_at
  return payload
}
