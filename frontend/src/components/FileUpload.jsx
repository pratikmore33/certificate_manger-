import { useState } from 'react'
import { uploadReimbursement } from '../api/client'

export default function FileUpload({ requestId, onSuccess, onCancel }) {
  const [file, setFile] = useState(null)
  const [claimedAmount, setClaimedAmount] = useState('')
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    if (!file) { setError('Please select a certificate file.'); return }
    if (!claimedAmount || parseFloat(claimedAmount) <= 0) { setError('Enter a valid claimed amount.'); return }

    setError(null)
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('claimed_amount', claimedAmount)
      await uploadReimbursement(requestId, fd)
      onSuccess()
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <div style={{ marginTop: 12, padding: 12, background: '#f8fafc', borderRadius: 8, border: '1px solid var(--border)' }}>
      <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 4 }}>Upload Certificate for Verification</div>
      <p className="upload-help">AI will compare the certificate with your approved request and send a recommendation to your manager.</p>
      <form onSubmit={handleSubmit}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 10 }}>
          <div className="field" style={{ marginBottom: 0 }}>
            <label>Certificate File *</label>
            <input
              type="file"
              accept="image/*,.pdf"
              onChange={(e) => setFile(e.target.files[0] || null)}
              data-testid="cert-file-input"
            />
          </div>
          <div className="field" style={{ marginBottom: 0 }}>
            <label>Claimed Amount (₹) *</label>
            <input
              type="number"
              min="1"
              step="0.01"
              value={claimedAmount}
              onChange={(e) => setClaimedAmount(e.target.value)}
              placeholder="e.g. 25000"
              data-testid="claimed-amount-input"
            />
          </div>
        </div>

        {error && <div className="alert alert-error" style={{ marginBottom: 8, fontSize: 12 }}>{error}</div>}

        <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
          <button type="button" className="btn-ghost btn-sm" onClick={onCancel} disabled={uploading}>
            Cancel
          </button>
          <button
            type="submit"
            className="btn-primary btn-sm"
            style={{ width: 'auto' }}
            disabled={uploading}
            data-testid="upload-cert-btn"
          >
            {uploading ? 'Uploading & Verifying…' : 'Submit for AI Review'}
          </button>
        </div>
      </form>
    </div>
  )
}
