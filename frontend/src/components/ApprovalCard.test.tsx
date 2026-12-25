import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '../api/client'
import { makeApproval, makeMessage, renderPage } from '../test/utils'
import ApprovalCard from './ApprovalCard'

describe('ApprovalCard', () => {
  it('shows the exact email the agent proposes', () => {
    renderPage(<ApprovalCard approval={makeApproval()} onDecided={vi.fn()} />)
    expect(screen.getByText('Send email')).toBeInTheDocument()
    expect(screen.getByText('Send email to sam@example.com: Q3 budget')).toBeInTheDocument()
    expect(screen.getByText('sam@example.com')).toBeInTheDocument()
    expect(screen.getByText('Q3 budget')).toBeInTheDocument()
    expect(screen.getByText(/Numbers attached/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Approve' })).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Decline' })).toBeEnabled()
  })

  it('shows calendar event title, time and attendees', () => {
    const approval = makeApproval({
      action_type: 'create_calendar_event',
      description: 'Create calendar event “Launch sync”',
      details: {
        title: 'Launch sync',
        start: '2026-12-26T10:00:00+05:00',
        end: '2026-12-26T10:30:00+05:00',
        attendees: ['ali@example.com', 'sam@example.com'],
      },
    })
    renderPage(<ApprovalCard approval={approval} onDecided={vi.fn()} />)
    expect(screen.getByText('Create calendar event')).toBeInTheDocument()
    expect(screen.getByText('Launch sync')).toBeInTheDocument()
    expect(screen.getByText('ali@example.com, sam@example.com')).toBeInTheDocument()
    expect(screen.getByText('When').nextElementSibling?.textContent).toMatch(/2026/)
  })

  it('shows the raw details of an unknown action type, hiding nothing', () => {
    const approval = makeApproval({ action_type: 'archive_thread', description: 'Archive', details: { thread: 't-9' } })
    renderPage(<ApprovalCard approval={approval} onDecided={vi.fn()} />)
    expect(screen.getByText('archive_thread')).toBeInTheDocument()
    expect(screen.getByText(/"thread": "t-9"/)).toBeInTheDocument()
  })

  it('approves through the API and reports the result', async () => {
    const executed = makeApproval({ status: 'executed', result_message: 'Email sent.' })
    const result = { status: 'success' as const, message: 'Email sent.', approval: executed, assistant_message: makeMessage() }
    const decide = vi.spyOn(api, 'decide').mockResolvedValue(result)
    const onDecided = vi.fn()
    renderPage(<ApprovalCard approval={makeApproval()} onDecided={onDecided} />)

    await userEvent.click(screen.getByRole('button', { name: 'Approve' }))
    expect(decide).toHaveBeenCalledWith('action-1', 'approved')
    expect(onDecided).toHaveBeenCalledWith(result)
  })

  it('shows an error and keeps the buttons when the decision fails', async () => {
    vi.spyOn(api, 'decide').mockRejectedValue(new ApiError(409, 'action_already_decided', 'This action was already handled.'))
    renderPage(<ApprovalCard approval={makeApproval()} onDecided={vi.fn()} />)
    await userEvent.click(screen.getByRole('button', { name: 'Decline' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('This action was already handled.')
    expect(screen.getByRole('button', { name: 'Decline' })).toBeEnabled()
  })

  it('shows the outcome and no buttons once decided', () => {
    const approval = makeApproval({ status: 'declined', result_message: "Okay, I won't do that." })
    renderPage(<ApprovalCard approval={approval} onDecided={vi.fn()} showContext />)
    const card = screen.getByRole('region')
    expect(within(card).getByText('Declined')).toBeInTheDocument()
    expect(within(card).getByText("Okay, I won't do that.")).toBeInTheDocument()
    expect(within(card).queryByRole('button')).not.toBeInTheDocument()
    expect(within(card).getByRole('link', { name: 'Open conversation' })).toHaveAttribute('href', '/chat/conv-1')
  })
})
