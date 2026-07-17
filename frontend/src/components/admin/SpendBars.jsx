const fmt = (value) => Number(value ?? 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })

export default function SpendBars({ rows = [] }) {
  const max = Math.max(1, ...rows.flatMap((row) => [row.total_estimated_spend, row.total_reimbursed, row.wasted_spend]))
  if (!rows.length) return <p className="empty-state">No role spend data yet.</p>

  return (
    <div className="bar-chart-list">
      {rows.map((row) => (
        <div className="bar-chart-group" key={row.job_role}>
          <div className="bar-chart-label">{row.job_role.replaceAll('_', ' ')}</div>
          {[
            ['Invested', row.total_estimated_spend, 'bar-primary'],
            ['Reimbursed', row.total_reimbursed, 'bar-success'],
            ['Wasted', row.wasted_spend, 'bar-danger'],
          ].map(([label, amount, color]) => (
            <div className="metric-bar-row" key={label}>
              <span>{label}</span>
              <div className="metric-bar-track">
                <div className={`metric-bar-fill ${color}`} style={{ width: `${(amount / max) * 100}%` }} />
              </div>
              <strong>₹{fmt(amount)}</strong>
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}
