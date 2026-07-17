import { useState, useEffect, useCallback } from 'react'
import { getMyAnalytics, getMyRequests, getSuggestedCertifications } from '../api/client'
import NewRequestForm from '../components/NewRequestForm'
import RequestCard from '../components/RequestCard'
import SuggestedCertPanel from '../components/SuggestedCertPanel'
import StatusDonut from '../components/admin/StatusDonut'

export default function EmployeeDashboard() {
  const [requests, setRequests] = useState([])
  const [suggestions, setSuggestions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [analytics, setAnalytics] = useState(null)

  const loadDashboard = useCallback(async () => {
    try {
      const [requestData, analyticsData] = await Promise.all([getMyRequests(), getMyAnalytics()])
      setRequests(requestData)
      setAnalytics(analyticsData)
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    async function init() {
      setLoading(true)
      try {
        const [reqs, sugg, analyticsData] = await Promise.all([
          getMyRequests(),
          getSuggestedCertifications(),
          getMyAnalytics(),
        ])
        setRequests(reqs)
        setSuggestions(sugg)
        setAnalytics(analyticsData)
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    init()
  }, [])

  function handleFormSuccess() {
    setShowForm(false)
    loadDashboard()
  }

  return (
    <div>
      {analytics && (
        <section className="card personal-analytics-banner">
          <div className="personal-kpis">
            {[
              ['Requests', analytics.total_requests], ['Approved', analytics.approved],
              ['Completed', analytics.completed], ['Invested', `₹${analytics.total_invested.toLocaleString('en-IN')}`],
              ['Reimbursed', `₹${analytics.total_reimbursed.toLocaleString('en-IN')}`],
            ].map(([label, value]) => <div className="kpi-pill" key={label}><span>{label}</span><strong>{value}</strong></div>)}
            <div className={`completion-pill rate-${analytics.completion_rate >= 0.7 ? 'high' : analytics.completion_rate >= 0.4 ? 'medium' : 'low'}`}>
              <span>Completion</span><strong>{Math.round(analytics.completion_rate * 100)}%</strong>
            </div>
          </div>
          <StatusDonut pending={analytics.pending} approved={analytics.approved} rejected={analytics.rejected} />
        </section>
      )}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h1 style={{ fontSize: 22, fontWeight: 700 }}>My Certifications</h1>
        {!showForm && (
          <button
            className="btn-primary"
            style={{ width: 'auto' }}
            onClick={() => setShowForm(true)}
            data-testid="new-request-btn"
          >
            + New Request
          </button>
        )}
      </div>

      {showForm && (
        <NewRequestForm
          onSuccess={handleFormSuccess}
          onCancel={() => setShowForm(false)}
        />
      )}

      <div style={{ display: 'grid', gridTemplateColumns: suggestions.length ? '1fr 260px' : '1fr', gap: 20 }}>
        <div>
          {loading && <p className="state">Loading your requests…</p>}
          {error && <div className="alert alert-error">{error}</div>}

          {!loading && !error && requests.length === 0 && (
            <div className="empty-state">
              <p style={{ marginBottom: 8 }}>No certification requests yet.</p>
              <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
                Click "New Request" to submit your first certification request.
              </p>
            </div>
          )}

          {requests.map((req) => (
            <RequestCard key={req.id} req={req} onRefresh={loadDashboard} />
          ))}
        </div>

        {suggestions.length > 0 && (
          <div>
            <SuggestedCertPanel suggestions={suggestions} />
          </div>
        )}
      </div>
    </div>
  )
}
