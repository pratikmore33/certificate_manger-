export default function EmployeeContextPanel({ context }) {
  const { employee, requests, total_estimated_spend, total_reimbursed, completed_count, approved_count, rejected_count } = context

  return (
    <div style={{ padding: '12px 0', borderTop: '1px solid var(--border)', marginTop: 12 }}>
      <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 8 }}>{employee.name}</div>
      <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 12 }}>
        {employee.job_role?.replace(/_/g, ' ')} · {employee.department}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8, marginBottom: 12 }}>
        {[
          { label: 'Approved', value: approved_count, color: 'var(--success)' },
          { label: 'Completed', value: completed_count, color: '#2563eb' },
          { label: 'Rejected', value: rejected_count, color: 'var(--danger)' },
          { label: 'Total Cost', value: `₹${(total_estimated_spend).toLocaleString('en-IN')}`, color: 'var(--text)' },
        ].map(({ label, value, color }) => (
          <div key={label} style={{ textAlign: 'center', padding: '8px 4px', background: '#f8fafc', borderRadius: 6 }}>
            <div style={{ fontWeight: 700, fontSize: 16, color }}>{value}</div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{label}</div>
          </div>
        ))}
      </div>

      {requests.length > 0 && (
        <div>
          <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 6 }}>
            Request History
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {requests.map((r) => (
              <div key={r.id} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                <span style={{ color: 'var(--text)' }}>{r.cert_name}</span>
                <span className={`badge badge-${r.status.toLowerCase()}`} style={{ fontSize: 10 }}>{r.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {total_reimbursed > 0 && (
        <div style={{ marginTop: 10, fontSize: 12, color: 'var(--text-muted)' }}>
          Total reimbursed: <strong>₹{total_reimbursed.toLocaleString('en-IN')}</strong>
        </div>
      )}
    </div>
  )
}
