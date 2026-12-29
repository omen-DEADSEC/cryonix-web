import { useCallback, useEffect, useMemo, useState } from 'react'
import PropTypes from 'prop-types'

import * as accounts from '../api/accounts'
import { SIGNED_OUT_EVENT } from '../api/client'
import { useTheme } from '../theme/useTheme'
import { AuthContext } from './context'
import { clearToken, readToken, saveToken } from './tokenStorage'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // The user chose "Sign out": the next sign-in starts at the home page, not at the page left
  const [hasLeft, setHasLeft] = useState(false)
  // While a saved token is checked the app waits, so protected pages do not flash the sign-in page.
  const [checking, setChecking] = useState(() => Boolean(readToken()))
  const { setTheme } = useTheme()

  // DR-06: a theme saved on the account wins over this browser's last choice
  const savedTheme = user?.theme
  useEffect(() => {
    if (savedTheme) setTheme(savedTheme)
  }, [savedTheme, setTheme])

  useEffect(() => {
    if (!readToken()) return
    accounts
      .getMe()
      .then(setUser)
      .catch(() => {
        // An ended sign-in is removed by the API client; after a network problem the token
        // stays, so a reload signs the user in again
      })
      .finally(() => setChecking(false))
  }, [])

  // The server ended the sign-in while a page was open: back to the sign-in page
  useEffect(() => {
    const onSignedOut = () => setUser(null)
    window.addEventListener(SIGNED_OUT_EVENT, onSignedOut)
    return () => window.removeEventListener(SIGNED_OUT_EVENT, onSignedOut)
  }, [])

  const signIn = useCallback(async (email, password, keepSignedIn) => {
    const { token, user: signedIn } = await accounts.signIn(email, password)
    saveToken(token, keepSignedIn)
    setHasLeft(false)
    setUser(signedIn)
  }, [])

  const signOut = useCallback(async () => {
    try {
      await accounts.signOut()
    } finally {
      clearToken()
      setHasLeft(true)
      setUser(null)
    }
  }, [])

  // Pages that change the account (theme, email choice) hand back the updated user
  const updateUser = useCallback((changed) => setUser(changed), [])

  const value = useMemo(
    () => ({ user, checking, hasLeft, signIn, signOut, updateUser }),
    [user, checking, hasLeft, signIn, signOut, updateUser],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

AuthProvider.propTypes = {
  children: PropTypes.node.isRequired,
}
