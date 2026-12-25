import { useState } from 'react'
import { Link } from 'react-router'
import { api, errorMessage } from '../api/client'
import type { Action, DecisionResponse } from '../api/types'
import { notifyApprovalsChanged } from '../lib/events'
import { formatDateTime, formatTime } from '../lib/format'
import StatusBadge from './StatusBadge'

const ACTION_LABELS: Record<string, string> = {
  send_email: 'Send email',
  create_event: 'Create calendar event',
  update_event: 'Update calendar event',
  delete_event: 'Delete calendar event',
}

type Props = {
  action: Action
  onDecided: (result: DecisionResponse) => void
  showContext?: boolean // show the date and a link to the conversation
}

/** Shows exactly what the assistant wants to do, with Approve and Decline buttons. */
export default function ApprovalCard({ action, onDecided, showContext = false }: Props) {
  const [busy, setBusy] = useState<'approved' | 'declined' | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function decide(decision: 'approved' | 'declined') {
    setBusy(decision)
    setError(null)
    try {
      const result = await api.decide(action.id, decision)
      notifyApprovalsChanged()
      onDecided(result)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className={`approval-card approval-${action.status}`}>
      <div className="approval-header">
        <span className="approval-type">{ACTION_LABELS[action.type] ?? action.type}</span>
        <StatusBadge status={action.status} />
      </div>
      <p className="approval-summary">{action.summary}</p>
      <ActionDetails action={action} />
      {action.status === 'pending' ? (
        <div className="approval-buttons">
          <button className="btn btn-primary" disabled={busy !== null} onClick={() => void decide('approved')}>
            {busy === 'approved' ? 'Approving…' : 'Approve'}
          </button>
          <button className="btn" disabled={busy !== null} onClick={() => void decide('declined')}>
            {busy === 'declined' ? 'Declining…' : 'Decline'}
          </button>
        </div>
      ) : (
        action.outcome_message && <p className="approval-outcome">{action.outcome_message}</p>
      )}
      {error && <p className="error-text">{error}</p>}
      {showContext && (
        <div className="approval-meta">
          <span>
            {action.decided_at
              ? `Decided ${formatDateTime(action.decided_at)}`
              : `Requested ${formatDateTime(action.created_at)}`}
          </span>
          <Link to={`/chat/${action.conversation_id}`}>Open conversation</Link>
        </div>
      )}
    </div>
  )
}

function ActionDetails({ action }: { action: Action }) {
  const details = action.details
  if (action.type === 'send_email') {
    return (
      <dl className="details">
        <dt>To</dt>
        <dd>{list(details.to)}</dd>
        {list(details.cc) && (
          <>
            <dt>Cc</dt>
            <dd>{list(details.cc)}</dd>
          </>
        )}
        <dt>Subject</dt>
        <dd>{text(details.subject)}</dd>
        <dt>Message</dt>
        <dd>
          <pre className="email-body">{text(details.body)}</pre>
        </dd>
      </dl>
    )
  }
  if (action.type === 'create_event' || action.type === 'update_event') {
    return (
      <dl className="details">
        <dt>Title</dt>
        <dd>{text(details.title)}</dd>
        <dt>When</dt>
        <dd>{eventTime(details.start, details.end)}</dd>
        {list(details.attendees) && (
          <>
            <dt>Guests</dt>
            <dd>{list(details.attendees)}</dd>
          </>
        )}
        {text(details.location) && (
          <>
            <dt>Where</dt>
            <dd>{text(details.location)}</dd>
          </>
        )}
        {text(details.description) && (
          <>
            <dt>Notes</dt>
            <dd>{text(details.description)}</dd>
          </>
        )}
      </dl>
    )
  }
  // Unknown action types: show the raw details so nothing is hidden from the user.
  return <pre className="details-json">{JSON.stringify(details, null, 2)}</pre>
}

function text(value: unknown): string {
  if (typeof value === 'string') return value
  return value === null || value === undefined ? '' : String(value)
}

function list(value: unknown): string {
  return Array.isArray(value) ? value.map((item) => text(item)).join(', ') : text(value)
}

function eventTime(start: unknown, end: unknown): string {
  if (typeof start !== 'string') return ''
  return typeof end === 'string' ? `${formatDateTime(start)} – ${formatTime(end)}` : formatDateTime(start)
}
