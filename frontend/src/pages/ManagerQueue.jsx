import { useState, useEffect, useCallback } from 'react'
import { getTeamRequests } from '../api/client'
import DecisionCard from '../components/DecisionCard'

const FILTERS = ['ALL', 'PENDING', 'APPROVED', 'REJECTED']

export default function ManagerQueue() {
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [filter, setFilter] = useState('ALL')

  const load = useCallback(async () => {
    try {
      const data = await getTeamRequests()
      setRequests(data)
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    setLoading(true)
    load().finally(() => setLoading(false))
  }, [load])

  const visible = filter === 'ALL' ? requests : requests.filter((r) => r.status === filter)

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h1 style={{ fontSize: 22, fontWeight: 700 }}>Team Request Center</h1>
        <div style={{ display: 'flex', gap: 4 }}>
          {FILTERS.map((f) => (
            <button
              key={f}
              className={filter === f ? 'btn-primary btn-sm' : 'btn-ghost btn-sm'}
              style={{ width: 'auto' }}
              onClick={() => setFilter(f)}
            >
              {f === 'ALL' ? `All (${requests.length})` : `${f} (${requests.filter((r) => r.status === f).length})`}
            </button>
          ))}
        </div>
      </div>

      {loading && <p className="state">Loading team requests…</p>}
      {error && <div className="alert alert-error">{error}</div>}

      {!loading && !error && visible.length === 0 && (
        <div className="empty-state">
          <p>No {filter === 'ALL' ? '' : filter.toLowerCase() + ' '}requests.</p>
        </div>
      )}

      {visible.map((req) => (
        <DecisionCard key={req.id} req={req} onRefresh={load} />
      ))}
    </div>
  )
}
