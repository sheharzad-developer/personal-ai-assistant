import type { ApprovalStatus, PlanStep } from '../api/types'

type DisplayStatus = PlanStep['status'] | 'skipped'

const ICONS: Record<DisplayStatus, string> = { done: '✓', waiting: '⏳', pending: '○', failed: '✕', skipped: '–' }

// Once the user has decided, the step that was waiting for approval shows the outcome.
const AFTER_DECISION: Record<ApprovalStatus, DisplayStatus> = {
  pending: 'waiting',
  executed: 'done',
  declined: 'skipped',
  failed: 'failed',
}

type Props = { steps: PlanStep[]; approvalStatus?: ApprovalStatus }

export default function PlanSteps({ steps, approvalStatus }: Props) {
  return (
    <div className="plan">
      <div className="plan-title">Plan</div>
      <ol>
        {steps.map((step, index) => {
          const status = step.status === 'waiting' && approvalStatus ? AFTER_DECISION[approvalStatus] : step.status
          return (
            <li key={index} className={`plan-step plan-${status}`}>
              <span className="plan-icon" aria-hidden="true">
                {ICONS[status]}
              </span>
              <span>{step.description}</span>
              {step.tool && <span className="plan-tool">{step.tool}</span>}
            </li>
          )
        })}
      </ol>
    </div>
  )
}
