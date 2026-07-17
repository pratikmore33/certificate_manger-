function monthLabel(value) {
  const [, month] = value.split('-').map(Number)
  return new Intl.DateTimeFormat('en', { month: 'short' }).format(new Date(2000, month - 1, 1))
}

export default function TrendChart({ rows = [] }) {
  const max = Math.max(1, ...rows.map((row) => row.submitted_count))

  if (!rows.length) return <p className="empty-state">No trend data yet.</p>

  return (
    <div className="trend-chart" aria-label="Monthly certification request trends">
      {rows.map((row) => {
        const submittedHeight = (row.submitted_count / max) * 100
        const approvedHeight = row.submitted_count ? (row.approved_count / row.submitted_count) * 100 : 0
        const completedHeight = row.submitted_count ? (row.completed_count / row.submitted_count) * 100 : 0
        return (
          <div className="trend-column" key={row.month}>
            <div className="trend-tooltip">
              <strong>{row.month}</strong>
              <span>Submitted: {row.submitted_count}</span>
              <span>Approved: {row.approved_count}</span>
              <span>Completed: {row.completed_count}</span>
              <span>Spend: ₹{Number(row.total_estimated_spend).toLocaleString('en-IN')}</span>
            </div>
            <div className="trend-track">
              <div className="trend-submitted" style={{ height: `${submittedHeight}%` }}>
                <div className="trend-approved" style={{ height: `${approvedHeight}%` }}>
                  <div className="trend-completed" style={{ height: `${completedHeight}%` }} />
                </div>
              </div>
            </div>
            <span className="trend-label">{monthLabel(row.month)}</span>
          </div>
        )
      })}
    </div>
  )
}
