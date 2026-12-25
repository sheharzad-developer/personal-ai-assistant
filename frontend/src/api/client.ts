import type {
  AgentStatusResponse,
  Approval,
  ChatResponse,
  Conversation,
  ConversationDetail,
  DecisionResponse,
  GoogleStatus,
  Memory,
  Settings,
  Task,
  TaskInput,
  TokenResponse,
  User,
} from './types'

const TOKEN_KEY = 'assistant.token'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export type FieldError = { field: string; message: string }

/** An error from the API. The backend always sends {"error": {"code", "message", "details"}}. */
export class ApiError extends Error {
  status: number
  code: string
  details: FieldError[]

  constructor(status: number, code: string, message: string, details: FieldError[] = []) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError && error.details.length > 0) {
    return error.details.map((detail) => `${detail.field.replaceAll('_', ' ')}: ${detail.message}`).join(' · ')
  }
  if (error instanceof Error) return error.message
  return 'Something went wrong.'
}

let onUnauthorized: (() => void) | null = null

/** Called when the server rejects the saved token, e.g. because it expired. */
export function setUnauthorizedHandler(handler: (() => void) | null) {
  onUnauthorized = handler
}

async function request<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method: options.method ?? 'GET',
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiError(0, 'network_error', "Can't reach the server. Is the backend running?")
  }

  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && token) onUnauthorized?.()
    const error = data?.error
    throw new ApiError(
      response.status,
      error?.code ?? 'unknown_error',
      error?.message ?? `The server returned an error (${response.status}). Is the backend running?`,
      error?.details ?? [],
    )
  }
  return data as T
}

export const api = {
  register: (body: { full_name: string; email: string; password: string }) =>
    request<TokenResponse>('/auth/register', { method: 'POST', body }),
  login: (body: { email: string; password: string }) =>
    request<TokenResponse>('/auth/login', { method: 'POST', body }),
  logout: () => request<void>('/auth/logout', { method: 'POST' }),
  me: () => request<User>('/users/me'),
  updateMe: (body: Partial<Pick<User, 'full_name' | 'timezone' | 'memory_enabled'>>) =>
    request<User>('/users/me', { method: 'PATCH', body }),
  changePassword: (body: { current_password: string; new_password: string }) =>
    request<TokenResponse>('/users/me/password', { method: 'POST', body }),
  getSettings: () => request<Settings>('/users/me/settings'),
  updateSettings: (body: Partial<Pick<Settings, 'theme' | 'default_task_priority'>>) =>
    request<Settings>('/users/me/settings', { method: 'PATCH', body }),

  listTasks: () => request<Task[]>('/tasks'),
  createTask: (body: TaskInput) => request<Task>('/tasks', { method: 'POST', body }),
  updateTask: (id: string, body: Partial<TaskInput>) => request<Task>(`/tasks/${id}`, { method: 'PATCH', body }),
  deleteTask: (id: string) => request<void>(`/tasks/${id}`, { method: 'DELETE' }),

  sendMessage: (body: { message: string; conversation_id: string | null }) =>
    request<ChatResponse>('/agent/chat', { method: 'POST', body }),
  agentStatus: (conversationId: string) => request<AgentStatusResponse>(`/agent/status/${conversationId}`),
  listConversations: () => request<Conversation[]>('/conversations'),
  getConversation: (id: string) => request<ConversationDetail>(`/conversations/${id}`),
  deleteConversation: (id: string) => request<void>(`/conversations/${id}`, { method: 'DELETE' }),

  listApprovals: (status: 'pending' | 'decided') => request<Approval[]>(`/approvals?status=${status}`),
  getApproval: (actionId: string) => request<Approval>(`/approvals/${actionId}`),
  decide: (actionId: string, decision: 'approved' | 'declined') =>
    request<DecisionResponse>(`/approvals/${actionId}/decision`, {
      method: 'POST',
      body: { action_id: actionId, decision },
    }),

  listMemories: () => request<Memory[]>('/memories'),
  deleteMemory: (id: string) => request<void>(`/memories/${id}`, { method: 'DELETE' }),
  deleteAllMemories: () => request<void>('/memories', { method: 'DELETE' }),

  googleStatus: () => request<GoogleStatus>('/google/status'),
  googleConnect: () => request<{ authorization_url: string }>('/google/connect'),
  googleDisconnect: () => request<void>('/google/connection', { method: 'DELETE' }),
}
