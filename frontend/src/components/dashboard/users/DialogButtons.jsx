import PropTypes from 'prop-types'

import Button from '../../Button'

// Cancel + submit at the bottom of the user, request and organisation dialogs.
export default function DialogButtons({ busy, label, busyLabel, onClose }) {
  return (
    <div className="dialog__actions">
      <Button variant="secondary" onClick={onClose}>
        Cancel
      </Button>
      <Button type="submit" busy={busy}>
        {busy ? busyLabel : label}
      </Button>
    </div>
  )
}

DialogButtons.propTypes = {
  busy: PropTypes.bool.isRequired,
  label: PropTypes.string.isRequired,
  busyLabel: PropTypes.string.isRequired,
  onClose: PropTypes.func.isRequired,
}
