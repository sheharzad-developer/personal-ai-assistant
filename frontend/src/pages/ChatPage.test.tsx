import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '../api/client'
import type { ChatResponse } from '../api/types'
import { makeApproval, makeMessage, renderPage } from '../test/utils'
import ChatPage from './ChatPage'

function chatResponse(): ChatResponse {
  const approval = makeApproval()
  return {
    conversation_id: 'conv-1',
    message: "I've drafted an email to sam@example.com.",
    status: 'pending_approval',
    plan: [
      { description: 'Draft the email', status: 'done', tool: 'gmail' },
      { description: 'Send the email', status: 'waiting', tool: 'gmail' },
    ],
    pending_approval: approval,
    user_message: makeMessage({ id: 'u1', role: 'user', content: 'Email Sam about the budget', status: null }),
    assistant_message: makeMessage({
      id: 'a1',
      content: "I've drafted an email to sam@example.com.",
      status: 'pending_approval',
      plan: [
        { description: 'Draft the email', status: 'done', tool: 'gmail' },
        { description: 'Send the email', status: 'waiting', tool: 'gmail' },
      ],
      approval,
    }),
  }
}

describe('ChatPage', () => {
  it('shows a welcome state with suggestions', async () => {
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    renderPage(<ChatPage />, { route: '/chat', path: '/chat/:conversationId?' })
    expect(screen.getByRole('heading', { name: 'How can I help?' })).toBeInTheDocument()
    expect(await screen.findByText('No conversations yet.')).toBeInTheDocument()
  })

  it('sends a message and shows the reply, plan and approval card', async () => {
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    const send = vi.spyOn(api, 'sendMessage').mockResolvedValue(chatResponse())
    renderPage(<ChatPage />, { route: '/chat', path: '/chat/:conversationId?' })

    await userEvent.type(screen.getByLabelText('Message'), 'Email Sam about the budget{Enter}')
    expect(send).toHaveBeenCalledWith({ message: 'Email Sam about the budget', conversation_id: null })
    expect(await screen.findByText("I've drafted an email to sam@example.com.")).toBeInTheDocument()
    expect(screen.getByText('Send the email')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Approve' })).toBeInTheDocument()
  })

  it('keeps the draft and shows the error when sending fails', async () => {
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    vi.spyOn(api, 'sendMessage').mockRejectedValue(
      new ApiError(409, 'agent_busy', 'The assistant is still working on your previous message.'),
    )
    renderPage(<ChatPage />, { route: '/chat', path: '/chat/:conversationId?' })

    await userEvent.type(screen.getByLabelText('Message'), 'Hello{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent('still working on your previous message')
    expect(screen.getByLabelText('Message')).toHaveValue('Hello')
  })

  it('shows the agent status of the open conversation', async () => {
    vi.spyOn(api, 'listConversations').mockResolvedValue([
      { id: 'conv-1', title: 'Budget email', agent_status: 'pending_approval', created_at: '', updated_at: '2026-12-25T10:00:00Z' },
    ])
    vi.spyOn(api, 'getConversation').mockResolvedValue({
      id: 'conv-1',
      title: 'Budget email',
      agent_status: 'pending_approval',
      created_at: '',
      updated_at: '',
      messages: [chatResponse().user_message, chatResponse().assistant_message],
    })
    renderPage(<ChatPage />, { route: '/chat/conv-1', path: '/chat/:conversationId?' })
    expect(await screen.findByRole('status')).toHaveTextContent('Waiting for your approval')
  })

  it('prefills the composer from a dashboard quick action', () => {
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    renderPage(<ChatPage />, { route: '/chat?prompt=Send%20an%20email%20to%20', path: '/chat/:conversationId?' })
    const box = screen.getByLabelText('Message') as HTMLTextAreaElement
    expect(box).toHaveValue('Send an email to ')
    expect(box).toHaveFocus()
    expect(box.selectionStart).toBe('Send an email to '.length) // typing continues the sentence
  })
})
