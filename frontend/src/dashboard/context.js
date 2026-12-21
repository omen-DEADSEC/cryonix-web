import { createContext } from 'react'

// Valley chosen in the top bar; reports start with it (DR-03)
export const ValleyContext = createContext(null)
// The signed-in user's notifications, shared by the bell and the Profile page (DR-04)
export const NotificationsContext = createContext(null)
