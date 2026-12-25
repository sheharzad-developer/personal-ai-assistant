// The shapes the backend API returns (see the FastAPI docs at /docs).

export type User = {
  id: string
  email: string
  full_name: string
  timezone: string
  memory_enabled: boolean
  created_at: string
}

export type TokenResponse = {
  access_token: string
  token_type: string
  user: User
}

export type TaskStatus = 'todo' | 'in_progress' | 'done'
export type TaskPriority = 'low' | 'medium' | 'high'

export type Task = {
  id: string
  title: string
  description: string | null
  status: TaskStatus
  priority: TaskPriority
  due_date: string | null // "2027-01-31"
  created_at: string
  updated_at: string
}

export type TaskInput = {
  title: string
  description?: string | null
  status?: TaskStatus
  priority?: TaskPriority
  due_date?: string | null
}

export type PlanStep = {
  description: string
  status: 'done' | 'waiting' | 'pending' | 'failed' // waiting = needs your approval
  tool: string | null
}

export type ActionStatus = 'pending' | 'executed' | 'declined' | 'failed'

export type Action = {
  id: string
  conversation_id: string
  type: string // e.g. send_email, create_event
  summary: string
  details: Record<string, unknown>
  status: ActionStatus
  outcome_message: string | null
  result: Record<string, unknown> | null
  created_at: string
  decided_at: string | null
}

export type Message = {
  id: string
  role: 'user' | 'assistant'
  content: string
  plan: PlanStep[] | null
  status: string | null
  action: Action | null
  created_at: string
}

export type Conversation = {
  id: string
  title: string
  created_at: string
  updated_at: string
}

export type ConversationDetail = Conversation & { messages: Message[] }

export type ChatResponse = {
  conversation_id: string
  user_message: Message
  reply: Message
}

export type DecisionResponse = {
  action: Action
  message: Message
}

export type Memory = {
  id: string
  content: string
  created_at: string
}

export type GoogleStatus = {
  configured: boolean
  connected: boolean
  google_email: string | null
  scopes: string[]
  connected_at: string | null
}
