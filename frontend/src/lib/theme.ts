import type { Theme } from '../api/types'

const THEME_KEY = 'assistant.theme'

/** Light or dark follows the system unless the user picked one. index.html applies the saved choice before first paint. */
export function applyTheme(theme: Theme) {
  const root = document.documentElement
  if (theme === 'system') delete root.dataset.theme
  else root.dataset.theme = theme
  try {
    localStorage.setItem(THEME_KEY, theme)
  } catch {
    // storage blocked: the theme still applies for this visit
  }
}
