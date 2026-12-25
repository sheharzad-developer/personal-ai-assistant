import { render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { vi } from 'vitest'
import type { Approval, Message, Settings, Task, User } from '../api/types'
import { AuthContext } from '../auth/AuthContext'
import type { AuthContextValue } from '../auth/AuthContext'

export const testUser: User = {
  id: 'user-1',
  email: 'ayesha@example.com',
  full_name: 'Ayesha Khan',
  timezone: 'Asia/Karachi',
  memory_enabled: true,
  created_at: '2026-12-01T09:00:00Z',
}

export const testSettings: Settings = { theme: 'system', default_task_priority: 'medium', updated_at: '2026-12-01T09:00:00Z' }

export function fakeAuth(overrides: Partial<AuthContextValue> = {}): AuthContextValue {
  return {
    user: testUser,
    settings: testSettings,
    loading: false,
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    setUser: vi.fn(),
    updateSettings: vi.fn(),
    replaceToken: vi.fn(),
    ...overrides,
  }
}

type Options = { route?: string; path?: string; auth?: AuthContextValue }

/** Renders a page inside a router and a fake auth context. */
export function renderPage(ui: ReactElement, { route = '/', path = '*', auth = fakeAuth() }: Options = {}) {
  return render(
    <AuthContext.Provider value={auth}>
      <MemoryRouter initialEntries={[route]}>
        <Routes>
          <Route path={path} element={ui} />
          <Route path="*" element={<p>Other page</p>} />
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

export function makeApproval(overrides: Partial<Approval> = {}): Approval {
  return {
    action_id: 'action-1',
    action_type: 'send_email',
    description: 'Send email to sam@example.com: Q3 budget',
    details: { to: ['sam@example.com'], cc: [], subject: 'Q3 budget', body: 'Hi Sam,\n\nNumbers attached.' },
    conversation_id: 'conv-1',
    status: 'pending',
    result_message: null,
    result: null,
    created_at: '2026-12-25T10:00:00Z',
    decided_at: null,
    ...overrides,
  }
}

export function makeTask(overrides: Partial<Task> = {}): Task {
  return {
    id: 'task-1',
    title: 'Prepare board slides',
    description: null,
    status: 'todo',
    priority: 'medium',
    due_date: null,
    created_at: '2026-12-20T10:00:00Z',
    updated_at: '2026-12-20T10:00:00Z',
    ...overrides,
  }
}

export function makeMessage(overrides: Partial<Message> = {}): Message {
  return {
    id: 'msg-1',
    role: 'assistant',
    content: 'Hello',
    plan: null,
    status: 'completed',
    approval: null,
    created_at: '2026-12-25T10:00:00Z',
    ...overrides,
  }
}
