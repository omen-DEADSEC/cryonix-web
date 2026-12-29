import { useContext, useEffect, useState } from 'react'

import { readApiError } from '../api/client'

import { NotificationsContext, ValleyContext } from './context'

export function useValley() {
  const context = useContext(ValleyContext)
  if (!context) throw new Error('useValley must be used inside <DashboardProviders>')
  return context
}

/** The page of one lake or node: the valley in the top bar follows the item that is opened. */
export function useValleyOf(item) {
  const { active, chooseValley } = useValley()
  const id = active.find((valley) => valley.name === item?.valley)?.id

  useEffect(() => {
    if (id) chooseValley(id)
  }, [id, chooseValley])
}

export function useNotifications() {
  const context = useContext(NotificationsContext)
  if (!context) throw new Error('useNotifications must be used inside <DashboardProviders>')
  return context
}

/**
 * Form values, busy flag, field errors and a message for a dialog form that sends to the server.
 * `send(form)` returns a promise; on success `onDone` gets its answer.
 */
export function useDialogForm(initial, send, onDone) {
  const [form, setForm] = useState(initial)
  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)

  const setField = (name, value) => {
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: undefined }))
  }
  const update = (event) => setField(event.target.name, event.target.value)

  const submit = async (event) => {
    event?.preventDefault()
    setBusy(true)
    setMessage(null)
    try {
      const answer = await send(form)
      setErrors({})
      onDone(answer)
    } catch (failure) {
      const { message: text, fields } = readApiError(failure)
      setErrors(fields)
      setMessage(text)
    } finally {
      setBusy(false)
    }
  }

  return { form, setField, update, busy, errors, message, submit }
}

/**
 * One lake or node by its code: `load(code)` again when the code changes. `what` names it in
 * the "not found" message.
 */
export function useItem(load, code, what) {
  const [item, setItem] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    load(code)
      .then(setItem)
      .catch((failure) =>
        setError(
          failure.response?.status === 404
            ? `${what} ${code} was not found.`
            : readApiError(failure).message,
        ),
      )
  }, [code, load, what])

  return { item, error }
}

/**
 * Loads `fetcher(valleyId)` for the valley chosen in the top bar, again when it changes.
 * With `everyValley` it loads `fetcher('all')`: every valley the user may see.
 * Returns the answer's `results` (null while loading) and an error message.
 */
export function useValleyData(fetcher, everyValley = false) {
  const { valley } = useValley()
  const [state, setState] = useState({ key: null, results: null, error: null })
  const chosen = everyValley ? 'all' : valley?.id
  const valleyId = valley ? chosen : null

  useEffect(() => {
    if (valleyId == null) return undefined
    let current = true
    fetcher(valleyId)
      .then((body) => current && setState({ key: valleyId, results: body.results, error: null }))
      .catch(
        (failure) =>
          current &&
          setState({ key: valleyId, results: null, error: readApiError(failure).message }),
      )
    return () => {
      current = false
    }
  }, [fetcher, valleyId])

  // Answers for an older valley are not shown while the new one loads
  const fresh = state.key === valleyId
  return { valley, results: fresh ? state.results : null, error: fresh ? state.error : null }
}
