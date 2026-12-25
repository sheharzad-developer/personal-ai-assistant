import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '../api/client'
import { todayIso } from '../lib/format'
import { makeApproval, makeTask, renderPage } from '../test/utils'
import DashboardPage from './DashboardPage'

describe('DashboardPage', () => {
  it('shows empty states for a new account', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    vi.spyOn(api, 'listApprovals').mockResolvedValue([])
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    renderPage(<DashboardPage />)

    expect(await screen.findByText(/Nothing is waiting for you/)).toBeInTheDocument()
    expect(screen.getByText('No open tasks. Enjoy the calm.')).toBeInTheDocument()
    expect(screen.getByText(/No conversations yet/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Draft an email' })).toHaveAttribute('href', expect.stringContaining('/chat?prompt='))
  })

  it('summarises tasks and approvals', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([
      makeTask({ id: 't1', title: 'Overdue report', due_date: '2020-01-01' }),
      makeTask({ id: 't2', title: 'Due today', due_date: todayIso() }),
      makeTask({ id: 't3', title: 'Finished', status: 'done' }),
    ])
    vi.spyOn(api, 'listApprovals').mockResolvedValue([makeApproval()])
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    renderPage(<DashboardPage />)

    const openTasks = (await screen.findByText('Open tasks')).closest('a') as HTMLElement
    expect(openTasks).toHaveTextContent('2')
    expect(screen.getByText('1 overdue')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Waiting for approval/ })).toHaveTextContent('1')
    expect(screen.getByRole('button', { name: 'Approve' })).toBeInTheDocument()
    expect(screen.getByText('Overdue report')).toBeInTheDocument()
    expect(screen.queryByText('Finished')).not.toBeInTheDocument()
  })

  it('shows an error with a retry', async () => {
    const tasks = vi.spyOn(api, 'listTasks').mockRejectedValueOnce(new ApiError(500, 'internal_error', 'Something went wrong.'))
    vi.spyOn(api, 'listApprovals').mockResolvedValue([])
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    renderPage(<DashboardPage />)

    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong.')
    tasks.mockResolvedValue([])
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('No open tasks. Enjoy the calm.')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
