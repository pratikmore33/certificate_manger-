import { useState } from 'react'
import { createRequest } from '../api/client'

const EMPTY = {
  cert_name: '',
  provider: '',
  justification: '',
  exam_cost_estimate: '',
  target_date: '',
  skill_tag: '',
}

export default function NewRequestForm({ onSuccess, onCancel }) {
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  function set(field) {
    return (e) => setForm((f) => ({ ...f, [field]: e.target.value }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await createRequest({
        cert_name: form.cert_name.trim(),
        provider: form.provider.trim(),
        justification: form.justification.trim(),
        exam_cost_estimate: parseFloat(form.exam_cost_estimate),
        target_date: form.target_date,
        skill_tag: form.skill_tag.trim() || null,
      })
      onSuccess()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card" style={{ marginBottom: 24 }}>
      <h3 style={{ marginBottom: 16, fontSize: 16, fontWeight: 700 }}>New Certification Request</h3>
      <form onSubmit={handleSubmit}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div className="field">
            <label>Certification Name *</label>
            <input
              data-testid="field-cert-name"
              value={form.cert_name}
              onChange={set('cert_name')}
              placeholder="e.g. AWS Solutions Architect"
              required
            />
          </div>
          <div className="field">
            <label>Provider *</label>
            <input
              data-testid="field-provider"
              value={form.provider}
              onChange={set('provider')}
              placeholder="e.g. Amazon"
              required
            />
          </div>
        </div>

        <div className="field">
          <label>Justification * (min 10 characters)</label>
          <textarea
            data-testid="field-justification"
            value={form.justification}
            onChange={set('justification')}
            placeholder="Why do you need this certification? How does it benefit your work?"
            rows={3}
            required
          />
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16 }}>
          <div className="field">
            <label>Exam Cost Estimate (₹) *</label>
            <input
              data-testid="field-cost"
              type="number"
              min="1"
              step="0.01"
              value={form.exam_cost_estimate}
              onChange={set('exam_cost_estimate')}
              placeholder="e.g. 25000"
              required
            />
          </div>
          <div className="field">
            <label>Target Date *</label>
            <input
              data-testid="field-target-date"
              type="date"
              value={form.target_date}
              onChange={set('target_date')}
              required
            />
          </div>
          <div className="field">
            <label>Skill Tag (optional)</label>
            <input
              data-testid="field-skill-tag"
              value={form.skill_tag}
              onChange={set('skill_tag')}
              placeholder="e.g. Kubernetes"
            />
          </div>
        </div>

        {error && <div className="alert alert-error" style={{ marginBottom: 12 }}>{error}</div>}

        <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
          <button type="button" className="btn-ghost" onClick={onCancel} disabled={loading}>
            Cancel
          </button>
          <button
            type="submit"
            className="btn-primary"
            style={{ width: 'auto' }}
            disabled={loading}
            data-testid="submit-request-btn"
          >
            {loading ? 'Submitting…' : 'Submit Request'}
          </button>
        </div>
      </form>
    </div>
  )
}
