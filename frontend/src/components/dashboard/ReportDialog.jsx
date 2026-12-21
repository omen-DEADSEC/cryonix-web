import PropTypes from 'prop-types'
import { useId, useState } from 'react'

import { readApiError } from '../../api/client'
import { downloadReport } from '../../api/dashboard'
import { useValley } from '../../dashboard/hooks'
import { readBlobError, saveDownload } from '../../utils/download'
import Alert from '../Alert'
import Button from '../Button'
import TextField from '../TextField'
import Dialog from './Dialog'

const DAY_MS = 24 * 60 * 60 * 1000
const isoDate = (date) => date.toISOString().slice(0, 10)

// Choices for one report (DR-03): valley, date range and PDF or CSV.
export default function ReportDialog({ report, onClose }) {
  const { valleys, valley } = useValley()
  const [form, setForm] = useState(() => ({
    valley: valley?.id ?? '',
    start: isoDate(new Date(Date.now() - 30 * DAY_MS)),
    end: isoDate(new Date()),
    file_type: 'pdf',
  }))
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
  const [busy, setBusy] = useState(false)
  const valleyId = useId()

  const update = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: undefined }))
  }

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    try {
      const response = await downloadReport(report.key, form)
      saveDownload(response, `cryonix-${report.key}.${form.file_type}`)
      onClose()
    } catch (failure) {
      const { message: text, fields } = readApiError(await readBlobError(failure))
      setErrors(fields)
      setMessage(text)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog title={report.title} onClose={onClose}>
      <form className="dialog__form" onSubmit={submit} noValidate>
        <p className="muted">{report.description}</p>
        <Alert kind="error">{message}</Alert>
        <div className="field">
          <label className="field__label" htmlFor={valleyId}>
            Valley
          </label>
          <select
            id={valleyId}
            name="valley"
            className="field__input"
            value={form.valley}
            onChange={update}
          >
            {valleys.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name} · {item.district}
              </option>
            ))}
          </select>
          {errors.valley && <span className="field__error">{errors.valley}</span>}
        </div>
        <div className="form-row">
          <TextField
            label="From"
            name="start"
            type="date"
            value={form.start}
            onChange={update}
            error={errors.start}
          />
          <TextField
            label="To"
            name="end"
            type="date"
            value={form.end}
            onChange={update}
            error={errors.end}
          />
        </div>
        {!report.uses_dates && (
          <p className="field__hint">
            This report shows the current plan; the dates are printed on it.
          </p>
        )}
        <fieldset className="choice-group">
          <legend className="field__label">File type</legend>
          {['pdf', 'csv'].map((type) => (
            <label key={type} className="choice">
              <input
                type="radio"
                name="file_type"
                value={type}
                checked={form.file_type === type}
                onChange={update}
              />
              {type.toUpperCase()}
            </label>
          ))}
        </fieldset>
        <div className="dialog__actions">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" busy={busy}>
            {busy ? 'Preparing…' : 'Download'}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}

ReportDialog.propTypes = {
  report: PropTypes.shape({
    key: PropTypes.string.isRequired,
    title: PropTypes.string.isRequired,
    description: PropTypes.string.isRequired,
    uses_dates: PropTypes.bool.isRequired,
  }).isRequired,
  onClose: PropTypes.func.isRequired,
}
