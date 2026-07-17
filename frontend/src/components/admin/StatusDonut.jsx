const SEGMENTS = [
  ['Pending', 'var(--warning)'],
  ['Approved', 'var(--success)'],
  ['Rejected', 'var(--danger)'],
]

export default function StatusDonut({ pending = 0, approved = 0, rejected = 0 }) {
  const values = [pending, approved, rejected]
  const total = values.reduce((sum, value) => sum + value, 0)
  const pendingEnd = total ? (pending / total) * 360 : 0
  const approvedEnd = total ? pendingEnd + (approved / total) * 360 : 0
  const background = total
    ? `conic-gradient(var(--warning) 0deg ${pendingEnd}deg, var(--success) ${pendingEnd}deg ${approvedEnd}deg, var(--danger) ${approvedEnd}deg 360deg)`
    : 'conic-gradient(var(--border) 0deg 360deg)'

  return (
    <div className="status-donut-wrap">
      <div className="status-donut" style={{ background }} aria-label={`${total} total requests`}>
        <div className="status-donut-center">
          <strong>{total}</strong>
          <span>Total</span>
        </div>
      </div>
      <div className="chart-legend">
        {SEGMENTS.map(([label, color], index) => (
          <span key={label}>
            <i style={{ background: color }} /> {label} ({values[index]})
          </span>
        ))}
      </div>
    </div>
  )
}
