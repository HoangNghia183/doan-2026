/**
 * Anonymous session persistence for widget: guestId, conversationId.
 * Uses localStorage with a prefix to avoid collisions with host.
 */

const PREFIX = 'chat_widget_'
export const GUEST_ID_KEY = PREFIX + 'guest_id'
export const CONVERSATION_KEY = PREFIX + 'conversation_id'

function scopedKey(key, scope) {
  return scope ? key + ':' + scope : key
}

export function getGuestId(scope) {
  if (typeof localStorage === 'undefined') return null
  return localStorage.getItem(scopedKey(GUEST_ID_KEY, scope))
}

export function setGuestId(id, scope) {
  if (typeof localStorage === 'undefined') return
  localStorage.setItem(scopedKey(GUEST_ID_KEY, scope), id)
}

export function getConversationId(scope) {
  if (typeof localStorage === 'undefined') return null
  return localStorage.getItem(scopedKey(CONVERSATION_KEY, scope))
}

export function setConversationId(id, scope) {
  if (typeof localStorage === 'undefined') return
  const key = scopedKey(CONVERSATION_KEY, scope)
  if (id == null) localStorage.removeItem(key)
  else localStorage.setItem(key, id)
}

export function generateUUID() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    const v = c === 'x' ? r : (r & 0x3) | 0x8
    return v.toString(16)
  })
}

/** Clear session storage (e.g. on destroy when product wants full reset). */
export function clearSession() {
  if (typeof localStorage === 'undefined') return
  localStorage.removeItem(GUEST_ID_KEY)
  localStorage.removeItem(CONVERSATION_KEY)
}
