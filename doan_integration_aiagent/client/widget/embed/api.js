/**
 * Public API exposed as window.ChatWidget.
 */

/**
 * @param {{ open: () => void, close: () => void, destroy: () => void, getConfig?: () => object }} instance
 * @returns {{ open: () => void, close: () => void, destroy: () => void, getConfig: () => object }}
 */
export function createApi(instance) {
  return {
    open() {
      instance.open()
    },
    close() {
      instance.close()
    },
    destroy() {
      instance.destroy()
    },
    getConfig() {
      return (instance.getConfig && instance.getConfig()) || {}
    },
  }
}
