import { expect, test } from '@playwright/test'
import { navLink, registerUser, sendChat } from './helpers'

test('an email is only sent after approval, and the result is shown', async ({ page }) => {
  await registerUser(page)
  await navLink(page, 'Assistant').click()
  await sendChat(page, 'Send an email to sam@example.com about the Q3 budget')

  // The approval card shows exactly what will be sent.
  const card = page.locator('.approval-card')
  await expect(card).toContainText('Send email')
  await expect(card).toContainText('sam@example.com')
  await expect(card).toContainText('The Q3 budget')
  await expect(page.getByRole('status')).toHaveText('Waiting for your approval')
  await expect(page.getByRole('navigation', { name: 'Main' }).getByLabel('1 waiting')).toBeVisible()

  await card.getByRole('button', { name: 'Approve' }).click()
  await expect(card).toContainText('Done')
  await expect(page.getByText(/Email sent to sam@example.com/).first()).toBeVisible()
  await expect(page.getByRole('status')).toHaveText('Done')
  await expect(page.getByRole('navigation', { name: 'Main' }).getByLabel('1 waiting')).toHaveCount(0)
})

test('a meeting can be declined in the approval center and is never created', async ({ page }) => {
  await registerUser(page)
  await navLink(page, 'Assistant').click()
  await sendChat(page, 'Schedule a meeting with ali@example.com about the launch')
  await expect(page.locator('.approval-card')).toContainText('Create calendar event')

  await navLink(page, 'Approvals').click()
  const pending = page.getByRole('region', { name: /Create calendar event: pending/ })
  await expect(pending).toContainText('ali@example.com')
  await pending.getByRole('button', { name: 'Decline' }).click()

  await expect(page.getByText('Nothing is waiting for your approval.')).toBeVisible()
  const decided = page.getByRole('region', { name: /Create calendar event: declined/ })
  await expect(decided).toContainText("Okay, I won't do that.")
  await expect(decided.getByRole('button')).toHaveCount(0)
})

test('the dashboard lists pending approvals and recent conversations', async ({ page }) => {
  await registerUser(page)
  await expect(page.getByText(/Nothing is waiting for you/)).toBeVisible()
  await page.getByRole('link', { name: 'Draft an email' }).click()
  await expect(page.getByLabel('Message')).toHaveValue('Send an email to ')
  await page.getByLabel('Message').pressSequentially('lee@example.com about the offsite')
  await page.getByLabel('Message').press('Enter')
  await expect(page.locator('.approval-card')).toBeVisible()

  await navLink(page, 'Dashboard').click()
  await expect(page.getByRole('link', { name: /Waiting for approval/ })).toContainText('1')
  await expect(page.locator('.approval-card')).toContainText('lee@example.com')
  await expect(page.getByRole('link', { name: /Send an email to lee@example.com/ })).toBeVisible()
})
