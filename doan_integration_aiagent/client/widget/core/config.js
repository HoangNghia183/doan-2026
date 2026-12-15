/**
 * Resolve widget config from window.ChatWidgetConfig, script data-attributes, and defaults.
 * Priority: window.ChatWidgetConfig > data-attributes > defaults.
 */

const DEFAULTS = {
  orgId: '',
  token: undefined,
  theme: 'light',
  position: 'right',
  language: 'vi',
  apiBase: 'http://localhost:8000/api/v1',
  wsBase: undefined, // derived from apiBase if not set
}

/**
 * When apiBase is not set explicitly: same page origin + /api/v1 (works with Vite dev proxy).
 * Embed on external sites should set window.ChatWidgetConfig.apiBase to the real API URL.
 */
function defaultApiBaseForBrowser() {
  if (typeof window === 'undefined' || !window.location) return DEFAULTS.apiBase
  const { protocol, host } = window.location
  if (!host) return DEFAULTS.apiBase
  return `${protocol}//${host}/api/v1`
}

/**
 * @param {HTMLScriptElement | null} scriptEl - The script element that loaded the widget
 * @returns {typeof DEFAULTS & { orgId: string, apiBase: string, wsBase: string }}
 */
export function resolveConfig(scriptEl) {
  const win = typeof window !== 'undefined' ? window : {}
  const w = win.ChatWidgetConfig || {}

  const fromData = (name, attr) => {
    if (scriptEl && scriptEl.getAttribute(attr) != null) {
      return scriptEl.getAttribute(attr)
    }
    return undefined
  }

  const explicitApi = w.apiBase ?? fromData('apiBase', 'data-api-base')
  const apiBase =
    explicitApi != null && String(explicitApi).trim() !== ''
      ? String(explicitApi).replace(/\/$/, '')
      : defaultApiBaseForBrowser()
  const wsBase = w.wsBase ?? fromData('wsBase', 'data-ws-base') ?? apiBase.replace(/^http/, 'ws')

  return {
    orgId: w.orgId ?? fromData('orgId', 'data-org-id') ?? DEFAULTS.orgId,
    token: w.token ?? fromData('token', 'data-token') ?? DEFAULTS.token,
    commerceEndpoint: w.commerceEndpoint ?? fromData('commerceEndpoint', 'data-commerce-endpoint'),
    commerceHistoryEndpoint: w.commerceHistoryEndpoint ?? fromData('commerceHistoryEndpoint', 'data-commerce-history-endpoint'),
    orderNotificationsEndpoint: w.orderNotificationsEndpoint ?? fromData('orderNotificationsEndpoint', 'data-order-notifications-endpoint'),
    guestId: w.guestId ?? fromData('guestId', 'data-guest-id'),
    sessionScope: w.sessionScope ?? fromData('sessionScope', 'data-session-scope'),
    theme: w.theme ?? fromData('theme', 'data-theme') ?? DEFAULTS.theme,
    position: w.position ?? fromData('position', 'data-position') ?? DEFAULTS.position,
    language: w.language ?? fromData('language', 'data-language') ?? DEFAULTS.language,
    apiBase,
    wsBase,
  }
}
