import PropTypes from 'prop-types'

import { sendReview } from '../../api/dashboard'
import { areaKm2, dayText, LEVEL_LABELS, whenText } from '../../dashboard/format'
import { useDialogForm } from '../../dashboard/hooks'
import Alert from '../Alert'
import Button from '../Button'
import TextField from '../TextField'

import Dialog from './Dialog'
import { Credit, LakeOutline, OutlineKey } from './LakeImages'

const NOTE_LENGTH = 500

function areaText(flag) {
  if (flag.area_from_ha == null) return null
  return `${areaKm2(flag.area_from_ha)} → ${areaKm2(flag.area_to_ha)} km²`
}

function ReviewFacts({ flag }) {
  const rows = [
    ['Why flagged', flag.reason_name],
    ['Dates compared', `${dayText(flag.compared_from)} and ${dayText(flag.compared_to)}`],
    ['Area', areaText(flag)],
    ['Level now', LEVEL_LABELS[flag.level]],
    ['Suggested level', LEVEL_LABELS[flag.suggested_level]],
  ].filter(([, value]) => value)
  return (
    <dl className="fact-rows">
      {rows.map(([name, value]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  )
}

// LM-07 (FC-31): the review screen. Image, outline and model confidence, then the officer's
// decision with a note. `decision` is the button that was pressed in the queue.
export default function ReviewDialog({ flag, decision, onClose, onDone }) {
  const { form, update, busy, errors, message, submit } = useDialogForm(
    { note: '' },
    ({ note }) => sendReview(flag.id, decision, note),
    onDone,
  )
  const confirms = decision === 'confirm'
  const { image } = flag
  const button = confirms
    ? `Confirm ${LEVEL_LABELS[flag.suggested_level]}`
    : `Reject and keep ${LEVEL_LABELS[flag.level]}`

  return (
    <Dialog
      title={`${confirms ? 'Confirm' : 'Reject'} ${flag.lake} · ${flag.lake_name}`}
      onClose={onClose}
      wide
    >
      <form className="dialog__form" onSubmit={submit} noValidate>
        <div className="review">
          <div className="review__image">
            <LakeOutline image={image} view="satellite" />
            <p className="muted">
              {image.sensor_name}, {whenText(image.acquired_at)}
            </p>
            <OutlineKey image={image} needsReview={flag.needs_review} />
            <Credit view="satellite" isSample={flag.is_sample} />
          </div>
          <div className="review__facts">
            <ReviewFacts flag={flag} />
            <p>{flag.text}</p>
            <TextField
              label="Note (your reason)"
              name="note"
              multiline
              rows={4}
              maxLength={NOTE_LENGTH}
              value={form.note}
              error={errors.note}
              hint="Saved with your name and the time."
              onChange={update}
            />
          </div>
        </div>
        <Alert kind="error">{message}</Alert>
        <div className="dialog__actions">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" busy={busy}>
            {busy ? 'Saving…' : button}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}

const flagShape = PropTypes.shape({
  id: PropTypes.number.isRequired,
  lake: PropTypes.string.isRequired,
  lake_name: PropTypes.string.isRequired,
  level: PropTypes.string.isRequired,
  suggested_level: PropTypes.string.isRequired,
  reason_name: PropTypes.string.isRequired,
  text: PropTypes.string.isRequired,
  compared_from: PropTypes.string.isRequired,
  compared_to: PropTypes.string.isRequired,
  area_from_ha: PropTypes.number,
  area_to_ha: PropTypes.number,
  needs_review: PropTypes.bool.isRequired,
  image: PropTypes.object.isRequired,
  is_sample: PropTypes.bool.isRequired,
})

ReviewFacts.propTypes = { flag: flagShape.isRequired }

ReviewDialog.propTypes = {
  flag: flagShape.isRequired,
  decision: PropTypes.oneOf(['confirm', 'reject']).isRequired,
  onClose: PropTypes.func.isRequired,
  onDone: PropTypes.func.isRequired,
}
