export default function SuggestedCertPanel({ suggestions }) {
  if (!suggestions || suggestions.length === 0) return null

  return (
    <div className="card">
      <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Suggested for your role</h3>
      <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: 8 }}>
        {suggestions.map((s) => (
          <li
            key={s.id}
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'flex-start',
              opacity: s.already_held ? 0.5 : 1,
            }}
          >
            <div>
              <div style={{ fontSize: 13, fontWeight: 600 }}>
                {s.already_held && <span style={{ marginRight: 4 }}>✓</span>}
                {s.suggested_cert_name}
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{s.provider}</div>
            </div>
            {s.related_skill && (
              <span className="role-badge" style={{ fontSize: 10, flexShrink: 0 }}>{s.related_skill}</span>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}
