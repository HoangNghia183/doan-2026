/**
 * Widget embed bootstrap: guard, config, container, mount, API.
 * Invoked from index-embed.js (IIFE entry).
 */

import { resolveConfig } from '../core/config.js'
import { createContainer } from './container.js'
import { createApi } from './api.js'
import { runApp } from '../ui/app.js'
import { getWidgetStyles } from '../ui/styles.js'
import { getWidgetTemplate } from '../ui/template.js'

const GLOBAL_API = 'ChatWidget'
const ROOT_SELECTOR = '#chat-widget-root'

function getScriptElement() {
  const scripts = document.getElementsByTagName('script')
  for (let i = scripts.length - 1; i >= 0; i--) {
    const src = scripts[i].src || ''
    if (/widget\.js|chatbot-widget\.js/.test(src)) return scripts[i]
  }
  return typeof document !== 'undefined' ? document.currentScript : null
}

function isAlreadyLoaded() {
  if (typeof window === 'undefined') return true
  if (window[GLOBAL_API] != null) return true
  if (document.querySelector(ROOT_SELECTOR)) return true
  return false
}

function waitBody(cb) {
  if (document.body) {
    cb()
    return
  }
  document.addEventListener('DOMContentLoaded', cb)
}

/**
 * Main bootstrap. Call once when script loads.
 */
export function bootstrap() {
  if (isAlreadyLoaded()) return

  const scriptEl = getScriptElement()
  const config = resolveConfig(scriptEl)
  if (!config.orgId) {
    if (typeof console !== 'undefined')
      console.warn(
        '[ChatWidget] orgId is required. Set window.ChatWidgetConfig.orgId or data-org-id.',
      )
    return
  }

  waitBody(() => {
    try {
      const container = createContainer(true)
      const { root, mountPoint, injectStyles, destroy: containerDestroy } = container

      const fontBase =
        typeof window !== 'undefined' && window.location && window.location.origin
          ? window.location.origin
          : scriptEl && scriptEl.src
            ? new URL(scriptEl.src, document.baseURI || 'https://same.example').origin
            : ''

      // Inject @font-face vào document head (Shadow DOM không tự tải font)
      const fontUrl = fontBase ? `${fontBase.replace(/\/$/, '')}/fonts/BeVietnam-Regular.ttf` : ''
      if (fontUrl && !document.getElementById('chat-widget-font')) {
        const fontStyle = document.createElement('style')
        fontStyle.id = 'chat-widget-font'
        fontStyle.textContent = `@font-face { font-family: 'BeVietnam'; src: url('${fontUrl}') format('truetype'); font-weight: normal; font-style: normal; }`
        document.head.appendChild(fontStyle)
      }

      injectStyles(getWidgetStyles(config, fontBase))
      mountPoint.innerHTML = getWidgetTemplate(config)

      document.body.appendChild(root)

      const instance = runApp(mountPoint, config, {
        containerDestroy,
        clearGlobal: () => {
          if (typeof window !== 'undefined') window[GLOBAL_API] = undefined
        },
      })
      const api = createApi({ ...instance, getConfig: () => config })

      if (typeof window !== 'undefined') {
        window[GLOBAL_API] = api
      }
    } catch (err) {
      if (typeof console !== 'undefined') console.error('[ChatWidget] init error', err)
    }
  })
}
