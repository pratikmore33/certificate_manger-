import { useNavigate, NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  function handleLogout() {
    logout()
    navigate('/login')
  }

  const roleLinks = {
    EMPLOYEE: [{ to: '/dashboard', label: 'My Certifications' }],
    MANAGER: [
      { to: '/manager/dashboard', label: 'Dashboard' },
      { to: '/manager/queue', label: 'Request Center' },
    ],
    ADMIN: [{ to: '/admin', label: 'Analytics' }],
  }

  const links = roleLinks[user?.app_role] ?? []

  return (
    <nav className="navbar">
      <div className="navbar-brand">🎓 CertManager</div>
      <div className="navbar-links">
        {links.map((l) => (
          <NavLink
            key={l.to}
            to={l.to}
            className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}
          >
            {l.label}
          </NavLink>
        ))}
      </div>
      <div className="navbar-user">
        <span className="navbar-name">{user?.name}</span>
        <span className="role-badge">{user?.app_role}</span>
        <button className="btn-ghost btn-sm" onClick={handleLogout}>Logout</button>
      </div>
    </nav>
  )
}
