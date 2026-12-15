export interface ConfirmDialogOptions {
  title?: string
  message: string
  confirmText?: string
  cancelText?: string
  destructive?: boolean
}

export function confirmDialog(options: ConfirmDialogOptions): Promise<boolean> {
  return new Promise((resolve) => {
    const title = options.title ?? 'Xác nhận thao tác'
    const confirmText = options.confirmText ?? 'Xác nhận'
    const cancelText = options.cancelText ?? 'Hủy'

    const overlay = document.createElement('div')
    overlay.style.position = 'fixed'
    overlay.style.inset = '0'
    overlay.style.background = 'rgba(15, 23, 42, 0.55)'
    overlay.style.display = 'flex'
    overlay.style.alignItems = 'center'
    overlay.style.justifyContent = 'center'
    overlay.style.zIndex = '9999'

    const dialog = document.createElement('div')
    dialog.style.width = 'min(92vw, 420px)'
    dialog.style.background = '#ffffff'
    dialog.style.borderRadius = '14px'
    dialog.style.border = '1px solid #e2e8f0'
    dialog.style.boxShadow = '0 16px 40px rgba(15, 23, 42, 0.25)'
    dialog.style.padding = '18px'
    dialog.style.fontFamily = 'Manrope, Inter, system-ui, sans-serif'

    const titleEl = document.createElement('h3')
    titleEl.textContent = title
    titleEl.style.margin = '0 0 8px 0'
    titleEl.style.fontSize = '16px'
    titleEl.style.fontWeight = '700'
    titleEl.style.color = '#0f172a'

    const messageEl = document.createElement('p')
    messageEl.textContent = options.message
    messageEl.style.margin = '0 0 16px 0'
    messageEl.style.fontSize = '14px'
    messageEl.style.lineHeight = '1.5'
    messageEl.style.color = '#334155'

    const actions = document.createElement('div')
    actions.style.display = 'flex'
    actions.style.justifyContent = 'flex-end'
    actions.style.gap = '8px'

    const cancelBtn = document.createElement('button')
    cancelBtn.textContent = cancelText
    cancelBtn.style.height = '34px'
    cancelBtn.style.padding = '0 12px'
    cancelBtn.style.borderRadius = '8px'
    cancelBtn.style.border = '1px solid #cbd5e1'
    cancelBtn.style.background = '#ffffff'
    cancelBtn.style.color = '#334155'
    cancelBtn.style.fontSize = '13px'
    cancelBtn.style.fontWeight = '600'
    cancelBtn.style.cursor = 'pointer'

    const confirmBtn = document.createElement('button')
    confirmBtn.textContent = confirmText
    confirmBtn.style.height = '34px'
    confirmBtn.style.padding = '0 12px'
    confirmBtn.style.borderRadius = '8px'
    confirmBtn.style.border = '0'
    confirmBtn.style.background = options.destructive ? '#dc2626' : '#0D47A1'
    confirmBtn.style.color = '#ffffff'
    confirmBtn.style.fontSize = '13px'
    confirmBtn.style.fontWeight = '600'
    confirmBtn.style.cursor = 'pointer'

    const cleanup = (result: boolean) => {
      window.removeEventListener('keydown', onKeyDown)
      overlay.remove()
      resolve(result)
    }

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') cleanup(false)
      if (event.key === 'Enter') cleanup(true)
    }

    cancelBtn.onclick = () => cleanup(false)
    confirmBtn.onclick = () => cleanup(true)
    overlay.onclick = (event) => {
      if (event.target === overlay) cleanup(false)
    }

    actions.append(cancelBtn, confirmBtn)
    dialog.append(titleEl, messageEl, actions)
    overlay.append(dialog)
    document.body.append(overlay)
    window.addEventListener('keydown', onKeyDown)
    confirmBtn.focus()
  })
}

