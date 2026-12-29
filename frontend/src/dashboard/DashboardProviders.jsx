import PropTypes from 'prop-types'
import { useCallback, useEffect, useMemo, useState } from 'react'

import {
  getNotifications,
  getValleys,
  markAllNotificationsRead,
  markNotificationRead,
} from '../api/dashboard'
import { NotificationsContext, ValleyContext } from './context'

const VALLEY_KEY = 'cryonix-valley'
const REFRESH_MS = 60_000 // the bell checks for new notifications every minute

function readSavedValley() {
  try {
    return Number(window.localStorage.getItem(VALLEY_KEY)) || null
  } catch {
    return null
  }
}

function ValleyProvider({ children }) {
  const [valleys, setValleys] = useState([])
  const [chosenId, setChosenId] = useState(readSavedValley)

  const reloadValleys = useCallback(
    () =>
      getValleys()
        .then(setValleys)
        .catch(() => {
          // Keep the list that is shown
        }),
    [],
  )
  useEffect(() => {
    reloadValleys()
  }, [reloadValleys])

  const active = useMemo(() => valleys.filter((valley) => valley.is_pilot), [valleys])
  const valley = active.find((item) => item.id === chosenId) ?? active[0] ?? null

  const chooseValley = useCallback((id) => {
    setChosenId(id)
    try {
      window.localStorage.setItem(VALLEY_KEY, String(id))
    } catch {
      // Remembered for this visit only
    }
  }, [])

  const value = useMemo(
    () => ({ valleys, active, valley, chooseValley, reloadValleys }),
    [valleys, active, valley, chooseValley, reloadValleys],
  )
  return <ValleyContext.Provider value={value}>{children}</ValleyContext.Provider>
}

ValleyProvider.propTypes = { children: PropTypes.node.isRequired }

function NotificationsProvider({ children }) {
  const [items, setItems] = useState([])
  const [unread, setUnread] = useState(0)
  const [waiting, setWaiting] = useState({}) // work that waits, by menu item: { review: 2 }
  const [loaded, setLoaded] = useState(false)

  const refresh = useCallback(
    () =>
      getNotifications()
        .then((body) => {
          setItems(body.results)
          setUnread(body.unread)
          setWaiting(body.waiting)
        })
        .catch(() => {
          // Keep what is shown; the next check tries again
        })
        .finally(() => setLoaded(true)),
    [],
  )

  useEffect(() => {
    refresh()
    const timer = window.setInterval(refresh, REFRESH_MS)
    return () => window.clearInterval(timer)
  }, [refresh])

  const markRead = useCallback(
    async (id) => {
      await markNotificationRead(id)
      await refresh()
    },
    [refresh],
  )

  const markAllRead = useCallback(async () => {
    await markAllNotificationsRead()
    await refresh()
  }, [refresh])

  const value = useMemo(
    () => ({ items, unread, waiting, loaded, refresh, markRead, markAllRead }),
    [items, unread, waiting, loaded, refresh, markRead, markAllRead],
  )
  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>
}

NotificationsProvider.propTypes = { children: PropTypes.node.isRequired }

export default function DashboardProviders({ children }) {
  return (
    <ValleyProvider>
      <NotificationsProvider>{children}</NotificationsProvider>
    </ValleyProvider>
  )
}

DashboardProviders.propTypes = { children: PropTypes.node.isRequired }
