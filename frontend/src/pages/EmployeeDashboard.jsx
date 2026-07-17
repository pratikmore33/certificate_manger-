import { useState, useEffect, useCallback } from 'react'
import { getMyRequests, getSuggestedCertifications } from '../api/client'
import NewRequestForm from '../components/NewRequestForm'
import RequestCard from '../components/RequestCard'
import SuggestedCertPanel from '../components/SuggestedCertPanel'

export default function EmployeeDashboard() {
  const [requests, setRequests] = useState([])
  const [suggestions, setSuggestions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [showForm, setShowForm] = useState(false)

  const loadRequests = useCallback(async () => {
    try {
      const data = await getMyRequests()
      setRequests(data)
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    async function init() {
      setLoading(true)
      try {
        const [reqs, sugg] = await Promise.all([
          getMyRequests(),
          getSuggestedCertifications(),
        ])
        setRequests(reqs)
        setSuggestions(sugg)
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
    loadRequests()
  }

  return (
    <div>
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
            <RequestCard key={req.id} req={req} onRefresh={loadRequests} />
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
