import PropTypes from 'prop-types'

import { approveAccountRequest, rejectAccountRequest } from '../../../api/admin'
import { useDialogForm } from '../../../dashboard/hooks'
import Alert from '../../Alert'
import TextField from '../../TextField'
import Dialog from '../Dialog'
import DialogButtons from './DialogButtons'
import RoleFields from './RoleFields'
import { organisationShape, organisationValue, requestShape } from './shapes'

function RequestSummary({ request }) {
  return (
    <dl className="facts">
      <div>
        <dt>Email</dt>
        <dd>{request.email}</dd>
      </div>
      <div>
        <dt>Organisation (as written)</dt>
        <dd>{request.organisation}</dd>
      </div>
      <div>
        <dt>Reason</dt>
        <dd>{request.reason}</dd>
      </div>
    </dl>
  )
}

RequestSummary.propTypes = { request: requestShape.isRequired }

/** AC-06: approve with a role (and organisation); the person gets a set-up email. */
export function ApproveDialog({ request, organisations, onClose, onSaved }) {
  // Preselect the organisation whose name matches what the person wrote, if any
  const guess = organisations.find(
    (organisation) => organisation.name.toLowerCase() === request.organisation.toLowerCase(),
  )
  const { form, update, busy, errors, message, submit } = useDialogForm(
    { role: 'staff', organisation: guess?.id ?? '' },
    (values) =>
      approveAccountRequest(request.id, {
        role: values.role,
        organisation: organisationValue(values.organisation),
      }),
    onSaved,
  )

  return (
    <Dialog title={`Approve ${request.full_name}`} onClose={onClose}>
      <form className="dialog__form" onSubmit={submit} noValidate>
        <RequestSummary request={request} />
        <Alert kind="error">{message}</Alert>
        <RoleFields form={form} organisations={organisations} errors={errors} onChange={update} />
        <p className="field__hint">
          An email with a link to choose a password is sent. The link works once, for 24 hours.
        </p>
        <DialogButtons busy={busy} label="Approve" busyLabel="Approving…" onClose={onClose} />
      </form>
    </Dialog>
  )
}

ApproveDialog.propTypes = {
  request: requestShape.isRequired,
  organisations: PropTypes.arrayOf(organisationShape).isRequired,
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
}

/** AC-06: reject with a reason, which is kept with the request. */
export function RejectDialog({ request, onClose, onSaved }) {
  const { form, update, busy, errors, message, submit } = useDialogForm(
    { reason: '' },
    (values) => rejectAccountRequest(request.id, values.reason),
    onSaved,
  )

  return (
    <Dialog title={`Reject ${request.full_name}`} onClose={onClose}>
      <form className="dialog__form" onSubmit={submit} noValidate>
        <RequestSummary request={request} />
        <Alert kind="error">{message}</Alert>
        <TextField
          label="Reason"
          name="reason"
          multiline
          rows={3}
          maxLength={500}
          value={form.reason}
          error={errors.reason}
          hint="Kept with the request so other administrators can see why."
          onChange={update}
        />
        <DialogButtons busy={busy} label="Reject" busyLabel="Rejecting…" onClose={onClose} />
      </form>
    </Dialog>
  )
}

RejectDialog.propTypes = {
  request: requestShape.isRequired,
  onClose: PropTypes.func.isRequired,
  onSaved: PropTypes.func.isRequired,
}
