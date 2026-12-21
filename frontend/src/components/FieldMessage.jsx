import PropTypes from 'prop-types'

/** The error (or else the hint) under a form field, linked by id for screen readers. */
export default function FieldMessage({ id, error, hint }) {
  if (error) {
    return (
      <span id={id} className="field__error">
        {error}
      </span>
    )
  }
  if (!hint) return null
  return (
    <span id={id} className="field__hint">
      {hint}
    </span>
  )
}

FieldMessage.propTypes = {
  id: PropTypes.string.isRequired,
  error: PropTypes.string,
  hint: PropTypes.string,
}
