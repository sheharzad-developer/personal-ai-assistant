import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import { api, ApiError } from './api/client'
import App from './App'
import { AuthContext } from './auth/AuthContext'
import type { AuthContextValue } from './auth/AuthContext'
import { fakeAuth } from './test/utils'

function renderApp(route: string, auth: AuthContextValue) {
  return render(
    <AuthContext.Provider value={auth}>
      <MemoryRouter initialEntries={[route]}>
        <App />
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

describe('routing and authentication', () => {
  it('sends signed-out visitors of protected pages to the login page', () => {
    renderApp('/tasks', fakeAuth({ user: null }))
    expect(screen.getByRole('heading', { name: /sign in/i })).toBeInTheDocument()
  })

  it('shows a loading state while the saved session is checked', () => {
    renderApp('/tasks', fakeAuth({ user: null, loading: true }))
    expect(screen.getByRole('status')).toHaveTextContent('Loading')
  })

  it('sends signed-in users away from the login page to the dashboard', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    vi.spyOn(api, 'listApprovals').mockResolvedValue([])
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    renderApp('/login', fakeAuth())
    expect(await screen.findByRole('heading', { name: /Good (morning|afternoon|evening), Ayesha/ })).toBeInTheDocument()
  })

  it('shows a wrong-password error on the login page', async () => {
    const login = vi.fn().mockRejectedValue(new ApiError(401, 'invalid_credentials', 'Wrong email or password.'))
    renderApp('/login', fakeAuth({ user: null, login }))
    await userEvent.type(screen.getByLabelText(/email/i), 'ayesha@example.com')
    await userEvent.type(screen.getByLabelText(/password/i), 'nope-nope')
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }))
    expect(login).toHaveBeenCalledWith('ayesha@example.com', 'nope-nope')
    expect(await screen.findByText('Wrong email or password.')).toBeInTheDocument()
  })

  it('signs out from the sidebar', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    vi.spyOn(api, 'listApprovals').mockResolvedValue([])
    vi.spyOn(api, 'listConversations').mockResolvedValue([])
    const logout = vi.fn().mockResolvedValue(undefined)
    renderApp('/', fakeAuth({ logout }))
    await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
    expect(logout).toHaveBeenCalled()
  })
})
