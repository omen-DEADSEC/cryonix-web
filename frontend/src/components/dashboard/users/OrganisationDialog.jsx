import PropTypes from 'prop-types'
import { useEffect, useState } from 'react'

import { addOrganisation, changeOrganisation } from '../../../api/admin'
import { getValleys } from '../../../api/dashboard'
import { useDialogForm } from '../../../dashboard/hooks'
import Alert from '../../Alert'
import SelectField from '../../SelectField'
import TextField from '../../TextField'
import Dialog from '../Dialog'
import Switch from '../Switch'
import DialogButtons from './DialogButtons'

const KINDS = [
  { value: 'authority', label: 'Authority' },
  { value: 'partner', label: 'Partner organisation' },
  { value: 'system', label: 'System administration' },
]

/** AC-08: name, type, one or more valleys, and whether the organisation may send alerts. */
export default function OrganisationDialog({ organisation, onClose, onSaved }) {
  const [valleys, setValleys] = useState([])
  const { form, setField, update, busy, errors, message, submit } = useDialogForm(
    {
      name: organisation?.name ?? '',
      kind: organisation?.kind ?? 'partner',
      valleys: organisation?.valleys ?? [],
      can_send_alerts: organisation?.can_send_alerts ?? false,
    },
    (values) =>
      organisation ? changeOrganisation(organisation.id, values) : addOrganisation(values),
    onSaved,
  )

  // Administrators see every valley in the list
  useEffect(() => {
    getValleys()
      .then(setValleys)
      .catch(() => setValleys([]))
  }, [])

  const toggleValley = (id) =>
    setField(
      'valleys',
      form.valleys.includes(id)
        ? form.valleys.filter((valley) => valley !== id)
        : [...form.valleys, id],
    )

  return (
    <Dialog
      title={organisation ? `Edit ${organisation.name}` : 'Add organisation'}
      onClose={onClose}
    >
      <form className="dialog__form" onSubmit={submit} noValidate>
        <Alert kind="error">{message}</Alert>
        <TextField
          label="Name"
          name="name"
          maxLength={200}
          value={form.name}
          error={errors.name}
          onChange={update}
        />
        <SelectField
          label="Type"
          name="kind"
          value={form.kind}
          options={KINDS}
          error={errors.kind}
          onChange={update}
        />
        <fieldset className="choice-group">
          <legend className="field__label">Valleys visible</legend>
          {valleys.map((valley) => (
            <label key={valley.id} className="choice">
              <input
                type="checkbox"
                checked={form.valleys.includes(valley.id)}
                onChange={() => toggleValley(valley.id)}
              />
              {valley.name} · {valley.district}
            </label>
          ))}
          {errors.valleys && <span className="field__error">{errors.valleys}</span>}
        </fieldset>
        <div className="switch-row">
          <div>
            <p className="switch-row__title">Can send alerts</p>
            <p className="field__hint">Only authorities usually send alerts to communities.</p>
          </div>
          <Switch
            label="Can send alerts"
            checked={form.can_send_alerts}
            onText="Yes"
            offText="No"
            onChange={(checked) => setField('can_send_alerts', checked)}
          />
        </div>
        <DialogButtons busy={busy} label="Save" busyLabel="Saving…" onClose={onClose} />
      </form>
    </Dialog>
  )
}

OrganisationDialog.propTypes = {
  organisation: PropTypes.shape({
    id: PropTypes.number.isRequired,
    name: PropTypes.string.isRequired,
    kind: PropTypes.string.isRequired,
    valleys: PropTypes.arrayOf(PropTypes.number).isRequired,
    can_send_alerts: PropTypes.bool.isRequired,
  }),
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
}
