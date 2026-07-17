import { useEffect, useMemo, useState } from 'react'
import {
  getAllRequests,
  getAnalyticsSummary,
  getSkillAnalytics,
  getTeamAnalytics,
  getTrendAnalytics,
  getUserAnalytics,
} from '../api/client'
import StatusDonut from '../components/admin/StatusDonut'
import TrendChart from '../components/admin/TrendChart'
import SpendBars from '../components/admin/SpendBars'
import RatesBars from '../components/admin/RatesBars'

const TABS = ['Overview', 'Transactions', 'Users', 'Roles']
const fmt = (value) => Number(value ?? 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })
const pct = (value) => `${Math.round((value ?? 0) * 100)}%`
const roleLabel = (value) => value?.replaceAll('_', ' ') ?? '—'

function KpiCard({ label, value }) {
  return <div className="card kpi-card"><strong>{value}</strong><span>{label}</span></div>
}

function SpendCard({ label, amount, tone }) {
  return <div className={`card spend-card ${tone}`}><span>{label}</span><strong>₹{fmt(amount)}</strong></div>
}

function Overview({ summary, trends }) {
  return (
    <>
      <div className="kpi-grid">
        <KpiCard label="Total Requests" value={fmt(summary.total_requests)} />
        <KpiCard label="Pending" value={fmt(summary.pending)} />
        <KpiCard label="Approved" value={fmt(summary.approved)} />
        <KpiCard label="Rejected" value={fmt(summary.rejected)} />
        <KpiCard label="Completed" value={fmt(summary.completed)} />
        <KpiCard label="Reimbursed" value={fmt(summary.reimbursed)} />
      </div>
      <div className="spend-grid">
        <SpendCard label="Approved investment" amount={summary.total_estimated_spend} tone="primary" />
        <SpendCard label="Reimbursed" amount={summary.total_reimbursed} tone="success" />
        <SpendCard label="Wasted on rejected" amount={summary.wasted_spend} tone="danger" />
        <div className="card rate-card"><strong>{pct(summary.approval_rate)}</strong><span>Approval Rate</span></div>
      </div>
      <div className="analytics-two-column">
        <section className="card chart-card">
          <h3>Request Status</h3>
          <StatusDonut pending={summary.pending} approved={summary.approved} rejected={summary.rejected} />
        </section>
        <section className="card chart-card chart-card-wide">
          <h3>12-Month Request Trend</h3>
          <TrendChart rows={trends} />
        </section>
      </div>
    </>
  )
}

function Transactions({ rows }) {
  const [filterStatus, setFilterStatus] = useState('ALL')
  const [filterRole, setFilterRole] = useState('ALL')
  const [query, setQuery] = useState('')
  const roles = [...new Set(rows.map((row) => row.employee?.job_role).filter(Boolean))].sort()
  const visible = rows.filter((row) => {
    const matchesStatus = filterStatus === 'ALL' || row.status === filterStatus
    const matchesRole = filterRole === 'ALL' || row.employee?.job_role === filterRole
    const text = `${row.employee?.name ?? ''} ${row.cert_name} ${row.provider}`.toLowerCase()
    return matchesStatus && matchesRole && text.includes(query.trim().toLowerCase())
  })

  return (
    <section className="card">
      <div className="section-heading"><h3>All Transactions</h3><span className="count-badge">{visible.length} rows</span></div>
      <div className="filter-row">
        <input aria-label="Search transactions" placeholder="Search employee, certification, provider…" value={query} onChange={(event) => setQuery(event.target.value)} />
        <select aria-label="Filter by status" value={filterStatus} onChange={(event) => setFilterStatus(event.target.value)}>
          {['ALL', 'PENDING', 'APPROVED', 'REJECTED'].map((value) => <option key={value}>{value}</option>)}
        </select>
        <select aria-label="Filter by role" value={filterRole} onChange={(event) => setFilterRole(event.target.value)}>
          <option value="ALL">ALL ROLES</option>
          {roles.map((role) => <option key={role} value={role}>{roleLabel(role)}</option>)}
        </select>
      </div>
      <div className="table-wrap">
        <table className="analytics-table">
          <thead><tr>{['#', 'Employee', 'Role', 'Cert', 'Provider', 'Status', 'Completion', 'Cost', 'Reimbursed', 'Date'].map((heading) => <th key={heading}>{heading}</th>)}</tr></thead>
          <tbody>
            {visible.map((row) => (
              <tr key={row.id}>
                <td>{row.id}</td><td>{row.employee?.name}</td><td>{roleLabel(row.employee?.job_role)}</td>
                <td>{row.cert_name}</td><td>{row.provider}</td>
                <td><span className={`badge badge-${row.status.toLowerCase()}`}>{row.status}</span></td>
                <td><span className={`badge badge-${row.completion_status.toLowerCase().replaceAll('_', '-')}`}>{roleLabel(row.completion_status)}</span></td>
                <td>₹{fmt(row.exam_cost_estimate)}</td>
                <td>₹{fmt(row.reimbursement?.reimbursement_status === 'REIMBURSED' ? row.reimbursement.claimed_amount : 0)}</td>
                <td>{new Date(row.submitted_at).toLocaleDateString('en-IN')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!visible.length && <p className="empty-state">No transactions match these filters.</p>}
    </section>
  )
}

const USER_COLUMNS = [
  ['name', 'Employee'], ['job_role', 'Role'], ['department', 'Dept'], ['total_requests', 'Requests'],
  ['approved_count', 'Approved'], ['completed_count', 'Completed'], ['total_invested', 'Invested'],
  ['total_reimbursed', 'Reimbursed'], ['completion_rate', 'Completion %'],
]

function Users({ rows }) {
  const [sortKey, setSortKey] = useState('total_invested')
  const [sortDir, setSortDir] = useState('desc')
  const sorted = useMemo(() => [...rows].sort((left, right) => {
    const a = left[sortKey] ?? ''
    const b = right[sortKey] ?? ''
    const result = typeof a === 'string' ? a.localeCompare(b) : a - b
    return sortDir === 'asc' ? result : -result
  }), [rows, sortDir, sortKey])

  function sortBy(key) {
    if (sortKey === key) setSortDir((current) => current === 'asc' ? 'desc' : 'asc')
    else { setSortKey(key); setSortDir('asc') }
  }

  return (
    <section className="card">
      <div className="section-heading"><h3>Employee ROI</h3><span className="count-badge">{rows.length} employees</span></div>
      <div className="table-wrap">
        <table className="analytics-table sortable-table">
          <thead><tr>{USER_COLUMNS.map(([key, label]) => <th key={key}><button onClick={() => sortBy(key)}>{label}{sortKey === key ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}</button></th>)}</tr></thead>
          <tbody>{sorted.map((row) => (
            <tr key={row.user_id}>
              <td><strong>{row.name}</strong><small>{row.email}</small></td><td>{roleLabel(row.job_role)}</td><td>{row.department ?? '—'}</td>
              <td>{row.total_requests}</td><td>{row.approved_count}</td><td>{row.completed_count}</td>
              <td>₹{fmt(row.total_invested)}</td><td>₹{fmt(row.total_reimbursed)}</td>
              <td><div className="mini-progress"><div style={{ width: `${row.completion_rate * 100}%` }} /></div><span>{pct(row.completion_rate)}</span></td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      {!rows.length && <p className="empty-state">No employee request data yet.</p>}
    </section>
  )
}

function Roles({ rows, skills }) {
  return (
    <div className="analytics-two-column roles-layout">
      <section className="card chart-card"><h3>Spend by Role</h3><SpendBars rows={rows} /></section>
      <section className="card chart-card"><h3>Rates by Role</h3><RatesBars rows={rows} /></section>
      <section className="card chart-card analytics-full-width">
        <h3>Skill Coverage</h3>
        <div className="skill-chip-list">{skills.map((row) => <span key={row.skill_tag}>{row.skill_tag}<strong>{row.request_count}</strong></span>)}</div>
        {!skills.length && <p className="empty-state">No skill tag data yet.</p>}
      </section>
    </div>
  )
}

export default function AdminDashboard() {
  const [activeTab, setActiveTab] = useState('Overview')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([getAnalyticsSummary(), getSkillAnalytics(), getTeamAnalytics(), getAllRequests(), getUserAnalytics(), getTrendAnalytics()])
      .then(([summary, skills, teams, allRequests, userROI, trends]) => setData({ summary, skills, teams, allRequests, userROI, trends }))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p className="state">Loading analytics…</p>
  if (error) return <div className="alert alert-error">{error}</div>

  return (
    <div className="analytics-page">
      <div className="page-heading"><div><h1>Admin Analytics</h1><p>Organization certification performance and spend</p></div></div>
      <nav className="analytics-tabs" aria-label="Analytics sections">
        {TABS.map((tab) => <button key={tab} className={activeTab === tab ? 'active' : ''} onClick={() => setActiveTab(tab)}>{tab}</button>)}
      </nav>
      {activeTab === 'Overview' && <Overview summary={data.summary} trends={data.trends} />}
      {activeTab === 'Transactions' && <Transactions rows={data.allRequests} />}
      {activeTab === 'Users' && <Users rows={data.userROI} />}
      {activeTab === 'Roles' && <Roles rows={data.teams} skills={data.skills} />}
    </div>
  )
}
