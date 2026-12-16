import { useCallback, useEffect, useMemo, useState } from 'react'
import PropTypes from 'prop-types'

import * as accounts from '../api/accounts'
import { AuthContext } from './context'
import { clearToken, readToken, saveToken } from './tokenStorage'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // While a saved token is checked the app waits, so protected pages do not flash the sign-in page.
  const [checking, setChecking] = useState(() => Boolean(readToken()))

  useEffect(() => {
    if (!readToken()) return
    accounts
      .getMe()
      .then(setUser)
      .catch(() => clearToken())
      .finally(() => setChecking(false))
  }, [])

  const signIn = useCallback(async (email, password, keepSignedIn) => {
    const { token, user: signedIn } = await accounts.signIn(email, password)
    saveToken(token, keepSignedIn)
    setUser(signedIn)
    return signedIn
  }, [])

  const signOut = useCallback(async () => {
    try {
      await accounts.signOut()
    } finally {
      clearToken()
      setUser(null)
    }
  }, [])

  const value = useMemo(
    () => ({ user, checking, signIn, signOut }),
    [user, checking, signIn, signOut],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

AuthProvider.propTypes = {
  children: PropTypes.node.isRequired,
}
