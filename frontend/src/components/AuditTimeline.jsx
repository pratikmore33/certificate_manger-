const ACTION_BADGE = {
  SUBMITTED: 'badge-pending',
  APPROVED: 'badge-approved',
  REJECTED: 'badge-rejected',
  PROGRESS_UPDATED: 'badge-in-progress',
  COMPLETED: 'badge-completed',
  AI_VERIFIED: 'badge-pending-review',
  REIMBURSEMENT_SUBMITTED: 'badge-pending-review',
  REIMBURSEMENT_APPROVED: 'badge-approved',
  REIMBURSEMENT_REJECTED: 'badge-rejected',
  COMMENTED: 'badge-pending',
}

function fmt(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('en-IN', {
    day: 'numeric', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

export default function AuditTimeline({ logs }) {
  if (!logs || logs.length === 0) return <p className="state">No audit history.</p>

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {logs.map((log) => (
        <div key={log.id} style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
          <div style={{ paddingTop: 2, flexShrink: 0 }}>
            <span className={`badge ${ACTION_BADGE[log.action] ?? 'badge-pending'}`} style={{ fontSize: 10 }}>
              {log.action.replace(/_/g, ' ')}
            </span>
          </div>
          <div style={{ flex: 1 }}>
            {log.comment && (
              <div style={{ fontSize: 13 }}>"{log.comment}"</div>
            )}
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
              {log.actor_id ? `User #${log.actor_id}` : 'System'} · {fmt(log.created_at)}
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
