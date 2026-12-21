import { useId } from 'react'
import PropTypes from 'prop-types'

import FieldMessage from './FieldMessage'

/** Label + input (or textarea) + hint/error, wired up for screen readers. */
export default function TextField({ label, error, hint, multiline = false, ...inputProps }) {
  const id = useId()
  const messageId = `${id}-message`
  const Input = multiline ? 'textarea' : 'input'

  return (
    <div className="field">
      <label className="field__label" htmlFor={id}>
        {label}
      </label>
      <Input
        id={id}
        className="field__input"
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={error || hint ? messageId : undefined}
        {...inputProps}
      />
      <FieldMessage id={messageId} error={error} hint={hint} />
    </div>
  )
}

TextField.propTypes = {
  label: PropTypes.string.isRequired,
  error: PropTypes.string,
  hint: PropTypes.string,
  multiline: PropTypes.bool,
}
