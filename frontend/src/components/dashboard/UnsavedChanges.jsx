import PropTypes from 'prop-types'
import { useEffect } from 'react'
import { useBlocker } from 'react-router-dom'

import Button from '../Button'
import Dialog from './Dialog'

/** While a form has changes that are not saved: says so, and asks before the page is left. */
export default function UnsavedChanges({ when }) {
  // The guard of the dashboard may still send a signed-out user to the sign-in page
  const blocker = useBlocker(({ nextLocation }) => when && nextLocation.pathname !== '/sign-in')

  // Closing the tab or loading the page again: the browser asks in its own words
  useEffect(() => {
    if (!when) return undefined
    const ask = (event) => event.preventDefault()
    window.addEventListener('beforeunload', ask)
    return () => window.removeEventListener('beforeunload', ask)
  }, [when])

  return (
    <>
      {when && <span className="unsaved">Not saved yet</span>}
      {blocker.state === 'blocked' && (
        <Dialog title="Leave without saving?" onClose={blocker.reset}>
          <div className="dialog__form">
            <p className="muted">Your changes are not saved. If you leave, they are lost.</p>
            <div className="dialog__actions">
              <Button variant="secondary" onClick={blocker.proceed}>
                Leave without saving
              </Button>
              <Button onClick={blocker.reset}>Stay on this page</Button>
            </div>
          </div>
        </Dialog>
      )}
    </>
  )
}

UnsavedChanges.propTypes = { when: PropTypes.bool.isRequired }
