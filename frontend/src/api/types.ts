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

export type ApprovalStatus = 'pending' | 'executed' | 'declined' | 'failed'

/** An action the agent proposed. Its first four fields are the contract's `pending_approval`. */
export type Approval = {
  action_id: string
  action_type: string // e.g. send_email, create_calendar_event
  description: string
  details: Record<string, unknown> // exactly what the user approves
  conversation_id: string
  status: ApprovalStatus
  result_message: string | null
  result: Record<string, unknown> | null
  created_at: string
  decided_at: string | null
}

export type Message = {
  id: string
  role: 'user' | 'assistant'
  content: string
  plan: PlanStep[] | null
  status: string | null // completed, pending_approval, failed; executed/declined for an outcome
  approval: Approval | null
  created_at: string
}

export type AgentStatus = 'idle' | 'running' | 'completed' | 'pending_approval' | 'failed'

export type Conversation = {
  id: string
  title: string
  agent_status: AgentStatus
  created_at: string
  updated_at: string
}

export type ConversationDetail = Conversation & { messages: Message[] }

export type ChatResponse = {
  conversation_id: string
  message: string
  status: 'completed' | 'pending_approval' | 'failed'
  plan: PlanStep[]
  pending_approval: Approval | null
  user_message: Message
  assistant_message: Message
}

export type AgentStatusResponse = {
  conversation_id: string
  status: AgentStatus
  pending_approvals: Approval[]
  last_message: Message | null
  updated_at: string
}

/** The contract's final result (status + message), plus what changed. */
export type DecisionResponse = {
  status: 'success' | 'failed' | 'declined'
  message: string
  approval: Approval
  assistant_message: Message
}

export type Theme = 'system' | 'light' | 'dark'

export type Settings = {
  theme: Theme
  default_task_priority: TaskPriority
  updated_at: string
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
