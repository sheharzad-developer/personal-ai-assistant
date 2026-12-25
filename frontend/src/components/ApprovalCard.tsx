import { useState } from 'react'
import { Link } from 'react-router'
import { api, errorMessage } from '../api/client'
import type { Approval, DecisionResponse } from '../api/types'
import { notifyApprovalsChanged } from '../lib/events'
import { formatDateTime, formatTime } from '../lib/format'
import StatusBadge from './StatusBadge'

const ACTION_LABELS: Record<string, string> = {
  send_email: 'Send email',
  create_calendar_event: 'Create calendar event',
  update_calendar_event: 'Update calendar event',
  delete_calendar_event: 'Delete calendar event',
  // older names
  create_event: 'Create calendar event',
  update_event: 'Update calendar event',
  delete_event: 'Delete calendar event',
}

const EVENT_TYPES = new Set(['create_calendar_event', 'update_calendar_event', 'create_event', 'update_event'])

type Props = {
  approval: Approval
  onDecided: (result: DecisionResponse) => void
  showContext?: boolean // show the date and a link to the conversation
}

/** Shows exactly what the assistant wants to do, with Approve and Decline buttons. */
export default function ApprovalCard({ approval, onDecided, showContext = false }: Props) {
  const [busy, setBusy] = useState<'approved' | 'declined' | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function decide(decision: 'approved' | 'declined') {
    setBusy(decision)
    setError(null)
    try {
      const result = await api.decide(approval.action_id, decision)
      notifyApprovalsChanged()
      onDecided(result)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(null)
    }
  }

  return (
    <section
      className={`approval-card approval-${approval.status}`}
      aria-label={`${ACTION_LABELS[approval.action_type] ?? approval.action_type}: ${approval.status}`}
    >
      <div className="approval-header">
        <span className="approval-type">{ACTION_LABELS[approval.action_type] ?? approval.action_type}</span>
        <StatusBadge status={approval.status} />
      </div>
      <p className="approval-summary">{approval.description}</p>
      <ActionDetails approval={approval} />
      {approval.status === 'pending' ? (
        <div className="approval-buttons">
          <button className="btn btn-primary" disabled={busy !== null} onClick={() => void decide('approved')}>
            {busy === 'approved' ? 'Approving…' : 'Approve'}
          </button>
          <button className="btn" disabled={busy !== null} onClick={() => void decide('declined')}>
            {busy === 'declined' ? 'Declining…' : 'Decline'}
          </button>
        </div>
      ) : (
        approval.result_message && <p className="approval-outcome">{approval.result_message}</p>
      )}
      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}
      {showContext && (
        <div className="approval-meta">
          <span>
            {approval.decided_at
              ? `Decided ${formatDateTime(approval.decided_at)}`
              : `Requested ${formatDateTime(approval.created_at)}`}
          </span>
          <Link to={`/chat/${approval.conversation_id}`}>Open conversation</Link>
        </div>
      )}
    </section>
  )
}

function ActionDetails({ approval }: { approval: Approval }) {
  const details = approval.details
  if (approval.action_type === 'send_email') {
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
  if (EVENT_TYPES.has(approval.action_type)) {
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
