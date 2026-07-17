import { useState } from 'react'
import { updateProgress } from '../api/client'
import FileUpload from './FileUpload'

const REIMB_BADGE = {
  PENDING_REVIEW: 'badge-pending-review',
  REIMBURSED: 'badge-reimbursed',
  REJECTED: 'badge-rejected',
}

const STATUS_BADGE = {
  PENDING: 'badge-pending',
  APPROVED: 'badge-approved',
  REJECTED: 'badge-rejected',
}

const COMPLETION_BADGE = {
  NOT_STARTED: 'badge-pending',
  IN_PROGRESS: 'badge-in-progress',
  COMPLETED: 'badge-completed',
}

const PROGRESS_OPTIONS = [
  { value: 'NOT_STARTED', label: 'Not Started' },
  { value: 'IN_PROGRESS', label: 'In Progress' },
  { value: 'COMPLETED', label: 'Completed' },
]

function fmt(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export default function RequestCard({ req, onRefresh }) {
  const [updating, setUpdating] = useState(false)
  const [progressError, setProgressError] = useState(null)
  const [showUpload, setShowUpload] = useState(false)

  const canUpdateProgress = req.status === 'APPROVED' && req.completion_status !== 'COMPLETED'
  const canUpload = req.status === 'APPROVED' && req.completion_status === 'COMPLETED' && !req.reimbursement
  const reimbStatus = req.reimbursement?.reimbursement_status

  async function handleProgressChange(e) {
    const newStatus = e.target.value
    if (!newStatus || newStatus === req.completion_status) return
    setUpdating(true)
    setProgressError(null)
    try {
      await updateProgress(req.id, { completion_status: newStatus })
      onRefresh()
    } catch (err) {
      setProgressError(err.message)
    } finally {
      setUpdating(false)
    }
  }

  return (
    <div className="card" style={{ marginBottom: 12 }} data-testid="request-card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 2 }}>{req.cert_name}</div>
          <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>{req.provider}</div>
        </div>

        <div style={{ display: 'flex', gap: 6, flexShrink: 0, alignItems: 'center', flexWrap: 'wrap', justifyContent: 'flex-end' }}>
          <span className={`badge ${STATUS_BADGE[req.status] ?? 'badge-pending'}`}>{req.status}</span>
          <span className={`badge ${COMPLETION_BADGE[req.completion_status] ?? 'badge-pending'}`}>
            {req.completion_status.replace('_', ' ')}
          </span>
          {reimbStatus && (
            <span className={`badge ${REIMB_BADGE[reimbStatus] ?? 'badge-pending'}`}>
              {reimbStatus.replace(/_/g, ' ')}
            </span>
          )}
        </div>
      </div>

      <div style={{ marginTop: 8, display: 'flex', gap: 24, fontSize: 12, color: 'var(--text-muted)' }}>
        <span>Submitted {fmt(req.submitted_at)}</span>
        {req.target_date && <span>Target {fmt(req.target_date)}</span>}
        {req.exam_cost_estimate && <span>₹{req.exam_cost_estimate.toLocaleString('en-IN')}</span>}
        {req.skill_tag && <span className="role-badge" style={{ fontSize: 10 }}>{req.skill_tag}</span>}
      </div>

      {req.decision_comment && (
        <div style={{ marginTop: 8, fontSize: 13, color: 'var(--text-muted)', fontStyle: 'italic' }}>
          "{req.decision_comment}"
        </div>
      )}

      {canUpdateProgress && (
        <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)' }}>Update progress:</label>
          <select
            value={req.completion_status}
            onChange={handleProgressChange}
            disabled={updating}
            style={{ width: 'auto', fontSize: 12, padding: '4px 8px' }}
            data-testid={`progress-select-${req.id}`}
          >
            {PROGRESS_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
          {updating && <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Saving…</span>}
        </div>
      )}

      {progressError && (
        <div className="alert alert-error" style={{ marginTop: 8, fontSize: 12 }}>{progressError}</div>
      )}

      {canUpload && !showUpload && (
        <div style={{ marginTop: 10 }}>
          <button
            className="btn-primary btn-sm"
            style={{ width: 'auto' }}
            onClick={() => setShowUpload(true)}
            data-testid={`upload-btn-${req.id}`}
          >
            Upload Certificate
          </button>
        </div>
      )}

      {showUpload && (
        <FileUpload
          requestId={req.id}
          onSuccess={() => { setShowUpload(false); onRefresh() }}
          onCancel={() => setShowUpload(false)}
        />
      )}

      {reimbStatus === 'PENDING_REVIEW' && (
        <p className="certificate-review-note">Certificate submitted — AI recommendation and manager review are pending.</p>
      )}
    </div>
  )
}
