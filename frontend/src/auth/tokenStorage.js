// Where the sign-in token is kept (AC-04 "Keep me signed in"):
// ticked -> localStorage (stays after the browser closes); not ticked -> sessionStorage.
const KEY = 'cryonix-token'

function safely(action) {
  try {
    return action()
  } catch {
    return null
  }
}

export function readToken() {
  return safely(() => window.localStorage.getItem(KEY) ?? window.sessionStorage.getItem(KEY))
}

export function saveToken(token, keepSignedIn) {
  clearToken()
  const storage = keepSignedIn ? window.localStorage : window.sessionStorage
  safely(() => storage.setItem(KEY, token))
}

/** A new token in the place of the old one (after a password change). */
export function replaceToken(token) {
  const kept = safely(() => window.localStorage.getItem(KEY)) !== null
  saveToken(token, kept)
}

export function clearToken() {
  safely(() => window.localStorage.removeItem(KEY))
  safely(() => window.sessionStorage.removeItem(KEY))
}
