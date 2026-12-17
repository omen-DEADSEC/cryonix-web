import { useContext, useState } from 'react'

import { readApiError } from '../api/client'

import { NotificationsContext, ValleyContext } from './context'

export function useValley() {
  const context = useContext(ValleyContext)
  if (!context) throw new Error('useValley must be used inside <DashboardProviders>')
  return context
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
