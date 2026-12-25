import { expect, test } from '@playwright/test'
import { navLink, registerUser } from './helpers'

test('dark mode is saved to the account and applied before paint', async ({ page }) => {
  await registerUser(page)
  await navLink(page, 'Settings').click()
  await page.getByText('Dark', { exact: true }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')

  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  const background = await page.evaluate(() => getComputedStyle(document.documentElement).backgroundColor)
  expect(background).toBe('rgb(15, 20, 27)')

  await page.getByText('Light', { exact: true }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
})

test('the default task priority is used for new tasks', async ({ page }) => {
  await registerUser(page)
  await navLink(page, 'Settings').click()
  await page.getByLabel('Default priority for new tasks').selectOption('high')
  await navLink(page, 'Tasks').click()
  await expect(page.getByLabel('Priority', { exact: true })).toHaveValue('high')
  await page.getByLabel('New task', { exact: true }).fill('Renew passport')
  await page.getByRole('button', { name: 'Add task' }).click()
  await expect(page.locator('.task-row', { hasText: 'Renew passport' })).toContainText('High priority')
})

test('memory saved in chat shows up in settings and can be deleted', async ({ page }) => {
  await registerUser(page)
  await navLink(page, 'Assistant').click()
  await page.getByLabel('Message').fill('Remember that I prefer morning meetings')
  await page.getByLabel('Message').press('Enter')
  await expect(page.getByText("Got it, I'll remember: I prefer morning meetings")).toBeVisible()

  await navLink(page, 'Settings').click()
  const memory = page.locator('.memory-item', { hasText: 'I prefer morning meetings' })
  await expect(memory).toBeVisible()
  await memory.getByRole('button').click()
  await expect(memory).toHaveCount(0)
})
