import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { api, errorMessage } from '../api/client'
import type { AgentStatus, Conversation, DecisionResponse, Message } from '../api/types'
import ApprovalCard from '../components/ApprovalCard'
import PlanSteps from '../components/PlanSteps'
import StatusBadge from '../components/StatusBadge'
import { notifyApprovalsChanged } from '../lib/events'
import { relativeTime } from '../lib/format'

const SUGGESTIONS = [
  'Send an email to sam@example.com about the Q3 budget',
  'Schedule a meeting with ali@example.com about the product launch',
  'Remember that I prefer morning meetings',
]

const STATUS_TEXT: Record<AgentStatus, string> = {
  idle: 'Ready',
  running: 'Working on it…',
  completed: 'Done',
  pending_approval: 'Waiting for your approval',
  failed: 'Something went wrong',
}

// The messages on screen and which conversation they belong to (null = a new chat).
type Thread = { id: string | null; messages: Message[] }

export default function ChatPage() {
  const { conversationId } = useParams()
  const currentId = conversationId ?? null
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [conversations, setConversations] = useState<Conversation[]>([])
  const [thread, setThread] = useState<Thread>({ id: null, messages: [] })
  const [loadError, setLoadError] = useState<{ id: string; message: string } | null>(null)
  // A prompt can be passed in from the dashboard: /chat?prompt=...
  const [draft, setDraft] = useState(() => searchParams.get('prompt') ?? '')
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState<string | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)
  const composerRef = useRef<HTMLTextAreaElement>(null)

  const messages = thread.id === currentId ? thread.messages : []
  const failedToLoad = currentId !== null && loadError?.id === currentId ? loadError.message : null
  const loading = currentId !== null && thread.id !== currentId && failedToLoad === null
  const currentConversation = conversations.find((c) => c.id === currentId) ?? null
  const agentStatus: AgentStatus = sending ? 'running' : (currentConversation?.agent_status ?? 'idle')

  // Several list requests can be in flight at once; only the newest one may update the list.
  const listRequest = useRef(0)
  const refreshConversations = useCallback(() => {
    const request = ++listRequest.current
    api
      .listConversations()
      .then((list) => {
        if (request === listRequest.current) setConversations(list)
      })
      .catch(() => {})
  }, [])

  useEffect(() => {
    refreshConversations()
  }, [refreshConversations])

  // Load the conversation in the URL, unless it's already on screen.
  useEffect(() => {
    if (currentId === null || thread.id === currentId) return
    let cancelled = false
    api
      .getConversation(currentId)
      .then((detail) => {
        if (!cancelled) setThread({ id: detail.id, messages: detail.messages })
      })
      .catch((err) => {
        if (!cancelled) setLoadError({ id: currentId, message: errorMessage(err) })
      })
    return () => {
      cancelled = true
    }
  }, [currentId, thread.id])

  // A prompt from the dashboard: focus the composer with the cursor after the text, ready to finish it.
  const hasPrompt = searchParams.has('prompt')
  useEffect(() => {
    const box = composerRef.current
    if (!hasPrompt || !box) return
    box.focus()
    box.setSelectionRange(box.value.length, box.value.length)
  }, [hasPrompt])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages.length, sending])

  async function send(text: string) {
    const message = text.trim()
    if (!message || sending || loading) return
    const earlier = messages
    const optimistic: Message = {
      id: `sending-${Date.now()}`,
      role: 'user',
      content: message,
      plan: null,
      status: null,
      approval: null,
      created_at: new Date().toISOString(),
    }
    setSending(true)
    setSendError(null)
    setDraft('')
    setThread({ id: currentId, messages: [...earlier, optimistic] })
    try {
      const result = await api.sendMessage({ message, conversation_id: currentId })
      setThread({ id: result.conversation_id, messages: [...earlier, result.user_message, result.assistant_message] })
      if (result.pending_approval) notifyApprovalsChanged()
      if (result.conversation_id !== currentId) navigate(`/chat/${result.conversation_id}`, { replace: true })
      refreshConversations()
    } catch (err) {
      setThread({ id: currentId, messages: earlier })
      setDraft(message)
      setSendError(errorMessage(err))
    } finally {
      setSending(false)
    }
  }

  function handleDecided(result: DecisionResponse) {
    setThread((current) =>
      // The user may have switched conversations while the decision was being saved.
      current.id !== result.approval.conversation_id
        ? current
        : {
            ...current,
            messages: [
              ...current.messages.map((m) =>
                m.approval?.action_id === result.approval.action_id ? { ...m, approval: result.approval } : m,
              ),
              result.assistant_message,
            ],
          },
    )
    refreshConversations()
  }

  function startNewChat() {
    setThread({ id: null, messages: [] })
    setSendError(null)
    navigate('/chat')
  }

  async function removeConversation(conversation: Conversation) {
    if (!window.confirm(`Delete “${conversation.title}”? This also removes its pending approvals.`)) return
    try {
      await api.deleteConversation(conversation.id)
      listRequest.current++ // a list response already on its way could still include it
      setConversations((list) => list.filter((c) => c.id !== conversation.id))
      notifyApprovalsChanged()
      if (conversation.id === currentId) startNewChat()
    } catch (err) {
      window.alert(errorMessage(err))
    }
  }

  return (
    <div className="chat-layout">
      <aside className="conversation-list">
        <button className="btn btn-primary btn-block" onClick={startNewChat}>
          + New chat
        </button>
        {conversations.length === 0 && <p className="muted small">No conversations yet.</p>}
        {conversations.map((conversation) => (
          <div
            key={conversation.id}
            className={`conversation-item${conversation.id === currentId ? ' active' : ''}`}
          >
            <Link to={`/chat/${conversation.id}`}>
              <span className="conversation-title">{conversation.title}</span>
              <span className="conversation-date">{relativeTime(conversation.updated_at)}</span>
            </Link>
            <button
              className="btn btn-ghost btn-small"
              title="Delete conversation"
              aria-label={`Delete ${conversation.title}`}
              onClick={() => void removeConversation(conversation)}
            >
              ✕
            </button>
          </div>
        ))}
      </aside>

      <section className="chat-panel" aria-label="Conversation">
        {currentConversation && (
          <header className="chat-header">
            <h1 className="chat-title">{currentConversation.title}</h1>
            <span className={`agent-status agent-${agentStatus}`} role="status">
              {STATUS_TEXT[agentStatus]}
            </span>
          </header>
        )}
        <div className="messages" role="log" aria-live="polite" aria-busy={sending}>
          {loading && <p className="muted center">Loading conversation…</p>}
          {failedToLoad && (
            <p className="error-text center" role="alert">
              {failedToLoad}
            </p>
          )}
          {!loading && !failedToLoad && messages.length === 0 && (
            <div className="chat-welcome">
              <h1>How can I help?</h1>
              <p className="muted">
                I can draft emails, schedule meetings and remember things for you. I'll always ask before
                sending or changing anything.
              </p>
              <div className="suggestions">
                {SUGGESTIONS.map((suggestion) => (
                  <button key={suggestion} className="btn" onClick={() => void send(suggestion)}>
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((message) => (
            <MessageBubble key={message.id} message={message} onDecided={handleDecided} />
          ))}
          {sending && (
            <div className="message message-assistant">
              <div className="bubble typing">Thinking…</div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {sendError && (
          <p className="error-text composer-error" role="alert">
            {sendError}
          </p>
        )}
        <form
          className="composer"
          onSubmit={(event) => {
            event.preventDefault()
            void send(draft)
          }}
        >
          <textarea
            ref={composerRef}
            aria-label="Message"
            placeholder="Ask your assistant… (Enter to send, Shift+Enter for a new line)"
            rows={2}
            maxLength={4000}
            value={draft}
            disabled={sending || loading}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault()
                void send(draft)
              }
            }}
          />
          <button className="btn btn-primary" disabled={sending || loading || !draft.trim()}>
            Send
          </button>
        </form>
      </section>
    </div>
  )
}

function MessageBubble({ message, onDecided }: { message: Message; onDecided: (result: DecisionResponse) => void }) {
  // Replies that report an approval outcome (or a failure) get a status badge.
  const outcome = message.role === 'assistant' && !message.approval ? message.status : null
  return (
    <div className={`message message-${message.role}`}>
      <div className="bubble">
        <p className="message-text">{message.content}</p>
        {message.plan && message.plan.length > 0 && (
          <PlanSteps steps={message.plan} approvalStatus={message.approval?.status} />
        )}
        {message.approval && <ApprovalCard approval={message.approval} onDecided={onDecided} />}
        {outcome && outcome !== 'completed' && <StatusBadge status={outcome} />}
      </div>
    </div>
  )
}
