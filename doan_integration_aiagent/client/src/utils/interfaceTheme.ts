const preferDark = window.matchMedia('(prefers-color-scheme: dark)')

export function applyInterfaceTheme(value = localStorage.getItem('theme')) {
  const dark = value === 'dark' || (value === 'system' && preferDark.matches)
  document.documentElement.classList.toggle('dark', dark)
  document.documentElement.style.colorScheme = dark ? 'dark' : 'light'
}

export function initializeInterfaceTheme() {
  applyInterfaceTheme()
  preferDark.addEventListener('change', () => applyInterfaceTheme())
  window.addEventListener('storage', (event) => {
    if (event.key === 'theme') applyInterfaceTheme()
  })
}
