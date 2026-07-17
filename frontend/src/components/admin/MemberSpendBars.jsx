const fmt = (value) => Number(value ?? 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })

export default function MemberSpendBars({ members = [] }) {
  const max = Math.max(1, ...members.flatMap((member) => [member.total_invested, member.total_reimbursed]))
  if (!members.length) return <p className="empty-state">No team members found.</p>

  return (
    <div className="bar-chart-list">
      {members.map((member) => (
        <div className="bar-chart-group" key={member.user_id}>
          <div className="bar-chart-label">{member.name}</div>
          {[
            ['Invested', member.total_invested, 'bar-primary'],
            ['Reimbursed', member.total_reimbursed, 'bar-success'],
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
