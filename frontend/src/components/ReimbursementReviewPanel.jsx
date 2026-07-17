import { useState, useEffect, useCallback } from 'react'
import { getReimbursement, decideReimbursement } from '../api/client'
import AIVerificationPanel from './AIVerificationPanel'

const STATUS_BADGE = {
  PENDING_REVIEW: 'badge-pending-review',
  REIMBURSED: 'badge-reimbursed',
  REJECTED: 'badge-rejected',
}

function fmt(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export default function ReimbursementReviewPanel({ requestId, onRefresh }) {
  const [claim, setClaim] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [action, setAction] = useState(null)
  const [comment, setComment] = useState('')
  const [deciding, setDeciding] = useState(false)
  const [decideError, setDecideError] = useState(null)

  const loadClaim = useCallback(async () => {
    try {
      const data = await getReimbursement(requestId)
      setClaim(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [requestId])

  useEffect(() => { loadClaim() }, [loadClaim])

  async function handleDecide() {
    if (!comment.trim()) { setDecideError('Comment is required.'); return }
    setDeciding(true)
    setDecideError(null)
    try {
      await decideReimbursement(requestId, {
        reimbursement_status: action,
        review_comment: comment.trim(),
      })
      onRefresh()
    } catch (err) {
      setDecideError(err.message)
    } finally {
      setDeciding(false)
    }
  }

  if (loading) return <p className="state" style={{ fontSize: 12 }}>Loading reimbursement…</p>
  if (error) return <div className="alert alert-error" style={{ fontSize: 12 }}>{error}</div>
  if (!claim) return null

  const isPending = claim.reimbursement_status === 'PENDING_REVIEW'
  const BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

  return (
    <div style={{ padding: '12px 0', borderTop: '1px solid var(--border)', marginTop: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <span style={{ fontWeight: 600, fontSize: 13 }}>Reimbursement Claim</span>
        <span className={`badge ${STATUS_BADGE[claim.reimbursement_status] ?? 'badge-pending'}`}>
          {claim.reimbursement_status.replace(/_/g, ' ')}
        </span>
      </div>

      <div style={{ fontSize: 13, display: 'flex', gap: 16, marginBottom: 8, color: 'var(--text-muted)' }}>
        <span>Amount: <strong style={{ color: 'var(--text)' }}>₹{claim.claimed_amount?.toLocaleString('en-IN')}</strong></span>
        {claim.certificate_file_url && (
          <a href={`${BASE}${claim.certificate_file_url}`} target="_blank" rel="noreferrer"
             style={{ color: 'var(--primary)', fontSize: 13 }}>
            View Certificate ↗
          </a>
        )}
      </div>

      {claim.review_comment && (
        <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 8, fontStyle: 'italic' }}>
          Decision note: "{claim.review_comment}" — {fmt(claim.reviewed_at)}
        </div>
      )}

      <AIVerificationPanel
        requestId={requestId}
        aiResult={claim.ai_result}
        onRefresh={loadClaim}
      />

      {isPending && (
        <div style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid var(--border)' }}>
          {!action ? (
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn-success btn-sm" style={{ flex: 1 }}
                onClick={() => { setAction('REIMBURSED'); setDecideError(null) }}
                data-testid="reimb-approve-btn">
                Approve Reimbursement
              </button>
              <button className="btn-danger btn-sm" style={{ flex: 1 }}
                onClick={() => { setAction('REJECTED'); setDecideError(null) }}
                data-testid="reimb-reject-btn">
                Reject Reimbursement
              </button>
            </div>
          ) : (
            <div>
              <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 6,
                color: action === 'REIMBURSED' ? 'var(--success)' : 'var(--danger)' }}>
                {action === 'REIMBURSED' ? '✓ Approving' : '✗ Rejecting'} — add a comment:
              </div>
              <textarea value={comment} onChange={(e) => setComment(e.target.value)}
                placeholder="Explain your decision…" rows={2} style={{ marginBottom: 6 }}
                data-testid="reimb-comment" />
              <div style={{ display: 'flex', gap: 6 }}>
                <button
                  className={action === 'REIMBURSED' ? 'btn-success btn-sm' : 'btn-danger btn-sm'}
                  onClick={handleDecide} disabled={deciding}
                  data-testid="confirm-reimb-btn">
                  {deciding ? 'Submitting…' : 'Confirm'}
                </button>
                <button className="btn-ghost btn-sm"
                  onClick={() => { setAction(null); setComment(''); setDecideError(null) }}
                  disabled={deciding}>Cancel</button>
              </div>
              {decideError && <div className="alert alert-error" style={{ marginTop: 6, fontSize: 12 }}>{decideError}</div>}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
