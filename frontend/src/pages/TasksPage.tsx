import { useEffect, useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { Task, TaskInput, TaskPriority, TaskStatus } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { formatDate, todayIso } from '../lib/format'

type Filter = 'all' | TaskStatus

const STATUS_LABELS: Record<TaskStatus, string> = { todo: 'To do', in_progress: 'In progress', done: 'Done' }
const PRIORITY_LABELS: Record<TaskPriority, string> = { low: 'Low', medium: 'Medium', high: 'High' }
const PRIORITY_TONES: Record<TaskPriority, string> = { low: 'neutral', medium: 'primary', high: 'danger' }
const FILTERS: Filter[] = ['all', 'todo', 'in_progress', 'done']

export default function TasksPage() {
  const [tasks, setTasks] = useState<Task[] | null>(null)
  const [filter, setFilter] = useState<Filter>('all')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    api
      .listTasks()
      .then((list) => {
        if (!ignore) setTasks(list)
      })
      .catch((err) => {
        if (!ignore) setError(errorMessage(err))
      })
    return () => {
      ignore = true
    }
  }, [])

  async function createTask(input: TaskInput) {
    const task = await api.createTask(input)
    // The filter keeps a task from showing twice if a list reload already brought it in.
    setTasks((list) => [task, ...(list ?? []).filter((t) => t.id !== task.id)])
  }

  async function updateTask(id: string, changes: Partial<TaskInput>): Promise<boolean> {
    setError(null)
    try {
      const task = await api.updateTask(id, changes)
      setTasks((list) => (list ?? []).map((t) => (t.id === id ? task : t)))
      return true
    } catch (err) {
      setError(errorMessage(err))
      return false
    }
  }

  async function deleteTask(task: Task) {
    if (!window.confirm(`Delete “${task.title}”?`)) return
    setError(null)
    try {
      await api.deleteTask(task.id)
      setTasks((list) => (list ?? []).filter((t) => t.id !== task.id))
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  const sorted = sortTasks(tasks ?? [])
  const visible = filter === 'all' ? sorted : sorted.filter((t) => t.status === filter)
  const count = (f: Filter) => (f === 'all' ? sorted.length : sorted.filter((t) => t.status === f).length)

  return (
    <div className="page">
      <header className="page-header">
        <h1>Tasks</h1>
        <p className="muted">Your to-do list. Only you can see your tasks.</p>
      </header>

      {/* Adding waits for the first load, so a slow list response can't overwrite a new task. */}
      <NewTaskForm onCreate={createTask} ready={tasks !== null} />
      {error && <p className="error-text">{error}</p>}

      <div className="tabs" role="tablist">
        {FILTERS.map((f) => (
          <button
            key={f}
            role="tab"
            aria-selected={filter === f}
            className={`tab${filter === f ? ' active' : ''}`}
            onClick={() => setFilter(f)}
          >
            {f === 'all' ? 'All' : STATUS_LABELS[f]}
            <span className="tab-count">{count(f)}</span>
          </button>
        ))}
      </div>

      {tasks === null && !error && <p className="muted">Loading tasks…</p>}
      {tasks !== null && visible.length === 0 && (
        <div className="empty-state">
          {filter === 'all' ? 'No tasks yet. Add your first one above.' : 'Nothing here.'}
        </div>
      )}
      <div className="task-list">
        {visible.map((task) =>
          editingId === task.id ? (
            <TaskEditor
              key={task.id}
              task={task}
              onCancel={() => setEditingId(null)}
              onSave={async (changes) => {
                if (await updateTask(task.id, changes)) setEditingId(null)
              }}
            />
          ) : (
            <TaskRow
              key={task.id}
              task={task}
              onStatusChange={(status) => void updateTask(task.id, { status })}
              onEdit={() => setEditingId(task.id)}
              onDelete={() => void deleteTask(task)}
            />
          ),
        )}
      </div>
    </div>
  )
}

/** Open tasks first, then by due date (no date last), newest first. */
function sortTasks(tasks: Task[]): Task[] {
  return [...tasks].sort((a, b) => {
    if ((a.status === 'done') !== (b.status === 'done')) return a.status === 'done' ? 1 : -1
    if (a.due_date !== b.due_date) {
      if (a.due_date === null) return 1
      if (b.due_date === null) return -1
      return a.due_date < b.due_date ? -1 : 1
    }
    return b.created_at.localeCompare(a.created_at)
  })
}

type NewTaskFormProps = { onCreate: (input: TaskInput) => Promise<void>; ready: boolean }

function NewTaskForm({ onCreate, ready }: NewTaskFormProps) {
  const { settings } = useAuth()
  const defaultPriority = settings?.default_task_priority ?? 'medium'
  const [title, setTitle] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [chosenPriority, setPriority] = useState<TaskPriority | null>(null) // null = the default from Settings
  const priority = chosenPriority ?? defaultPriority
  const [description, setDescription] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit() {
    if (!ready || !title.trim()) return
    setBusy(true)
    setError(null)
    const sent = { title, dueDate, priority: chosenPriority, description }
    try {
      await onCreate({ title, priority, due_date: dueDate || null, description: description.trim() || null })
      // Clear only what was sent: the user may have started typing the next task meanwhile.
      setTitle((current) => (current === sent.title ? '' : current))
      setDueDate((current) => (current === sent.dueDate ? '' : current))
      setPriority((current) => (current === sent.priority ? null : current))
      setDescription((current) => (current === sent.description ? '' : current))
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form
      className="card"
      onSubmit={(event) => {
        event.preventDefault()
        void submit()
      }}
    >
      <div className="form-row">
        <div className="field grow">
          <label htmlFor="new-task-title">New task</label>
          <input
            id="new-task-title"
            type="text"
            placeholder="e.g. Prepare the board slides"
            required
            maxLength={200}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="new-task-due">Due date</label>
          <input id="new-task-due" type="date" value={dueDate} onChange={(event) => setDueDate(event.target.value)} />
        </div>
        <div className="field">
          <label htmlFor="new-task-priority">Priority</label>
          <PrioritySelect id="new-task-priority" value={priority} onChange={setPriority} />
        </div>
      </div>
      <div className="field">
        <label htmlFor="new-task-notes">Notes (optional)</label>
        <textarea
          id="new-task-notes"
          rows={2}
          maxLength={5000}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
        />
      </div>
      {error && <p className="error-text">{error}</p>}
      <button className="btn btn-primary" disabled={!ready || busy || !title.trim()}>
        {busy ? 'Adding…' : 'Add task'}
      </button>
    </form>
  )
}

type TaskRowProps = {
  task: Task
  onStatusChange: (status: TaskStatus) => void
  onEdit: () => void
  onDelete: () => void
}

function TaskRow({ task, onStatusChange, onEdit, onDelete }: TaskRowProps) {
  const overdue = task.due_date !== null && task.status !== 'done' && task.due_date < todayIso()
  return (
    <div className={`task-row${task.status === 'done' ? ' task-done' : ''}`}>
      <select
        aria-label={`Status of ${task.title}`}
        value={task.status}
        onChange={(event) => onStatusChange(event.target.value as TaskStatus)}
      >
        {Object.entries(STATUS_LABELS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      <div className="task-main">
        <div className="task-title">{task.title}</div>
        {task.description && <p className="task-description">{task.description}</p>}
        <div className="task-meta">
          <span className={`badge badge-${PRIORITY_TONES[task.priority]}`}>
            {PRIORITY_LABELS[task.priority]} priority
          </span>
          {task.due_date && (
            <span className={overdue ? 'overdue' : undefined}>
              {overdue ? 'Overdue since ' : 'Due '}
              {formatDate(task.due_date)}
            </span>
          )}
        </div>
      </div>
      <div className="task-actions">
        <button className="btn btn-ghost btn-small" onClick={onEdit}>
          Edit
        </button>
        <button className="btn btn-ghost btn-small btn-danger" onClick={onDelete}>
          Delete
        </button>
      </div>
    </div>
  )
}

type TaskEditorProps = {
  task: Task
  onSave: (changes: Partial<TaskInput>) => Promise<void>
  onCancel: () => void
}

function TaskEditor({ task, onSave, onCancel }: TaskEditorProps) {
  const [title, setTitle] = useState(task.title)
  const [description, setDescription] = useState(task.description ?? '')
  const [dueDate, setDueDate] = useState(task.due_date ?? '')
  const [priority, setPriority] = useState<TaskPriority>(task.priority)
  const [busy, setBusy] = useState(false)

  async function submit() {
    setBusy(true)
    await onSave({ title, priority, due_date: dueDate || null, description: description.trim() || null })
    setBusy(false)
  }

  return (
    <form
      className="task-row task-edit"
      onSubmit={(event) => {
        event.preventDefault()
        void submit()
      }}
    >
      <div className="task-main">
        <div className="form-row">
          <div className="field grow">
            <label htmlFor={`title-${task.id}`}>Title</label>
            <input
              id={`title-${task.id}`}
              type="text"
              required
              maxLength={200}
              value={title}
              onChange={(event) => setTitle(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor={`due-${task.id}`}>Due date</label>
            <input
              id={`due-${task.id}`}
              type="date"
              value={dueDate}
              onChange={(event) => setDueDate(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor={`priority-${task.id}`}>Priority</label>
            <PrioritySelect id={`priority-${task.id}`} value={priority} onChange={setPriority} />
          </div>
        </div>
        <div className="field">
          <label htmlFor={`notes-${task.id}`}>Notes</label>
          <textarea
            id={`notes-${task.id}`}
            rows={2}
            maxLength={5000}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
        </div>
        <div className="form-actions">
          <button className="btn btn-primary btn-small" disabled={busy || !title.trim()}>
            {busy ? 'Saving…' : 'Save'}
          </button>
          <button type="button" className="btn btn-ghost btn-small" onClick={onCancel}>
            Cancel
          </button>
        </div>
      </div>
    </form>
  )
}

function PrioritySelect({ id, value, onChange }: { id: string; value: TaskPriority; onChange: (p: TaskPriority) => void }) {
  return (
    <select id={id} value={value} onChange={(event) => onChange(event.target.value as TaskPriority)}>
      {Object.entries(PRIORITY_LABELS).map(([option, label]) => (
        <option key={option} value={option}>
          {label}
        </option>
      ))}
    </select>
  )
}
