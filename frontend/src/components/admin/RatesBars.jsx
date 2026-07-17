export default function RatesBars({ rows = [] }) {
  if (!rows.length) return <p className="empty-state">No role rate data yet.</p>

  return (
    <div className="bar-chart-list">
      {rows.map((row) => (
        <div className="bar-chart-group" key={row.job_role}>
          <div className="bar-chart-label">{row.job_role.replaceAll('_', ' ')}</div>
          {[
            ['Approval', row.approval_rate, 'bar-primary'],
            ['Completion', row.completion_rate, 'bar-success'],
          ].map(([label, rate, color]) => (
            <div className="metric-bar-row" key={label}>
              <span>{label}</span>
              <div className="metric-bar-track">
                <div className={`metric-bar-fill ${color}`} style={{ width: `${Math.min(rate * 100, 100)}%` }} />
              </div>
              <strong>{Math.round(rate * 100)}%</strong>
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}
