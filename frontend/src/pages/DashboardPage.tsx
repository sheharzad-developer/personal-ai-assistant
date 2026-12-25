import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { api, errorMessage } from '../api/client'
import type { AgentStatus, Approval, Conversation, Task } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import ApprovalCard from '../components/ApprovalCard'
import { formatDate, relativeTime, todayIso } from '../lib/format'

type Overview = { tasks: Task[]; approvals: Approval[]; conversations: Conversation[] }

const QUICK_ACTIONS = [
  { label: 'Draft an email', to: `/chat?prompt=${encodeURIComponent('Send an email to ')}` },
  { label: 'Schedule a meeting', to: `/chat?prompt=${encodeURIComponent('Schedule a meeting with ')}` },
  { label: 'Add a task', to: '/tasks' },
  { label: 'Review approvals', to: '/approvals' },
]

const STATUS_LABELS: Record<AgentStatus, string> = {
  idle: 'New',
  running: 'Working…',
  completed: 'Done',
  pending_approval: 'Needs approval',
  failed: 'Failed',
}

export default function DashboardPage() {
  const { user } = useAuth()
  const [overview, setOverview] = useState<Overview | null>(null)
  const [error, setError] = useState<string | null>(null)

  const latest = useRef(0)
  const load = useCallback(() => {
    const request = ++latest.current
    Promise.all([api.listTasks(), api.listApprovals('pending'), api.listConversations()])
      .then(([tasks, approvals, conversations]) => {
        if (request !== latest.current) return
        setOverview({ tasks, approvals, conversations })
        setError(null)
      })
      .catch((err) => {
        if (request === latest.current) setError(errorMessage(err))
      })
  }, [])

  useEffect(() => {
    load()
  }, [load])

  // Read the clock once per visit, not on every render.
  const [now] = useState(() => new Date())
  const today = todayIso(now)
  const openTasks = overview?.tasks.filter((t) => t.status !== 'done') ?? []
  const overdue = openTasks.filter((t) => t.due_date !== null && t.due_date < today)
  const dueToday = openTasks.filter((t) => t.due_date === today)
  const upcoming = [...openTasks]
    .sort((a, b) => (a.due_date ?? '9999-99-99').localeCompare(b.due_date ?? '9999-99-99'))
    .slice(0, 5)

  return (
    <div className="page page-wide">
      <header className="page-header">
        <h1>
          {greeting(now)}, {user?.full_name.split(' ')[0]}
        </h1>
        <p className="muted">
          {now.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })}
        </p>
      </header>

      {error && (
        <div className="notice notice-error" role="alert">
          <span>{error}</span>
          <button className="btn btn-small" onClick={load}>
            Try again
          </button>
        </div>
      )}

      <section aria-label="Overview" className="stats">
        <Stat label="Open tasks" value={overview ? openTasks.length : null} to="/tasks" />
        <Stat
          label="Due today"
          value={overview ? dueToday.length : null}
          note={overdue.length > 0 ? `${overdue.length} overdue` : undefined}
          tone={overdue.length > 0 ? 'danger' : undefined}
          to="/tasks"
        />
        <Stat
          label="Waiting for approval"
          value={overview ? overview.approvals.length : null}
          tone={overview && overview.approvals.length > 0 ? 'warning' : undefined}
          to="/approvals"
        />
        <Stat label="Conversations" value={overview ? overview.conversations.length : null} to="/chat" />
      </section>

      <section aria-labelledby="quick-actions" className="card">
        <h2 id="quick-actions">Quick actions</h2>
        <div className="quick-actions">
          {QUICK_ACTIONS.map((action) => (
            <Link key={action.label} to={action.to} className="btn">
              {action.label}
            </Link>
          ))}
        </div>
      </section>

      <div className="dashboard-grid">
        <section aria-labelledby="pending-approvals" className="stack">
          <div className="section-title">
            <h2 id="pending-approvals">Pending approvals</h2>
            <Link to="/approvals" className="small">
              Approval center
            </Link>
          </div>
          {overview === null && !error && <Skeleton />}
          {overview?.approvals.length === 0 && (
            <div className="empty-state">Nothing is waiting for you. The assistant asks here before it acts.</div>
          )}
          {overview?.approvals.slice(0, 3).map((approval) => (
            <ApprovalCard key={approval.action_id} approval={approval} onDecided={load} showContext />
          ))}
          {overview && overview.approvals.length > 3 && (
            <Link to="/approvals" className="small">
              {overview.approvals.length - 3} more waiting…
            </Link>
          )}
        </section>

        <div className="stack">
          <section aria-labelledby="upcoming-tasks" className="card">
            <div className="section-title">
              <h2 id="upcoming-tasks">Upcoming tasks</h2>
              <Link to="/tasks" className="small">
                All tasks
              </Link>
            </div>
            {overview === null && !error && <Skeleton />}
            {overview && upcoming.length === 0 && <p className="muted">No open tasks. Enjoy the calm.</p>}
            <ul className="compact-list">
              {upcoming.map((task) => (
                <li key={task.id}>
                  <span className="compact-title">{task.title}</span>
                  <span className={task.due_date && task.due_date < today ? 'overdue small' : 'muted small'}>
                    {task.due_date ? formatDate(task.due_date) : 'No date'}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="recent-conversations" className="card">
            <div className="section-title">
              <h2 id="recent-conversations">Recent conversations</h2>
              <Link to="/chat" className="small">
                New chat
              </Link>
            </div>
            {overview === null && !error && <Skeleton />}
            {overview?.conversations.length === 0 && (
              <p className="muted">
                No conversations yet. <Link to="/chat">Ask the assistant something.</Link>
              </p>
            )}
            <ul className="compact-list">
              {overview?.conversations.slice(0, 5).map((conversation) => (
                <li key={conversation.id}>
                  <Link to={`/chat/${conversation.id}`} className="compact-title">
                    {conversation.title}
                  </Link>
                  <span className="muted small">
                    {STATUS_LABELS[conversation.agent_status]} · {relativeTime(conversation.updated_at)}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </div>
  )
}

type StatProps = { label: string; value: number | null; note?: string; tone?: 'warning' | 'danger'; to: string }

function Stat({ label, value, note, tone, to }: StatProps) {
  return (
    <Link to={to} className={`stat${tone ? ` stat-${tone}` : ''}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value ?? '–'}</span>
      {note && <span className="stat-note">{note}</span>}
    </Link>
  )
}

function Skeleton() {
  return (
    <div className="skeleton" role="status" aria-label="Loading">
      <span />
      <span />
    </div>
  )
}

function greeting(now: Date): string {
  const hour = now.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
}
