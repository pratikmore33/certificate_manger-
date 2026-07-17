import { useState } from 'react'
import { verifyReimbursement } from '../api/client'

const SEVERITY_BADGE = { HIGH: 'badge-rejected', MEDIUM: 'badge-pending', LOW: 'badge-in-progress' }
const REC_BADGE = { APPROVE: 'badge-approved', REVIEW: 'badge-pending-review', REJECT: 'badge-rejected' }

function ConfidenceMeter({ score }) {
  const pct = Math.round(score * 100)
  const color = score >= 0.8 ? 'var(--success)' : score >= 0.5 ? 'var(--warning)' : 'var(--danger)'
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
      <div style={{ flex: 1, height: 8, background: '#e2e8f0', borderRadius: 4, overflow: 'hidden' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: 4, transition: 'width 0.3s' }} />
      </div>
      <span style={{ fontSize: 13, fontWeight: 700, color }}>{pct}%</span>
    </div>
  )
}

export default function AIVerificationPanel({ requestId, aiResult, onRefresh }) {
  const [verifying, setVerifying] = useState(false)
  const [error, setError] = useState(null)

  async function handleVerify() {
    setVerifying(true)
    setError(null)
    try {
      await verifyReimbursement(requestId)
      onRefresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setVerifying(false)
    }
  }

  if (!aiResult) {
    return (
      <div style={{ padding: '12px 0' }}>
        <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 8 }}>
          AI verification has not been run yet.
        </div>
        {error && <div className="alert alert-error" style={{ marginBottom: 8, fontSize: 12 }}>{error}</div>}
        <button
          className="btn-primary btn-sm"
          style={{ width: 'auto' }}
          onClick={handleVerify}
          disabled={verifying}
          data-testid="run-ai-verify-btn"
        >
          {verifying ? 'Running AI Verification…' : 'Run AI Verification'}
        </button>
      </div>
    )
  }

  const extracted = aiResult.extracted_json || {}

  return (
    <div style={{ padding: '12px 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
        <div style={{ fontWeight: 600, fontSize: 13 }}>AI Verification Result</div>
        <span className={`badge ${REC_BADGE[aiResult.ai_recommendation] ?? 'badge-pending'}`}>
          {aiResult.ai_recommendation}
        </span>
      </div>

      <div style={{ marginBottom: 8 }}>
        <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 4 }}>CONFIDENCE</div>
        <ConfidenceMeter score={aiResult.confidence_score} />
      </div>

      {aiResult.ai_reason_text && (
        <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 10, fontStyle: 'italic' }}>
          "{aiResult.ai_reason_text}"
        </div>
      )}

      {Object.keys(extracted).length > 0 && (
        <div style={{ marginBottom: 10 }}>
          <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 6 }}>EXTRACTED DATA</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 4, fontSize: 12 }}>
            {Object.entries(extracted).map(([k, v]) => (
              <div key={k}>
                <span style={{ color: 'var(--text-muted)', textTransform: 'capitalize' }}>
                  {k.replace(/_/g, ' ')}:
                </span>{' '}
                <span style={{ fontWeight: 500 }}>{v ?? '—'}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {aiResult.discrepancies && aiResult.discrepancies.length > 0 && (
        <div>
          <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 6 }}>DISCREPANCIES</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {aiResult.discrepancies.map((d, i) => (
              <div key={i} style={{ fontSize: 12, display: 'flex', alignItems: 'flex-start', gap: 6 }}>
                <span className={`badge ${SEVERITY_BADGE[d.severity] ?? 'badge-pending'}`} style={{ fontSize: 10, flexShrink: 0 }}>
                  {d.severity}
                </span>
                <span>
                  <strong>{d.field}</strong>: extracted "{d.extracted}" vs expected "{d.expected}"
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div style={{ marginTop: 10 }}>
        <button
          className="btn-ghost btn-sm"
          onClick={handleVerify}
          disabled={verifying}
          data-testid="rerun-ai-verify-btn"
        >
          {verifying ? 'Re-running…' : 'Re-run Verification'}
        </button>
      </div>
    </div>
  )
}
