import PropTypes from 'prop-types'

import { changeUser, inviteUser } from '../../../api/admin'
import { useDialogForm } from '../../../dashboard/hooks'
import Alert from '../../Alert'
import TextField from '../../TextField'
import Dialog from '../Dialog'
import Switch from '../Switch'
import DialogButtons from './DialogButtons'
import RoleFields from './RoleFields'
import { organisationShape, organisationValue, userShape } from './shapes'

/** AC-07: change a user's role or organisation, or switch the account off. */
export function EditUserDialog({ user, isSelf, organisations, onClose, onSaved }) {
  const { form, setField, update, busy, errors, message, submit } = useDialogForm(
    { role: user.role, organisation: user.organisation ?? '', is_active: user.status !== 'off' },
    (values) =>
      changeUser(user.id, { ...values, organisation: organisationValue(values.organisation) }),
    onSaved,
  )

  return (
    <Dialog title={`Edit ${user.full_name || user.email}`} onClose={onClose}>
      <form className="dialog__form" onSubmit={submit} noValidate>
        <p className="muted">{user.email}</p>
        <Alert kind="error">{message}</Alert>
        <RoleFields
          form={form}
          organisations={organisations}
          errors={errors}
          onChange={update}
          locked={isSelf}
          roleHint={
            isSelf ? 'You cannot change your own role.' : 'Takes effect at the next sign-in.'
          }
        />
        <div className="switch-row">
          <div>
            <p className="switch-row__title">Account on</p>
            <p className="field__hint">
              A switched-off account cannot sign in. Its past actions stay in the audit log.
            </p>
          </div>
          <Switch
            label="Account on"
            checked={form.is_active}
            disabled={isSelf}
            onChange={(checked) => setField('is_active', checked)}
          />
        </div>
        {errors.is_active && <p className="field__error">{errors.is_active}</p>}
        <DialogButtons busy={busy} label="Save" busyLabel="Saving…" onClose={onClose} />
      </form>
    </Dialog>
  )
}

EditUserDialog.propTypes = {
  user: userShape.isRequired,
  isSelf: PropTypes.bool.isRequired,
  organisations: PropTypes.arrayOf(organisationShape).isRequired,
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
}

/** AC-06: create an account directly; the person gets an email to choose a password. */
export function InviteDialog({ organisations, onClose, onSaved }) {
  const { form, update, busy, errors, message, submit } = useDialogForm(
    { full_name: '', email: '', role: 'staff', organisation: '' },
    (values) => inviteUser({ ...values, organisation: organisationValue(values.organisation) }),
    onSaved,
  )

  return (
    <Dialog title="Invite user" onClose={onClose}>
      <form className="dialog__form" onSubmit={submit} noValidate>
        <p className="muted">
          The person gets an email with a link to choose a password. The link works once, for 24
          hours.
        </p>
        <Alert kind="error">{message}</Alert>
        <TextField
          label="Full name"
          name="full_name"
          autoComplete="off"
          value={form.full_name}
          error={errors.full_name}
          onChange={update}
        />
        <TextField
          label="Official email"
          name="email"
          type="email"
          autoComplete="off"
          value={form.email}
          error={errors.email}
          onChange={update}
        />
        <RoleFields form={form} organisations={organisations} errors={errors} onChange={update} />
        <DialogButtons busy={busy} label="Send invitation" busyLabel="Sending…" onClose={onClose} />
      </form>
    </Dialog>
  )
}

InviteDialog.propTypes = {
  organisations: PropTypes.arrayOf(organisationShape).isRequired,
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
}
