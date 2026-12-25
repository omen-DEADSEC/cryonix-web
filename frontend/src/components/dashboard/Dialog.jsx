import PropTypes from 'prop-types'
import { useLayoutEffect, useRef } from 'react'

import { CloseIcon } from '../icons'

// Modal dialog on the native <dialog> element: focus is kept inside, Escape closes it.
// It opens before the content starts, so a map inside knows its size. `wide` is for a map.
export default function Dialog({ title, onClose, wide = false, children }) {
  const dialog = useRef(null)

  useLayoutEffect(() => {
    const element = dialog.current
    element?.showModal?.()
    return () => element?.close?.()
  }, [])

  return (
    <dialog
      ref={dialog}
      className={`dialog ${wide ? 'dialog--wide' : ''}`}
      aria-labelledby="dialog-title"
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
    >
      <div className="dialog__header">
        <h2 id="dialog-title" className="dialog__title">
          {title}
        </h2>
        <button type="button" className="icon-button" aria-label="Close" onClick={onClose}>
          <CloseIcon />
        </button>
      </div>
      {children}
    </dialog>
  )
}

Dialog.propTypes = {
  title: PropTypes.string.isRequired,
  onClose: PropTypes.func.isRequired,
  wide: PropTypes.bool,
  children: PropTypes.node.isRequired,
}
