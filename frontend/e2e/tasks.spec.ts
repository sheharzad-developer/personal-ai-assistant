import { expect, test } from '@playwright/test'
import { navLink, registerUser } from './helpers'

test('create, edit, complete, filter and delete tasks', async ({ page }) => {
  await registerUser(page)
  await navLink(page, 'Tasks').click()
  await expect(page.getByText('No tasks yet. Add your first one above.')).toBeVisible()

  await page.getByLabel('New task', { exact: true }).fill('Prepare board slides')
  await page.getByLabel('Due date', { exact: true }).fill('2026-01-15')
  await page.getByRole('button', { name: 'Add task' }).click()
  await page.getByLabel('New task', { exact: true }).fill('Book flights')
  await page.getByRole('button', { name: 'Add task' }).click()
  await expect(page.locator('.task-row')).toHaveCount(2)
  await expect(page.locator('.task-row', { hasText: 'Prepare board slides' })).toContainText('Overdue')

  const flights = page.locator('.task-row', { hasText: 'Book flights' })
  await flights.getByRole('button', { name: 'Edit' }).click()
  await page.getByLabel('Title', { exact: true }).fill('Book flights to Lahore')
  await page.getByRole('button', { name: 'Save' }).click()
  await expect(page.getByText('Book flights to Lahore')).toBeVisible()

  await page.locator('.task-row', { hasText: 'Book flights to Lahore' }).getByRole('combobox').selectOption('done')
  await page.getByRole('tab', { name: /Done/ }).click()
  await expect(page.locator('.task-row')).toHaveCount(1)
  await expect(page.locator('.task-row')).toContainText('Book flights to Lahore')

  await page.getByRole('tab', { name: /All/ }).click()
  page.once('dialog', (dialog) => void dialog.accept())
  await page.locator('.task-row', { hasText: 'Prepare board slides' }).getByRole('button', { name: 'Delete' }).click()
  await expect(page.locator('.task-row')).toHaveCount(1)

  await page.reload()
  await expect(page.locator('.task-row')).toHaveCount(1) // saved on the server
})
