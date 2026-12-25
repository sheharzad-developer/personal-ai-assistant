import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router'
import { api, errorMessage } from '../api/client'
import type { GoogleStatus, Memory, TaskPriority, Theme, User } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { formatDateTime } from '../lib/format'

export default function SettingsPage() {
  const { user, setUser } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const googleResult = searchParams.get('google') // set when Google sends the user back here
  if (!user) return null

  return (
    <div className="page">
      <header className="page-header">
        <h1>Settings</h1>
        <p className="muted">Your profile, preferences, account, what the assistant remembers, and connected accounts.</p>
      </header>
      {googleResult && <GoogleNotice result={googleResult} onClose={() => setSearchParams({})} />}
      <ProfileSection user={user} onSaved={setUser} />
      <PreferencesSection />
      <AccountSection user={user} />
      <MemorySection user={user} onSaved={setUser} />
      <GoogleSection />
    </div>
  )
}

const GOOGLE_NOTICES: Record<string, { tone: 'success' | 'error'; text: string }> = {
  connected: { tone: 'success', text: 'Your Google account is connected.' },
  denied: { tone: 'error', text: "Google access wasn't granted, so nothing was connected." },
  error: { tone: 'error', text: "Couldn't connect your Google account. Please try again." },
}

function GoogleNotice({ result, onClose }: { result: string; onClose: () => void }) {
  const notice = GOOGLE_NOTICES[result] ?? GOOGLE_NOTICES.error
  return (
    <div className={`notice notice-${notice.tone}`} role="status">
      <span>{notice.text}</span>
      <button className="btn btn-ghost btn-small" onClick={onClose}>
        Dismiss
      </button>
    </div>
  )
}

type SectionProps = { user: User; onSaved: (user: User) => void }

const THEMES: { value: Theme; label: string }[] = [
  { value: 'system', label: 'Match my device' },
  { value: 'light', label: 'Light' },
  { value: 'dark', label: 'Dark' },
]

function PreferencesSection() {
  const { settings, updateSettings } = useAuth()
  const [error, setError] = useState<string | null>(null)

  async function change(changes: { theme?: Theme; default_task_priority?: TaskPriority }) {
    setError(null)
    try {
      await updateSettings(changes)
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <section className="card" aria-labelledby="preferences-title">
      <h2 id="preferences-title">Preferences</h2>
      {settings === null ? (
        <p className="muted">Loading…</p>
      ) : (
        <>
          <fieldset className="field">
            <legend>Appearance</legend>
            <div className="segmented">
              {THEMES.map((theme) => (
                <label key={theme.value} className={settings.theme === theme.value ? 'active' : ''}>
                  <input
                    type="radio"
                    name="theme"
                    value={theme.value}
                    checked={settings.theme === theme.value}
                    onChange={() => void change({ theme: theme.value })}
                  />
                  {theme.label}
                </label>
              ))}
            </div>
          </fieldset>
          <div className="field">
            <label htmlFor="default-priority">Default priority for new tasks</label>
            <select
              id="default-priority"
              value={settings.default_task_priority}
              onChange={(event) => void change({ default_task_priority: event.target.value as TaskPriority })}
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </div>
        </>
      )}
      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}

function AccountSection({ user }: { user: User }) {
  const { replaceToken } = useAuth()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null)

  async function submit() {
    if (next !== confirm) {
      setResult({ ok: false, text: "The new passwords don't match." })
      return
    }
    setBusy(true)
    setResult(null)
    try {
      const response = await api.changePassword({ current_password: current, new_password: next })
      replaceToken(response.access_token)
      setCurrent('')
      setNext('')
      setConfirm('')
      setResult({ ok: true, text: 'Password changed. You were signed out on your other devices.' })
    } catch (err) {
      setResult({ ok: false, text: errorMessage(err) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="card" aria-labelledby="account-title">
      <h2 id="account-title">Account</h2>
      <p className="muted small">
        Signed in as <strong>{user.email}</strong> · member since {new Date(user.created_at).toLocaleDateString()}
      </p>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          void submit()
        }}
      >
        <div className="form-row">
          <div className="field">
            <label htmlFor="current-password">Current password</label>
            <input
              id="current-password"
              type="password"
              autoComplete="current-password"
              required
              value={current}
              onChange={(event) => setCurrent(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="new-password">New password</label>
            <input
              id="new-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={next}
              onChange={(event) => setNext(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="confirm-password">Confirm new password</label>
            <input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
            />
          </div>
        </div>
        <div className="form-actions">
          <button className="btn btn-primary" disabled={busy || !current || next.length < 8 || !confirm}>
            {busy ? 'Changing…' : 'Change password'}
          </button>
          {result && (
            <span className={result.ok ? 'success-text' : 'error-text'} role={result.ok ? 'status' : 'alert'}>
              {result.text}
            </span>
          )}
        </div>
      </form>
    </section>
  )
}

function ProfileSection({ user, onSaved }: SectionProps) {
  const [fullName, setFullName] = useState(user.full_name)
  const [timezone, setTimezone] = useState(user.timezone)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null)
  const timezones = useMemo(() => timeZoneOptions(timezone), [timezone])
  const deviceZone = Intl.DateTimeFormat().resolvedOptions().timeZone

  async function save() {
    setBusy(true)
    setResult(null)
    try {
      onSaved(await api.updateMe({ full_name: fullName, timezone }))
      setResult({ ok: true, text: 'Saved.' })
    } catch (err) {
      setResult({ ok: false, text: errorMessage(err) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <form
      className="card"
      onSubmit={(event) => {
        event.preventDefault()
        void save()
      }}
    >
      <h2>Profile</h2>
      <div className="form-row">
        <div className="field grow">
          <label htmlFor="settings-name">Name</label>
          <input
            id="settings-name"
            type="text"
            required
            maxLength={100}
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
          />
        </div>
        <div className="field grow">
          <label htmlFor="settings-timezone">Time zone</label>
          <select id="settings-timezone" value={timezone} onChange={(event) => setTimezone(event.target.value)}>
            {timezones.map((zone) => (
              <option key={zone} value={zone}>
                {zone.replaceAll('_', ' ')}
              </option>
            ))}
          </select>
        </div>
      </div>
      <p className="muted small">
        Signed in as {user.email}. The assistant uses your time zone when it schedules things.{' '}
        {deviceZone && deviceZone !== timezone && (
          <button type="button" className="link-button" onClick={() => setTimezone(deviceZone)}>
            Use this device's time zone ({deviceZone.replaceAll('_', ' ')})
          </button>
        )}
      </p>
      <div className="form-actions">
        <button className="btn btn-primary" disabled={busy}>
          {busy ? 'Saving…' : 'Save'}
        </button>
        {result && <span className={result.ok ? 'success-text' : 'error-text'}>{result.text}</span>}
      </div>
    </form>
  )
}

function timeZoneOptions(current: string): string[] {
  let zones: string[] = []
  try {
    zones = Intl.supportedValuesOf('timeZone')
  } catch {
    zones = []
  }
  return ['UTC', ...[...new Set([...zones, current])].filter((zone) => zone !== 'UTC').sort()]
}

function MemorySection({ user, onSaved }: SectionProps) {
  const [memories, setMemories] = useState<Memory[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .listMemories()
      .then(setMemories)
      .catch((err) => setError(errorMessage(err)))
  }, [])

  async function setEnabled(enabled: boolean) {
    setError(null)
    try {
      onSaved(await api.updateMe({ memory_enabled: enabled }))
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  async function remove(memory: Memory) {
    setError(null)
    try {
      await api.deleteMemory(memory.id)
      setMemories((list) => (list ?? []).filter((m) => m.id !== memory.id))
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  async function removeAll() {
    if (!window.confirm('Delete everything the assistant remembers about you?')) return
    setError(null)
    try {
      await api.deleteAllMemories()
      setMemories([])
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <section className="card">
      <div className="section-title">
        <h2>Memory</h2>
        {memories && memories.length > 0 && (
          <button className="btn btn-ghost btn-small btn-danger" onClick={() => void removeAll()}>
            Delete all
          </button>
        )}
      </div>
      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={user.memory_enabled}
          onChange={(event) => void setEnabled(event.target.checked)}
        />
        Let the assistant remember things I tell it
      </label>
      <p className="muted small">
        Say “Remember that…” in the chat. When this is off, nothing new is saved and the assistant ignores what's
        below.
      </p>
      {error && <p className="error-text">{error}</p>}
      {memories === null && !error && <p className="muted">Loading…</p>}
      {memories?.length === 0 && <p className="muted">Nothing remembered yet.</p>}
      {memories && memories.length > 0 && (
        <ul className="memory-list">
          {memories.map((memory) => (
            <li key={memory.id} className="memory-item">
              <div>
                <div>{memory.content}</div>
                <div className="muted small">{formatDateTime(memory.created_at)}</div>
              </div>
              <button className="btn btn-ghost btn-small btn-danger" onClick={() => void remove(memory)}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

const SCOPE_LABELS: Record<string, string> = {
  openid: 'Confirm who you are',
  email: 'See your email address',
  'https://www.googleapis.com/auth/userinfo.email': 'See your email address',
  'https://www.googleapis.com/auth/gmail.readonly': 'Read your email',
  'https://www.googleapis.com/auth/gmail.send': 'Send email (only after you approve each one)',
  'https://www.googleapis.com/auth/calendar.events': 'See and edit your calendar events',
}

function GoogleSection() {
  const [status, setStatus] = useState<GoogleStatus | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api
      .googleStatus()
      .then(setStatus)
      .catch((err) => setError(errorMessage(err)))
  }, [])

  async function connect() {
    setBusy(true)
    setError(null)
    try {
      const { authorization_url } = await api.googleConnect()
      window.location.assign(authorization_url) // Google sends the user back to this page
    } catch (err) {
      setError(errorMessage(err))
      setBusy(false)
    }
  }

  async function disconnect() {
    if (!window.confirm('Disconnect your Google account? The assistant will lose access to Gmail and Calendar.')) return
    setBusy(true)
    setError(null)
    try {
      await api.googleDisconnect()
      setStatus((current) => current && { ...current, connected: false, google_email: null, scopes: [], connected_at: null })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const permissions = [...new Set((status?.scopes ?? []).map((scope) => SCOPE_LABELS[scope] ?? scope))]

  return (
    <section className="card">
      <h2>Google account</h2>
      {status === null && !error && <p className="muted">Loading…</p>}
      {status?.connected && (
        <>
          <p>
            Connected as <strong>{status.google_email ?? 'your Google account'}</strong>
            {status.connected_at && <span className="muted"> since {formatDateTime(status.connected_at)}</span>}.
          </p>
          <p className="muted small">The assistant can:</p>
          <ul className="scope-list">
            {permissions.map((permission) => (
              <li key={permission}>{permission}</li>
            ))}
          </ul>
          <button className="btn btn-danger" disabled={busy} onClick={() => void disconnect()}>
            Disconnect
          </button>
        </>
      )}
      {status && !status.connected && status.configured && (
        <>
          <p className="muted">
            Connect Gmail and Google Calendar so the assistant can read your email, check your schedule and, with your
            approval, send emails and create events.
          </p>
          <button className="btn btn-primary" disabled={busy} onClick={() => void connect()}>
            {busy ? 'Opening Google…' : 'Connect Google account'}
          </button>
        </>
      )}
      {status && !status.connected && !status.configured && (
        <p className="muted">
          Not available yet: the server needs Google OAuth credentials (GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in
          backend/.env). See the README.
        </p>
      )}
      {error && <p className="error-text">{error}</p>}
    </section>
  )
}
