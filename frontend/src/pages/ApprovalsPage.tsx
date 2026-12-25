import { useCallback, useEffect, useRef, useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { Approval } from '../api/types'
import ApprovalCard from '../components/ApprovalCard'

export default function ApprovalsPage() {
  const [pending, setPending] = useState<Approval[] | null>(null)
  const [history, setHistory] = useState<Approval[]>([])
  const [error, setError] = useState<string | null>(null)

  // Quick decisions can overlap their reloads; only the newest reload may update the page.
  const latestLoad = useRef(0)
  const load = useCallback(() => {
    const request = ++latestLoad.current
    Promise.all([api.listApprovals('pending'), api.listApprovals('decided')])
      .then(([waiting, decided]) => {
        if (request !== latestLoad.current) return
        setPending(waiting)
        setHistory(decided)
      })
      .catch((err) => {
        if (request === latestLoad.current) setError(errorMessage(err))
      })
  }, [])

  useEffect(() => {
    load()
  }, [load])

  return (
    <div className="page">
      <header className="page-header">
        <h1>Approvals</h1>
        <p className="muted">
          The assistant never sends, creates or deletes anything until you approve it, here or in the chat.
        </p>
      </header>
      {error && <p className="error-text">{error}</p>}

      <section className="stack">
        <h2>Waiting for you</h2>
        {pending === null && !error && <p className="muted">Loading…</p>}
        {pending?.length === 0 && <div className="empty-state">Nothing is waiting for your approval.</div>}
        {pending?.map((approval) => (
          <ApprovalCard key={approval.action_id} approval={approval} onDecided={load} showContext />
        ))}
      </section>

      <section className="stack">
        <h2>History</h2>
        {history.length === 0 ? (
          <p className="muted">No decisions yet.</p>
        ) : (
          history.map((approval) => <ApprovalCard key={approval.action_id} approval={approval} onDecided={load} showContext />)
        )}
      </section>
    </div>
  )
}
