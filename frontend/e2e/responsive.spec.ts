import { expect, test } from '@playwright/test'
import { navLink, registerUser, sendChat } from './helpers'

// Runs in the "mobile" project (a phone-sized screen) as well as on desktop.
test('pages fit the screen without sideways scrolling', async ({ page }) => {
  await registerUser(page)
  // A pending approval with a long email body fills the pages with real content.
  await navLink(page, 'Assistant').click()
  await sendChat(page, 'Send an email to sam@example.com about the Q3 budget')
  await expect(page.locator('.approval-card')).toBeVisible()
  for (const link of ['Dashboard', 'Assistant', 'Tasks', 'Approvals', 'Settings']) {
    await navLink(page, link).click()
    await page.waitForLoadState('networkidle')
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    expect(overflow, `${link} scrolls sideways`).toBeLessThanOrEqual(1)
    // Content clipped by an overflow container doesn't widen the page, so check cards too.
    const widest = await page.evaluate(() =>
      Math.max(0, ...[...document.querySelectorAll('.approval-card, .card')].map((el) => el.getBoundingClientRect().right)),
    )
    const viewport = page.viewportSize()?.width ?? 0
    expect(widest, `${link} has a card past the screen edge`).toBeLessThanOrEqual(viewport + 1)
  }
})

test('the approval flow works on a small screen', async ({ page }) => {
  await registerUser(page)
  await navLink(page, 'Assistant').click()
  await sendChat(page, 'Send an email to sam@example.com about lunch')
  const card = page.locator('.approval-card')
  await card.getByRole('button', { name: 'Approve' }).scrollIntoViewIfNeeded()
  await card.getByRole('button', { name: 'Approve' }).click()
  await expect(card).toContainText('Done')
})
