import { useState, useEffect } from 'react'
import { getAnalyticsSummary, getSkillAnalytics, getTeamAnalytics } from '../api/client'

function fmt(n, decimals = 0) {
  if (n == null) return '—'
  return Number(n).toLocaleString('en-IN', { maximumFractionDigits: decimals })
}

function pct(n) {
  return `${Math.round((n ?? 0) * 100)}%`
}

function KpiCard({ label, value, sub }) {
  return (
    <div className="card" style={{ textAlign: 'center', padding: '16px 12px' }}>
      <div style={{ fontSize: 26, fontWeight: 800, color: 'var(--primary)' }}>{value}</div>
      <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', marginTop: 2 }}>{label}</div>
      {sub && <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>{sub}</div>}
    </div>
  )
}

function SpendCard({ label, amount, color }) {
  return (
    <div className="card" style={{ flex: 1 }}>
      <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 4 }}>{label}</div>
      <div style={{ fontSize: 22, fontWeight: 700, color }}>{`₹${fmt(amount)}`}</div>
    </div>
  )
}

function SkillBar({ row, max }) {
  const widthPct = max > 0 ? Math.round((row.request_count / max) * 100) : 0
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 3 }}>
        <span style={{ fontWeight: 500 }}>{row.skill_tag}</span>
        <span style={{ color: 'var(--text-muted)' }}>
          {row.request_count} req · {row.approved_count} approved · {row.completed_count} done
        </span>
      </div>
      <div style={{ height: 8, background: 'var(--border)', borderRadius: 4, overflow: 'hidden' }}>
        <div style={{
          width: `${widthPct}%`,
          height: '100%',
          background: 'var(--primary)',
          borderRadius: 4,
          transition: 'width 0.4s ease',
        }} />
      </div>
    </div>
  )
}

export default function AdminDashboard() {
  const [summary, setSummary] = useState(null)
  const [skills, setSkills] = useState(null)
  const [teams, setTeams] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([getAnalyticsSummary(), getSkillAnalytics(), getTeamAnalytics()])
      .then(([s, sk, t]) => { setSummary(s); setSkills(sk); setTeams(t) })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p className="state">Loading analytics…</p>
  if (error) return <div className="alert alert-error">{error}</div>

  const maxSkillCount = skills?.length ? Math.max(...skills.map((s) => s.request_count)) : 1

  return (
    <div style={{ maxWidth: 960, margin: '0 auto', padding: '0 16px' }}>
      <h2 style={{ marginBottom: 20 }}>Admin Analytics</h2>

      {/* KPI cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 12, marginBottom: 16 }}>
        <KpiCard label="Total Requests" value={fmt(summary.total_requests)} />
        <KpiCard label="Pending" value={fmt(summary.pending)} />
        <KpiCard label="Approved" value={fmt(summary.approved)} />
        <KpiCard label="Rejected" value={fmt(summary.rejected)} />
        <KpiCard label="Completed" value={fmt(summary.completed)} />
        <KpiCard label="Reimbursed" value={fmt(summary.reimbursed)} />
      </div>

      {/* Approval rate + spend row */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 24, flexWrap: 'wrap' }}>
        <div className="card" style={{ flex: '0 0 auto', textAlign: 'center', padding: '16px 24px' }}>
          <div style={{ fontSize: 28, fontWeight: 800, color: 'var(--success)' }}>{pct(summary.approval_rate)}</div>
          <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', marginTop: 2 }}>Approval Rate</div>
        </div>
        <SpendCard label="ESTIMATED SPEND (APPROVED)" amount={summary.total_estimated_spend} color="var(--primary)" />
        <SpendCard label="REIMBURSED" amount={summary.total_reimbursed} color="var(--success)" />
        <SpendCard label="WASTED (REJECTED)" amount={summary.wasted_spend} color="var(--danger)" />
      </div>

      {/* Team Analytics table */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 14 }}>Team Analytics by Job Role</div>
        {teams && teams.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: '2px solid var(--border)', textAlign: 'left' }}>
                  {['Job Role', 'Employees', 'Requests', 'Pending', 'Approved', 'Rejected', 'Completed', 'Spend', 'Reimbursed'].map((h) => (
                    <th key={h} style={{ padding: '6px 10px', fontWeight: 600, color: 'var(--text-muted)', fontSize: 11, textTransform: 'uppercase' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {teams.map((row) => (
                  <tr key={row.job_role} style={{ borderBottom: '1px solid var(--border)' }}>
                    <td style={{ padding: '8px 10px', fontWeight: 600 }}>
                      <span className="role-badge" style={{ fontSize: 11 }}>{row.job_role.replace(/_/g, ' ')}</span>
                    </td>
                    <td style={{ padding: '8px 10px', textAlign: 'center' }}>{row.employee_count}</td>
                    <td style={{ padding: '8px 10px', textAlign: 'center' }}>{row.total_requests}</td>
                    <td style={{ padding: '8px 10px', textAlign: 'center' }}>{row.pending}</td>
                    <td style={{ padding: '8px 10px', textAlign: 'center', color: 'var(--success)', fontWeight: 600 }}>{row.approved}</td>
                    <td style={{ padding: '8px 10px', textAlign: 'center', color: 'var(--danger)' }}>{row.rejected}</td>
                    <td style={{ padding: '8px 10px', textAlign: 'center' }}>{row.completed}</td>
                    <td style={{ padding: '8px 10px' }}>₹{fmt(row.total_estimated_spend)}</td>
                    <td style={{ padding: '8px 10px', color: 'var(--success)' }}>₹{fmt(row.total_reimbursed)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="state empty-state">No team data yet.</p>
        )}
      </div>

      {/* Skill Coverage bars */}
      <div className="card">
        <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 14 }}>Skill Coverage (by Request Volume)</div>
        {skills && skills.length > 0 ? (
          skills.map((row) => <SkillBar key={row.skill_tag} row={row} max={maxSkillCount} />)
        ) : (
          <p className="state empty-state">No skill tag data yet.</p>
        )}
      </div>
    </div>
  )
}
