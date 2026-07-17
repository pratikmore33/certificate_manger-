import { useEffect, useState } from 'react'
import { getManagerAnalytics } from '../api/client'
import MemberSpendBars from '../components/admin/MemberSpendBars'

const fmt = (value) => Number(value ?? 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })
const roleLabel = (value) => value?.replaceAll('_', ' ') ?? '—'

export default function ManagerDashboard() {
  const [analytics, setAnalytics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    getManagerAnalytics()
      .then(setAnalytics)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p className="state">Loading team budget analytics…</p>
  if (error) return <div className="alert alert-error">{error}</div>

  return (
    <div className="analytics-page">
      <div className="page-heading"><div><h1>Team Analytics Dashboard</h1><p>User-wise investment, reimbursement, and completion performance</p></div></div>
      <div className="spend-grid manager-budget-summary">
        <div className="card spend-card primary"><span>Invested</span><strong>₹{fmt(analytics.total_invested)}</strong></div>
        <div className="card spend-card success"><span>Reimbursed</span><strong>₹{fmt(analytics.total_reimbursed)}</strong></div>
        <div className="card spend-card danger"><span>Wasted</span><strong>₹{fmt(analytics.wasted_spend)}</strong></div>
        <div className="card rate-card"><strong>{Math.round(analytics.approval_rate * 100)}%</strong><span>Approval Rate</span></div>
        <div className="card rate-card"><strong>{Math.round(analytics.completion_rate * 100)}%</strong><span>Completion Rate</span></div>
      </div>
      <section className="card chart-card manager-budget-chart"><h3>Member Spend Comparison</h3><MemberSpendBars members={analytics.members} /></section>
      <section className="card">
        <div className="section-heading"><h3>Team Member Detail</h3><span className="count-badge">{analytics.team_size} members</span></div>
        <div className="table-wrap">
          <table className="analytics-table">
            <thead><tr>{['Name', 'Role', 'Requests', 'Completed', 'Invested', 'Reimbursed', 'Completion %'].map((heading) => <th key={heading}>{heading}</th>)}</tr></thead>
            <tbody>{analytics.members.map((member) => {
              const completionRate = member.request_count ? member.completed_count / member.request_count : 0
              return <tr key={member.user_id}><td><strong>{member.name}</strong></td><td>{roleLabel(member.job_role)}</td><td>{member.request_count}</td><td>{member.completed_count}</td><td>₹{fmt(member.total_invested)}</td><td>₹{fmt(member.total_reimbursed)}</td><td>{Math.round(completionRate * 100)}%</td></tr>
            })}</tbody>
          </table>
        </div>
        {!analytics.members.length && <p className="empty-state">No team members found.</p>}
      </section>
    </div>
  )
}
