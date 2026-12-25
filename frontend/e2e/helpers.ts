import { expect, type Page } from '@playwright/test'

export const PASSWORD = 'e2e-password-1'

/** Registers a fresh user through the UI and waits for the dashboard. Returns the email. */
export async function registerUser(page: Page, name = 'Dana Reyes'): Promise<string> {
  const email = `e2e-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.com`
  await page.goto('/register')
  await page.getByLabel('Name').fill(name)
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: /create account/i }).click()
  await expect(page.getByRole('heading', { name: new RegExp(`Good (morning|afternoon|evening), ${name.split(' ')[0]}`) })).toBeVisible()
  return email
}

export async function sendChat(page: Page, text: string) {
  await page.getByLabel('Message').fill(text)
  await page.getByLabel('Message').press('Enter')
}

/** A link in the sidebar navigation (other links on the page may share its name). */
export function navLink(page: Page, name: string) {
  return page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: new RegExp(`^${name}`) })
}

/**
 * Opens a page from the sidebar and waits until its data has loaded.
 * (waitForLoadState('networkidle') doesn't work here: moving between pages doesn't reload the document.)
 */
export async function openPage(page: Page, name: string) {
  const link = navLink(page, name)
  await link.click()
  await expect(link).toHaveAttribute('aria-current', 'page')
  await expect(page.getByText(/^Loading/)).toHaveCount(0)
  await expect(page.locator('.skeleton')).toHaveCount(0)
}
