// A tiny app-wide signal: "the list of pending approvals may have changed",
// so the sidebar badge can refresh itself.
const APPROVALS_CHANGED = 'approvals-changed'

export function notifyApprovalsChanged() {
  window.dispatchEvent(new Event(APPROVALS_CHANGED))
}

export function onApprovalsChanged(handler: () => void): () => void {
  window.addEventListener(APPROVALS_CHANGED, handler)
  return () => window.removeEventListener(APPROVALS_CHANGED, handler)
}
