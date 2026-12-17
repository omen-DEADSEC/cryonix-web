import { useContext } from 'react'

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
