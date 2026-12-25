const STATUSES: Record<string, { label: string; tone: string }> = {
  pending: { label: 'Waiting for approval', tone: 'warning' },
  awaiting_approval: { label: 'Waiting for approval', tone: 'warning' },
  executed: { label: 'Done', tone: 'success' },
  declined: { label: 'Declined', tone: 'neutral' },
  failed: { label: 'Failed', tone: 'danger' },
}

export default function StatusBadge({ status }: { status: string }) {
  const { label, tone } = STATUSES[status] ?? { label: status, tone: 'neutral' }
  return <span className={`badge badge-${tone}`}>{label}</span>
}
