import PropTypes from 'prop-types'

import { changePassword, saveProfile } from '../../../api/dashboard'
import { useDialogForm } from '../../../dashboard/hooks'
import Alert from '../../Alert'
import TextField from '../../TextField'
import Dialog from '../Dialog'
import DialogButtons from '../users/DialogButtons'

/** AC-11: change your name and phone number. */
export function EditProfileDialog({ user, onClose, onSaved }) {
  const { form, update, busy, errors, message, submit } = useDialogForm(
    { full_name: user.full_name ?? '', phone: user.phone ?? '' },
    saveProfile,
    onSaved,
  )

  return (
    <Dialog title="Edit profile" onClose={onClose}>
      <form className="dialog__form" onSubmit={submit} noValidate>
        <Alert kind="error">{message}</Alert>
        <TextField
          label="Name"
          name="full_name"
          autoComplete="name"
          maxLength={150}
          value={form.full_name}
          error={errors.full_name}
          onChange={update}
        />
        <TextField
          label="Mobile number (optional)"
          name="phone"
          type="tel"
          autoComplete="tel"
          placeholder="03001234567"
          value={form.phone}
          error={errors.phone}
          hint="A Pakistani mobile number. Leave it empty to remove it."
          onChange={update}
        />
        <p className="field__hint">
          Your email and role are set by an administrator: {user.email}.
        </p>
        <DialogButtons busy={busy} label="Save" busyLabel="Saving…" onClose={onClose} />
      </form>
    </Dialog>
  )
}

EditProfileDialog.propTypes = {
  user: PropTypes.shape({
    full_name: PropTypes.string,
    phone: PropTypes.string,
    email: PropTypes.string.isRequired,
  }).isRequired,
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
}

/** AC-11: change the password while signed in; the current password is asked first. */
export function ChangePasswordDialog({ onClose, onSaved }) {
  const { form, update, busy, errors, message, submit } = useDialogForm(
    { current_password: '', new_password: '', repeat: '' },
    (values) => {
      if (values.new_password !== values.repeat) {
        // Checked here so the server is not asked; shaped like a server answer so the form
        // shows it under the "Repeat new password" field
        const mismatch = new Error('The two passwords are not the same.')
        mismatch.response = { status: 400, data: { repeat: [mismatch.message] } }
        return Promise.reject(mismatch)
      }
      return changePassword(values.current_password, values.new_password)
    },
    onSaved,
  )

  return (
    <Dialog title="Change password" onClose={onClose}>
      <form className="dialog__form" onSubmit={submit} noValidate>
        <Alert kind="error">{message}</Alert>
        <TextField
          label="Current password"
          name="current_password"
          type="password"
          autoComplete="current-password"
          value={form.current_password}
          error={errors.current_password}
          onChange={update}
        />
        <TextField
          label="New password"
          name="new_password"
          type="password"
          autoComplete="new-password"
          value={form.new_password}
          error={errors.new_password}
          hint="At least 8 characters. Avoid common words and your name."
          onChange={update}
        />
        <TextField
          label="Repeat new password"
          name="repeat"
          type="password"
          autoComplete="new-password"
          value={form.repeat}
          error={errors.repeat}
          onChange={update}
        />
        <DialogButtons busy={busy} label="Change password" busyLabel="Saving…" onClose={onClose} />
      </form>
    </Dialog>
  )
}

ChangePasswordDialog.propTypes = {
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
}
