import { expect, test } from '@playwright/test'
import { PASSWORD, navLink, registerUser } from './helpers'

test('protected pages redirect to sign in', async ({ page }) => {
  await page.goto('/approvals')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('heading', { name: /sign in/i })).toBeVisible()
})

test('wrong password is rejected; right password signs in', async ({ page }) => {
  const email = await registerUser(page)
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page).toHaveURL(/\/login$/)

  await page.getByLabel('Email', { exact: true }).fill(email)
  await page.getByLabel('Password', { exact: true }).fill('not-my-password')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByText('Wrong email or password.')).toBeVisible()

  await page.getByLabel('Password', { exact: true }).fill(PASSWORD)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: /Good (morning|afternoon|evening), Dana/ })).toBeVisible()
})

test('signing out ends the session on the server', async ({ page }) => {
  await registerUser(page)
  const token = await page.evaluate(() => localStorage.getItem('assistant.token'))
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page).toHaveURL(/\/login$/)

  // The old token no longer works, even if someone kept a copy.
  const response = await page.request.get('/api/users/me', { headers: { Authorization: `Bearer ${token}` } })
  expect(response.status()).toBe(401)
})

test('users cannot open each other’s conversations', async ({ page, browser }) => {
  await registerUser(page, 'Dana Reyes')
  await navLink(page, 'Assistant').click()
  await page.getByLabel('Message').fill('Remember that my locker code is 4321')
  await page.getByLabel('Message').press('Enter')
  await expect(page).toHaveURL(/\/chat\/.+/)
  const conversationUrl = page.url()

  const other = await browser.newPage()
  await registerUser(other, 'Omar Farooq')
  await other.goto(conversationUrl)
  await expect(other.getByRole('alert')).toHaveText('Conversation not found.')
  await expect(other.getByText('4321')).toHaveCount(0)
  await other.close()
})

test('password change keeps this session and signs out others', async ({ page, browser }) => {
  const email = await registerUser(page)
  const other = await browser.newPage()
  await other.goto('/login')
  await other.getByLabel('Email', { exact: true }).fill(email)
  await other.getByLabel('Password', { exact: true }).fill(PASSWORD)
  await other.getByRole('button', { name: 'Sign in' }).click()
  await expect(other.getByRole('heading', { name: /Dana/ })).toBeVisible()

  await navLink(page, 'Settings').click()
  await page.getByLabel('Current password').fill(PASSWORD)
  await page.getByLabel('New password', { exact: true }).fill('brand-new-pass-2')
  await page.getByLabel('Confirm new password').fill('brand-new-pass-2')
  await page.getByRole('button', { name: 'Change password' }).click()
  await expect(page.getByText(/Password changed/)).toBeVisible()

  await page.reload()
  await expect(page.getByRole('heading', { name: 'Settings' })).toBeVisible() // still signed in here
  await other.reload()
  await expect(other).toHaveURL(/\/login$/) // signed out there
  await other.close()
})
