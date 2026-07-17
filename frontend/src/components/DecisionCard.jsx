import { useState } from 'react'
import { decideRequest, getEmployeeContext } from '../api/client'
import EmployeeContextPanel from './EmployeeContextPanel'
import AuditTimeline from './AuditTimeline'
import ReimbursementReviewPanel from './ReimbursementReviewPanel'

const STATUS_BADGE = {
  PENDING: 'badge-pending',
  APPROVED: 'badge-approved',
  REJECTED: 'badge-rejected',
}

function fmt(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export default function DecisionCard({ req, onRefresh }) {
  const [action, setAction] = useState(null) // 'APPROVED' | 'REJECTED' | null
  const [comment, setComment] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [context, setContext] = useState(null)
  const [contextLoading, setContextLoading] = useState(false)
  const [showAudit, setShowAudit] = useState(false)

  async function loadContext() {
    if (context) { setContext(null); return }
    setContextLoading(true)
    try {
      const data = await getEmployeeContext(req.id)
      setContext(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setContextLoading(false)
    }
  }

  async function handleDecide() {
    if (!comment.trim()) { setError('Comment is required'); return }
    setError(null)
    setSubmitting(true)
    try {
      await decideRequest(req.id, { status: action, decision_comment: comment.trim() })
      onRefresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const isPending = req.status === 'PENDING'

  return (
    <div className="card" style={{ marginBottom: 12 }} data-testid="decision-card">
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 15 }}>{req.cert_name}</div>
          <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>{req.provider}</div>
        </div>
        <span className={`badge ${STATUS_BADGE[req.status] ?? 'badge-pending'}`}>{req.status}</span>
      </div>

      {/* Employee + meta */}
      <div style={{ marginTop: 8, fontSize: 13 }}>
        <strong>{req.employee?.name}</strong>
        <span style={{ color: 'var(--text-muted)', marginLeft: 8 }}>
          {req.employee?.job_role?.replace(/_/g, ' ')}
        </span>
      </div>

      <div style={{ marginTop: 6, fontSize: 13, color: 'var(--text-muted)' }}>
        {req.justification}
      </div>

      <div style={{ marginTop: 8, display: 'flex', gap: 20, fontSize: 12, color: 'var(--text-muted)' }}>
        <span>₹{req.exam_cost_estimate?.toLocaleString('en-IN')}</span>
        <span>Target: {fmt(req.target_date)}</span>
        <span>Submitted: {fmt(req.submitted_at)}</span>
        {req.skill_tag && <span className="role-badge" style={{ fontSize: 10 }}>{req.skill_tag}</span>}
      </div>

      {/* Context + Audit toggles */}
      <div style={{ marginTop: 10, display: 'flex', gap: 8 }}>
        <button className="btn-ghost btn-sm" onClick={loadContext} disabled={contextLoading}>
          {contextLoading ? 'Loading…' : context ? 'Hide Context' : 'View Context'}
        </button>
        <button className="btn-ghost btn-sm" onClick={() => setShowAudit((s) => !s)}>
          {showAudit ? 'Hide Audit' : `Audit (${req.audit_logs?.length ?? 0})`}
        </button>
      </div>

      {context && <EmployeeContextPanel context={context} />}

      {showAudit && (
        <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--border)' }}>
          <AuditTimeline logs={req.audit_logs} />
        </div>
      )}

      {/* Decision controls (PENDING only) */}
      {isPending && (
        <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--border)' }}>
          {!action ? (
            <div style={{ display: 'flex', gap: 8 }}>
              <button
                className="btn-success btn-sm"
                style={{ flex: 1 }}
                onClick={() => { setAction('APPROVED'); setError(null) }}
                data-testid={`approve-btn-${req.id}`}
              >
                Approve
              </button>
              <button
                className="btn-danger btn-sm"
                style={{ flex: 1 }}
                onClick={() => { setAction('REJECTED'); setError(null) }}
                data-testid={`reject-btn-${req.id}`}
              >
                Reject
              </button>
            </div>
          ) : (
            <div>
              <div style={{
                marginBottom: 8,
                fontSize: 13,
                fontWeight: 600,
                color: action === 'APPROVED' ? 'var(--success)' : 'var(--danger)',
              }}>
                {action === 'APPROVED' ? '✓ Approving' : '✗ Rejecting'} — add a comment:
              </div>
              <textarea
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="Required: explain your decision to the employee…"
                rows={2}
                style={{ marginBottom: 8 }}
                data-testid="decision-comment"
              />
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  className={action === 'APPROVED' ? 'btn-success btn-sm' : 'btn-danger btn-sm'}
                  onClick={handleDecide}
                  disabled={submitting}
                  data-testid="confirm-decision-btn"
                >
                  {submitting ? 'Submitting…' : `Confirm ${action === 'APPROVED' ? 'Approval' : 'Rejection'}`}
                </button>
                <button
                  className="btn-ghost btn-sm"
                  onClick={() => { setAction(null); setComment(''); setError(null) }}
                  disabled={submitting}
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
          {error && <div className="alert alert-error" style={{ marginTop: 8, fontSize: 12 }}>{error}</div>}
        </div>
      )}

      {/* Already decided */}
      {!isPending && req.decision_comment && (
        <div style={{ marginTop: 10, fontSize: 13, color: 'var(--text-muted)', fontStyle: 'italic' }}>
          Decision: "{req.decision_comment}"
        </div>
      )}

      {/* Reimbursement claim — shown when APPROVED and claim exists */}
      {req.status === 'APPROVED' && req.reimbursement && (
        <ReimbursementReviewPanel requestId={req.id} onRefresh={onRefresh} />
      )}
    </div>
  )
}
