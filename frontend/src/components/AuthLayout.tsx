import type { ReactNode } from 'react'

type Props = { title: string; subtitle: string; children: ReactNode }

export default function AuthLayout({ title, subtitle, children }: Props) {
  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="brand">
          <span className="brand-mark">EA</span>Executive Assistant
        </div>
        <h1>{title}</h1>
        <p className="muted">{subtitle}</p>
        {children}
      </div>
    </div>
  )
}
