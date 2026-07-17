import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const DEMO_USERS = [
  { name: 'Admin User',    email: 'admin@demo.com',  role: 'Admin',    color: '#6366f1' },
  { name: 'Rohan Verma',   email: 'rohan@demo.com',  role: 'Manager',  color: '#0891b2' },
  { name: 'Neha Kulkarni', email: 'neha@demo.com',   role: 'Manager',  color: '#0891b2' },
  { name: 'Priya Sharma',  email: 'priya@demo.com',  role: 'Employee', color: '#059669' },
  { name: 'Arjun Mehta',   email: 'arjun@demo.com',  role: 'Employee', color: '#059669' },
  { name: 'Sara Iqbal',    email: 'sara@demo.com',   role: 'Employee', color: '#059669' },
  { name: 'Kunal Bose',    email: 'kunal@demo.com',  role: 'Employee', color: '#059669' },
  { name: 'Divya Nair',    email: 'divya@demo.com',  role: 'Employee', color: '#059669' },
]

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    if (!email.trim()) return
    setLoading(true)
    setError(null)
    try {
      const user = await login(email.trim())
      redirectByRole(user.app_role)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleDemoLogin(demoEmail) {
    setEmail(demoEmail)
    setLoading(true)
    setError(null)
    try {
      const user = await login(demoEmail)
      redirectByRole(user.app_role)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function redirectByRole(role) {
    if (role === 'MANAGER') navigate('/manager/queue')
    else if (role === 'ADMIN') navigate('/admin')
    else navigate('/dashboard')
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-header">
          <div className="login-logo">🎓</div>
          <h1>Certificate Manager</h1>
          <p>Certification Request & Approval Platform</p>
        </div>

        <form onSubmit={handleSubmit} className="login-form">
          <div className="field">
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your email"
              data-testid="email-input"
              disabled={loading}
              autoFocus
            />
          </div>
          {error && <p className="alert alert-error" data-testid="login-error">{error}</p>}
          <button
            type="submit"
            className="btn-primary"
            disabled={loading || !email.trim()}
            data-testid="login-btn"
          >
            {loading ? 'Signing in…' : 'Sign In'}
          </button>
        </form>

        <div className="demo-users">
          <p className="demo-users-label">Quick demo login</p>
          <div className="demo-grid">
            {DEMO_USERS.map((u) => (
              <button
                key={u.email}
                className="demo-user-card"
                onClick={() => handleDemoLogin(u.email)}
                disabled={loading}
                title={u.email}
              >
                <span
                  className="demo-avatar"
                  style={{ backgroundColor: u.color }}
                >
                  {u.name.charAt(0)}
                </span>
                <span className="demo-name">{u.name.split(' ')[0]}</span>
                <span className="demo-role">{u.role}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
