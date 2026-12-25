import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { onApprovalsChanged } from '../lib/events'

export default function Layout() {
  const { user, logout } = useAuth()
  const { pathname } = useLocation()
  const [pendingCount, setPendingCount] = useState(0)

  // Keep the "waiting for approval" badge up to date.
  useEffect(() => {
    let cancelled = false
    let latest = 0 // overlapping refreshes: only the newest may set the count
    const refresh = () => {
      const request = ++latest
      api
        .listApprovals('pending')
        .then((items) => {
          if (!cancelled && request === latest) setPendingCount(items.length)
        })
        .catch(() => {})
    }
    refresh()
    const stopListening = onApprovalsChanged(refresh)
    return () => {
      cancelled = true
      stopListening()
    }
  }, [pathname])

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">EA</span>Executive Assistant
        </div>
        <nav aria-label="Main">
          <NavLink to="/" end className="nav-link">
            Dashboard
          </NavLink>
          <NavLink to="/chat" className="nav-link">
            Assistant
          </NavLink>
          <NavLink to="/tasks" className="nav-link">
            Tasks
          </NavLink>
          <NavLink to="/approvals" className="nav-link">
            Approvals
            {pendingCount > 0 && (
              <span className="nav-badge" aria-label={`${pendingCount} waiting`}>
                {pendingCount}
              </span>
            )}
          </NavLink>
          <NavLink to="/settings" className="nav-link">
            Settings
          </NavLink>
        </nav>
        <div className="sidebar-footer">
          <div className="user-name">{user?.full_name}</div>
          <div className="user-email">{user?.email}</div>
          <button className="btn btn-ghost btn-small" onClick={() => void logout()}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="main" id="main-content" tabIndex={-1}>
        <Outlet />
      </main>
    </div>
  )
}
