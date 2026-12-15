/**
 * Create widget DOM container. Uses Shadow DOM for style/scope isolation.
 */

const ROOT_ID = 'chat-widget-root'
const USE_SHADOW = true

/**
 * @param {boolean} [useShadow=true]
 * @returns {{ root: HTMLElement, mountPoint: HTMLElement | ShadowRoot, injectStyles: (css: string) => void, destroy: () => void }}
 */
export function createContainer(useShadow = USE_SHADOW) {
  const root = document.createElement('div')
  root.id = ROOT_ID
  root.style.cssText = 'position:relative;z-index:9999;'

  let mountPoint = /** @type {HTMLElement | ShadowRoot} */ (root)
  if (useShadow && root.attachShadow) {
    const shadow = root.attachShadow({ mode: 'closed' })
    mountPoint = shadow
  }

  const wrapper = document.createElement('div')
  wrapper.className = 'chat-widget-inner'
  if (mountPoint instanceof ShadowRoot) {
    mountPoint.appendChild(wrapper)
  } else {
    root.appendChild(wrapper)
  }

  const styleEl = document.createElement('style')
  styleEl.setAttribute('data-chat-widget-styles', '')
  if (mountPoint instanceof ShadowRoot) {
    mountPoint.insertBefore(styleEl, wrapper)
  } else {
    wrapper.insertBefore(styleEl, wrapper.firstChild)
  }

  function injectStyles(css) {
    styleEl.textContent = css
  }

  function destroy() {
    if (root.parentNode) root.parentNode.removeChild(root)
  }

  return {
    root,
    mountPoint: wrapper,
    shadowRoot: mountPoint instanceof ShadowRoot ? mountPoint : null,
    injectStyles,
    destroy,
  }
}
